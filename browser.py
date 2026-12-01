"""curl로 로컬 ChromeDriver를 호출합니다. 비밀번호는 표준 입력으로만 전달합니다."""
import base64
import json
import os
import re
import shutil
import socket
import subprocess
import time
from contextlib import contextmanager, suppress
from urllib.parse import urlsplit
from uuid import uuid4

from config import origin

ELEMENT = "element-6066-11e4-a52e-4f735466cecf"
USER = 'input[autocomplete="username"],input[name="username"],input[name="user"],input#username,input[type="email"],input[type="text"]'
WALL_PANELS = ":is([data-testid*='Panel content'],[data-testid*='panel-content'],.panel-content)"
DEFAULTS = {
    "cockpit": {"user": "#login-user-input", "password": "#login-password-input", "submit": "#login-button",
                # ABLESTACK 메뉴는 초기 안내 문단을 실제 상태 요약으로 바꾼 뒤 캡처합니다.
                "ready": "#system_information_os_text:not(:empty), #main-ribbon-description:not(:empty):not(:has(> p))",
                "login_error": "#login-error-message"},
    "glue": {"ready": "cd-overview-health-card, cd-overview-storage-card, cd-health, cd-dashboard-v3 cds-tile, cd-dashboard-v3 .card, cd-overview cds-tile, cd-dashboard .card, cd-dashboard-v3 .cds--tile, cd-overview .cds--tile, cd-dashboard .cds--tile"},
    "mold": {"ready": ".capacity-dashboard .ant-statistic, .capacity-dashboard .ant-progress, .dashboard-card"},
    "wall": {"ready": WALL_PANELS + " :is(canvas, svg[role='img'], table, [role='table'], [data-testid*='stat-panel'])"},
}
COMMON = {"user": USER, "password": 'input[type="password"]',
          "submit": 'button[type="submit"],input[type="submit"],button.login-button',
          "domain": 'input[name="domain"],input[id*="domain" i]',
          "busy": '[aria-busy="true"],.ant-spin-spinning,.pf-v5-c-spinner,.pf-v6-c-spinner',
          "login_error": "", "authenticated": ""}

CONNECTION_ERRORS = {
    "ERR_CONNECTION_REFUSED", "ERR_CONNECTION_RESET", "ERR_CONNECTION_TIMED_OUT",
    "ERR_NAME_NOT_RESOLVED", "ERR_ADDRESS_UNREACHABLE", "ERR_INTERNET_DISCONNECTED",
    "ERR_SSL_PROTOCOL_ERROR", "ERR_TIMED_OUT",
}

VISIBLE = """
function visible(el) {
  const r = el.getBoundingClientRect(), css = getComputedStyle(el);
  return r.width > 0 && r.height > 0 && css.visibility === 'visible' &&
    (!el.checkVisibility || el.checkVisibility({checkOpacity: true, checkVisibilityCSS: true}));
}
function onScreen(el) {
  const r = el.getBoundingClientRect();
  return visible(el) && r.right > 0 && r.bottom > 0 && r.left < innerWidth && r.top < innerHeight;
}
function find(css, test = visible) {
  return css ? Array.from(document.querySelectorAll(css)).find(test) || null : null;
}
"""
FORM = VISIBLE + """
return find(arguments[0]);
"""
READY = VISIBLE + """
const [marker, text, busy, password] = arguments;
return document.readyState === 'complete' && !find(password) && !find(busy) &&
  !!find(marker, onScreen) && (!text || document.body.innerText.includes(text));
"""
FRAMES = VISIBLE + """
return Array.from(document.querySelectorAll(arguments[0])).filter(el => el.tagName === 'IFRAME' && onScreen(el));
"""
LOGIN_ERROR = VISIBLE + """
return !!find(arguments[0], el => visible(el) && !!el.innerText.trim());
"""


class CaptureError(Exception):
    pass


class DriverError(Exception):
    pass


class Driver:
    def __init__(self, base, timeout):
        self.base = base
        self.timeout = timeout
        self.session = ""

    def request(self, method, path, body=None):
        args = ["curl", "--disable", "--silent", "--show-error", "--noproxy", "*",
                "--max-time", str(self.timeout + 8), "--header", "Content-Type: application/json",
                "--request", method]
        payload = None
        if body is not None:
            args.extend(["--data-binary", "@-"])
            payload = json.dumps(body).encode()
        result = subprocess.run(args + [self.base + path], input=payload, capture_output=True)
        if result.returncode:
            raise DriverError("ChromeDriver 통신 실패")
        try:
            reply = json.loads(result.stdout)["value"]
        except (ValueError, KeyError, TypeError):
            raise DriverError("ChromeDriver 응답 형식 오류") from None
        if isinstance(reply, dict) and "error" in reply:
            # 원래 메시지에는 사용자가 입력한 값 또는 사이트 내용이 포함될 수 있습니다.
            code = reply["error"]
            allowed = {"timeout", "stale element reference", "no such frame", "invalid selector",
                       "invalid session id", "session not created", "javascript error",
                       "element not interactable", "element click intercepted", "insecure certificate"}
            if path.endswith("/url") and method == "POST":
                match = re.search(r"\bnet::(ERR_[A-Z_]+)\b", str(reply.get("message", "")))
                if match and match[1] in CONNECTION_ERRORS:
                    raise CaptureError(f"접속 오류({match[1]}). 관리 PC에서 주소와 연결을 확인합니다.")
            raise DriverError(code if code in allowed else "브라우저 명령 실패")
        return reply

    def command(self, method, path, body=None):
        return self.request(method, "/session/" + self.session + path, body)

    def script(self, source, *args):
        return self.command("POST", "/execute/sync", {"script": source, "args": list(args)})

    @contextmanager
    def page(self, target):
        options = {"args": ["--headless", "--window-size=1920,1080", "--lang=ko-KR",
                            "--force-device-scale-factor=1", "--disable-dev-shm-usage"],
                   "prefs": {"intl.accept_languages": "ko-KR,ko,en", "credentials_enable_service": False,
                             "profile.password_manager_enabled": False}}
        binary = os.environ.get("CHROME_BIN") or next((shutil.which(name) for name in
                  ("chromium-browser", "chromium", "google-chrome-stable", "google-chrome") if shutil.which(name)), None)
        if binary:
            options["binary"] = binary
        default_timeout = self.timeout
        self.timeout = target["timeout_seconds"]
        try:
            caps = {"browserName": "chrome", "goog:chromeOptions": options,
                    "acceptInsecureCerts": target.get("allow_untrusted_tls", False),
                    "pageLoadStrategy": "eager", "timeouts": {"pageLoad": self.timeout * 1000,
                                                              "script": self.timeout * 1000}}
            info = self.request("POST", "/session", {"capabilities": {"alwaysMatch": caps}})
            if not isinstance(info, dict) or not info.get("sessionId"):
                raise DriverError("ChromeDriver 세션 응답 형식 오류")
            self.session = info["sessionId"]
            yield
        finally:
            if self.session:
                with suppress(DriverError):
                    self.command("DELETE", "")
            self.session = ""
            self.timeout = default_timeout

    def check_origin(self, url):
        actual = self.command("GET", "/url")
        if origin(actual) != origin(url):
            raise CaptureError("접속 주소가 변경되었습니다. 인증서와 실제 로그인 주소를 확인합니다.")
        return actual

    def field(self, selector):
        return self.script(FORM, selector)

    def type_into(self, element, text):
        key = element[ELEMENT]
        self.command("POST", f"/element/{key}/clear", {})
        self.command("POST", f"/element/{key}/value", {"text": text})

    def ready(self, target, css):
        actual = self.check_origin(target["url"])
        route = target.get("expected_route", "")
        parts = urlsplit(actual)
        if route and route not in parts.path + ("#" + parts.fragment if parts.fragment else ""):
            return False
        if self.field(css["password"]) or self.field(css["busy"]):
            return False
        args = (css["ready"], target.get("ready_text", ""), css["busy"], css["password"])
        if "frame" not in css and self.script(READY, *args):
            return True
        if target["kind"] == "cockpit":
            # Cockpit은 페이지를 iframe에서 표시합니다. 자격 증명은 상위 로그인 창에만 입력합니다.
            for frame in self.script(FRAMES, css.get("frame", "iframe")):
                try:
                    self.command("POST", "/frame", {"id": frame})
                    if self.script(READY, *args):
                        return True
                finally:
                    self.command("POST", "/frame", {"id": None})
        return False


@contextmanager
def local_driver(timeout):
    binary = os.environ.get("CHROMEDRIVER", "chromedriver")
    if not shutil.which("curl") or not shutil.which(binary):
        raise CaptureError("관리 PC에 curl과 ChromeDriver를 설치하거나 CHROMEDRIVER 경로를 지정합니다.")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    prefix = "/capture-" + uuid4().hex
    driver = Driver(f"http://127.0.0.1:{port}{prefix}", timeout)
    with subprocess.Popen([binary, f"--port={port}", f"--url-base={prefix}"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as process:
        try:
            end = time.monotonic() + 12
            while time.monotonic() < end and process.poll() is None:
                try:
                    if driver.request("GET", "/status").get("ready"):
                        break
                except DriverError:
                    pass
                time.sleep(0.15)
            else:
                raise CaptureError("로컬 ChromeDriver 시작에 실패했습니다. 실행 파일과 버전을 확인합니다.")
            yield driver
        finally:
            process.terminate()
            try:
                process.wait(timeout=4)
            except subprocess.TimeoutExpired:
                process.kill()


def wait_for(check, timeout, failure):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        try:
            value = check()
            if value:
                return value
        except DriverError as exc:
            if str(exc) not in {"stale element reference", "no such frame"}:
                raise
        time.sleep(0.35)
    raise CaptureError(failure)


def capture(driver, target, username, password):
    css = {**COMMON, **DEFAULTS[target["kind"]], **target["selectors"]}
    with driver.page(target):
        driver.command("POST", "/url", {"url": target["login_url"]})
        def login_field():
            driver.check_origin(target["login_url"])
            return driver.field(css["user"])
        field = wait_for(login_field, driver.timeout, "로그인 입력란을 찾지 못했습니다. 로그인 URL과 user 선택자를 확인합니다.")
        driver.type_into(field, username)
        if target.get("domain"):
            domain = wait_for(lambda: driver.field(css["domain"]), driver.timeout, "Mold 도메인 입력란을 확인합니다.")
            driver.type_into(domain, target["domain"])
        secret = wait_for(lambda: driver.field(css["password"]), driver.timeout, "비밀번호 입력란을 확인합니다.")
        driver.check_origin(target["login_url"])
        driver.type_into(secret, password)
        submit = wait_for(lambda: driver.field(css["submit"]), driver.timeout, "로그인 버튼 선택자를 확인합니다.")
        driver.check_origin(target["login_url"])
        driver.command("POST", f"/element/{submit[ELEMENT]}/click", {})
        def signed_in():
            driver.check_origin(target["url"])
            if driver.script(LOGIN_ERROR, css["login_error"]):
                raise CaptureError("인증 실패. 계정, 비밀번호, 도메인을 확인합니다.")
            if driver.field(css["password"]):
                return False
            if css["authenticated"]:
                return driver.field(css["authenticated"])
            # 제출 중 입력란을 숨기는 로그인 화면도 DOM에는 비밀번호 필드를 유지합니다.
            return driver.script("return !document.querySelector(arguments[0]);", css["password"])
        wait_for(signed_in, driver.timeout, "로그인 시간 초과. 계정, 도메인, 추가 인증 여부를 확인합니다.")
        # 별도 로그인 경로 또는 명시적인 상세 경로가 있으면 로그인 후 해당 주소를 다시 엽니다.
        url = target["url"]
        parts = urlsplit(url)
        explicit_target = url != target["login_url"] or parts.path.strip("/") or parts.query or parts.fragment
        if explicit_target and driver.check_origin(url) != url:
            driver.command("POST", "/url", {"url": url})
        def ready():
            if driver.field(css["password"]):
                raise CaptureError("인증 실패. 대상 주소에서 로그인 화면이 다시 표시되었습니다.")
            return driver.ready(target, css)
        failure = "화면 로딩 시간 초과. URL, 준비 조건과 대기 시간을 확인합니다."
        wait_for(ready, driver.timeout, failure)
        time.sleep(target["settle_seconds"])
        wait_for(ready, driver.timeout, failure)
        encoded = driver.command("GET", "/screenshot")
        if not ready():
            raise CaptureError("캡처 중 화면이 변경되었습니다. 대상 화면을 다시 확인합니다.")
        try:
            png = base64.b64decode(encoded, validate=True)
        except (ValueError, TypeError):
            raise CaptureError("브라우저 PNG 응답을 읽을 수 없습니다.") from None
        if not png.startswith(b"\x89PNG\r\n\x1a\n") or not png.endswith(b"IEND\xaeB\x60\x82"):
            raise CaptureError("캡처 이미지가 완전한 PNG 형식인지 확인합니다.")
        return png
