# ABLESTACK 구축 완료 보고서 자동화

관리 PC 한 대에서 실행합니다. 현장별 JSON에 주소와 계정을 입력하면, 각 화면에 로그인하여 보이는 영역을 PNG로 저장하고 PowerPoint 보고서를 생성합니다. 현장 장비에 프로그램을 설치할 필요가 없습니다.

## 대상 구성

| 구성 | 호스트별 화면 | 공통 화면 |
|---|---|---|
| HCI | `hosts`에 입력한 각각의 Cube Cockpit | Glue 1개, Mold 1개, Wall 1개 |
| VM / Standalone | `hosts`에 입력한 각각의 Cube Cockpit | Mold 1개, Wall 1개 |

HCI 3호스트에서 모두 성공하면 PNG 6개와 PPTX 7장이 생성됩니다. VM 또는 Standalone 2호스트에서 모두 성공하면 PNG 4개와 PPTX 5장이 생성됩니다. PPTX는 표지 1장과 대상별 1장으로 구성되며, 캡처를 실패한 대상에도 실패 사유가 담긴 슬라이드가 생성됩니다. HCI에서 공통 화면만 수집하려면 `"hosts": []`로 설정합니다. 표시된 화면의 서비스 정상 여부는 담당자가 판독합니다.

## 1. 실행 준비

관리 PC에서 대상 주소에 접속할 수 있어야 합니다. Python 3.9 이상, curl, Chromium 또는 Google Chrome, 호환되는 ChromeDriver가 필요합니다. 별도의 pip 패키지나 Microsoft Office는 필요하지 않습니다. 헤드리스 브라우저는 **일반 사용자**로 실행합니다.

Rocky Linux 9에서 EPEL 저장소를 사용할 수 있는 환경의 설치 예시입니다.

```bash
sudo dnf install epel-release
sudo dnf install python3 curl chromium chromedriver
chromedriver --version
chromium-browser --version
```

망분리 환경은 관리 PC에 브라우저와 일치하는 드라이버를 미리 설치합니다. 실행 파일을 직접 지정하려면 아래 환경 변수를 사용합니다. 보고서 템플릿은 `Noto Sans CJK KR`을 사용합니다. 한글이 제대로 표시되지 않으면 캡처 PC와 보고서를 열거나 변환하는 PC의 한글 글꼴을 확인합니다.

```bash
export CHROME_BIN=/path/to/chrome
export CHROMEDRIVER=/path/to/chromedriver
```

## 2. 현장 JSON 작성

압축을 풀고 패키지 디렉터리에서 구성에 맞는 예시를 복사합니다. 아래는 HCI 예시입니다.

```bash
install -m 600 hci.example.json site.json
vi site.json
```

VM은 `vm.example.json`, Standalone은 `standalone.example.json`을 사용합니다. 예시 IP는 문서용 주소입니다. `CHANGE_ME`는 실제 비밀번호로 변경합니다.

| 항목 | 입력 방법 |
|---|---|
| `project` | 보고서 표지에 표시할 사업명 또는 현장명입니다. |
| `deployment_type` | `hci`, `vm`, `standalone` 중 하나입니다. |
| `accounts` | 계정 이름마다 `username`과 `password`를 입력합니다. 비밀번호에 큰따옴표 또는 역슬래시가 있으면 JSON 규칙에 맞게 이스케이프합니다. |
| `hosts` | 호스트마다 항목을 하나씩 추가합니다. 각 항목의 `name`은 보고서에 표시합니다. |
| `ip` 또는 `url` | IP만 입력하면 표 아래 기본 주소를 사용합니다. `url`을 입력하면 해당 주소를 우선 사용합니다. |
| `account` | 사용할 `accounts` 키입니다. 생략하면 종류별로 `cockpit`, `glue`, `mold`, `wall`을 사용합니다. |
| `services` | 구성별 공통 대시보드를 입력합니다. Glue는 활성 대시보드 주소나 VIP, Mold와 Wall은 CCVM의 각 서비스 주소를 사용합니다. |
| `timeout_seconds` | 화면 이동 또는 조건 한 단계의 최대 대기 시간입니다. 기본값은 45초입니다. 대상 객체에 지정하면 그 대상에 우선 적용합니다. |
| `settle_seconds` | 대상 요소가 표시된 뒤 그래프가 그려질 시간을 추가합니다. 각 대상에 초 단위로 지정합니다. |

**IP만 입력했을 때의 기본 주소**

| 대상 | 기본 주소 |
|---|---|
| Cube Cockpit | `https://호스트IP:9090/` |
| Glue | `https://SCVM-IP:8443/` |
| Mold | `http://CCVM-IP:8080/client/` |
| Wall | `https://CCVM-IP:8081/` (로그인 `/login`) |

Mold의 기본 주소는 HTTP이고 Wall은 HTTPS입니다. 현장 주소나 포트가 다르면 전체 URL을 지정합니다. 사설 CA를 사용하는 경우 관리 PC의 Chromium이 해당 CA를 신뢰하도록 설정합니다. 시험 대상에 한해 `"allow_untrusted_tls": true`로 해당 브라우저 세션의 인증서 검사를 완화할 수 있습니다.

**호스트별 포트, 화면, 계정이 다른 경우**

다음은 `hosts` 배열의 항목 하나입니다. `accounts`에 `cube02` 계정을 추가합니다. ABLESTACK 플러그인 화면을 캡처하려면 브라우저에서 해당 메뉴를 연 뒤 주소창의 URL을 입력합니다. 아래 예시는 Cockpit의 `/ablestack` 메뉴를 엽니다. 현재 플러그인에서는 초기 상태 확인 안내가 실제 상태 요약으로 바뀌면 캡처합니다.

```json
{
  "name": "Cube 02",
  "url": "https://192.0.2.12:19090/ablestack",
  "account": "cube02",
  "login_url": "https://192.0.2.12:19090/",
  "settle_seconds": 4
}
```

**Wall의 특정 대시보드가 필요한 경우**

`services.wall.url`에는 로그인 후 실제로 열어 둔 대시보드의 전체 URL을 복사합니다. 루트 주소만 입력하면 해당 계정에 설정된 홈 화면을 엽니다. 기본 홈이 대시보드가 아니면 원하는 그래프 화면의 주소가 필요합니다. 아래 UID와 제목은 예시입니다.

```json
{
  "name": "Wall 종합 대시보드",
  "login_url": "https://wall.example.com:8081/login",
  "url": "https://wall.example.com:8081/d/actual-uid/overview?from=now-1h&to=now",
  "expected_route": "/d/actual-uid/",
  "selectors": {"ready": "[data-testid*='Panel content'] canvas"},
  "ready_text": "호스트 현황",
  "settle_seconds": 5
}
```

**비밀번호를 파일에서 분리하는 경우**

계정의 `password` 대신 `password_env`로 실행 환경 변수의 이름을 지정할 수 있습니다. 두 필드 중 하나만 사용합니다.

```json
{"username": "cube-admin", "password_env": "CUBE_REPORT_PASSWORD"}
```

```bash
export CUBE_REPORT_PASSWORD="$(python3 -c 'from getpass import getpass; print(getpass("Cockpit 비밀번호: "))')"
```

## 3. 확인 및 실행

```bash
# 실제 로그인 없이 구성과 캡처 대상을 확인합니다.
python3 capture_report.py site.json --check

# 로그인하고 화면별 PNG와 PPTX 보고서를 만듭니다.
python3 capture_report.py site.json --out ./output
```

실행할 때마다 별도 폴더가 생성됩니다.

| 출력물 | 내용 |
|---|---|
| `output/<실행번호>/screenshots/*.png` | 캡처에 성공한 원본 화면입니다. |
| `output/<실행번호>/report.pptx` | 표지에는 성공·실패 수량, 상세 슬라이드에는 대상명, 주소와 한국 시각을 기록합니다. 실패한 화면은 사유를 표시합니다. |
| `output/<실행번호>/results.json` | 대상별 성공 여부, 시각, PNG 상대 경로 또는 실패 사유를 기록합니다. |
| `output/<실행번호>/evidence/*.png` | `verification_evidence`에 등록한 현장 증빙 PNG의 사본입니다. |

종료 코드는 모두 성공하면 `0`, 실패한 대상이 있는 보고서를 생성하면 `1`, 설정 또는 출력 오류가 발생하면 `2`입니다. 주소는 스킴, 호스트, 포트까지만 기록합니다. 로그인 자격 증명과 URL의 경로, 쿼리 및 해시는 메타데이터에서 제외합니다. 원본 PNG에는 브라우저 화면에 표시된 정보가 들어갑니다.

## 4. 구성 완료 및 기능 테스트 증빙 추가

설치계획서의 `16. 구성 완료 및 기능 테스트`에 맞춰 상세 슬라이드에 항목과 검증 화면을 표시합니다. Cube·Glue·Mold·Wall 자동 캡처는 `설치` 항목으로 기록됩니다. 호스트의 ABLESTACK 구성, Mold의 Zone·가상머신·호스트·스토리지·네트워크 상세 화면, 이중화 및 고가용성 시험처럼 현장에서 확인한 항목은 `verification_evidence`에 PNG를 등록합니다. 등록 순서대로 1건당 1장을 덧붙입니다.

아래 배열을 현장 `site.json`의 최상위 객체에 추가합니다. `png`의 상대 경로는 `site.json`을 기준으로 해석합니다. `note`에는 실제 관찰 결과나 시험 단계를 입력할 수 있습니다. `category`는 `설치`, `네트워크 이중화`, `물리 전원 케이블 이중화`, `HA(고가용성)` 중 하나입니다.

```json
"verification_evidence": [
  {
    "category": "설치",
    "name": "Mold Zone 요약",
    "png": "evidence/mold-zone.png"
  },
  {
    "category": "네트워크 이중화",
    "name": "호스트 #1 관리 네트워크 포트 상태",
    "png": "evidence/cube01-management.png",
    "note": "시험 전 화면"
  }
]
```

보고서 표지는 자동 캡처 결과와 현장 제출 증빙 건수를 표시합니다. 자동 캡처는 서비스 상태를 판정하지 않으며, HA·네트워크·전원 이중화 시험은 현장 담당자가 수행합니다.

## 5. 현장 UI에 맞추는 방법

브라우저는 각 대상마다 새 세션을 열고 일반 아이디·비밀번호 폼에 한 번 로그인합니다. curl이 관리 PC 내부의 ChromeDriver에 명령을 보내며, 브라우저가 자바스크립트를 실행하고 화면을 그립니다. curl로 가져온 WebDriver의 PNG 응답은 Base64를 해제하여 원본 파일로 저장합니다. WebDriver는 관리 PC의 임시 포트에서만 사용하며 실행 후 종료합니다.

| 증상 | 확인할 항목 |
|---|---|
| Cube 개요 대신 ABLESTACK 메뉴가 필요합니다. | `hosts[].url`에 해당 메뉴의 실제 URL을 입력하고 `selectors.ready`에 해당 메뉴의 상태값 요소를 지정합니다. Cockpit은 상위 문서와 보이는 1단계 iframe을 검사합니다. `selectors.frame`을 입력하면 일치하는 iframe 안에서만 준비 조건을 확인합니다. |
| 로그인 입력란이나 버튼을 찾지 못합니다. | 일반 로그인 폼인지 확인합니다. 브라우저 개발자 도구로 아이디·비밀번호·버튼 요소를 확인한 뒤 `selectors.user`, `password`, `submit`에 CSS 선택자를 입력합니다. |
| Mold 도메인이 필요합니다. | `services.mold.domain`에 도메인 값을 입력합니다. 입력란이 다른 버전에서는 `selectors.domain`도 지정합니다. |
| 로그인 후 화면이 계속 실패합니다. | `url`에 목표 화면의 실제 주소, `login_url`에 같은 사이트의 로그인 페이지를 입력합니다. 두 주소의 스킴, 호스트, 포트가 같아야 합니다. Glue가 다른 SCVM으로 넘기면 실제 활성 주소를 입력합니다. |
| 빈 화면·원하지 않는 탭이 찍힙니다. | `selectors.ready`를 현재 화면에 표시되는 상태값이나 그래프 요소로 좁히고, `ready_text`에는 같은 문서에서 확인할 텍스트를 지정합니다. `expected_route`로 경로 또는 해시 일부를 검증할 수 있습니다. Wall 기본값은 패널 내부의 Canvas, 이미지 역할의 SVG, 표 또는 통계 요소를 찾습니다. 다른 방식으로 표시되는 패널에는 `selectors.ready`를 지정합니다. |
| 패널 로딩이 길거나 끝나지 않습니다. | `settle_seconds`, `timeout_seconds`를 조정합니다. 계속 회전하는 정상 위젯이 있으면 `selectors.busy`를 실제 로딩 표시로 좁힙니다. |
| 로그인 화면이 비동기로 전환됩니다. | `selectors.authenticated`로 로그인 후 같은 사이트에서 표시되는 요소를 확인할 수 있습니다. `selectors.login_error`에 인증 실패 메시지 요소를 지정하면 해당 메시지가 나타날 때 바로 실패로 기록합니다. |
| 인증서 오류 페이지 또는 추가 인증 화면이 나옵니다. | 인증서 신뢰, 로그인 권한과 계정 정책을 확인합니다. 외부 SSO, OTP, 최초 비밀번호 변경, 다단계 로그인 자동화는 이 버전의 지원 범위 밖입니다. |

예를 들어 상세 화면의 CSS를 바꾸려면 해당 대상 객체에 다음 필드를 넣습니다. 선택자는 실제 화면에 맞게 입력합니다.

```json
{
  "selectors": {
    "user": "input[name='username']",
    "password": "input[type='password']",
    "submit": "button[type='submit']",
    "ready": "#target-dashboard .host-status",
    "busy": "#target-dashboard .loading-overlay"
  }
}
```

## 관리 PC 기능 시험

```bash
python3 selftest.py
```

로컬 시험용 로그인 페이지에 실제 브라우저로 접속합니다. HCI 3호스트 전체 성공 및 두 번째 호스트 인증 실패, VM·Standalone 2호스트, HCI 공통 대시보드 전용, 접속 오류와 로딩 시간 초과를 시험합니다. iframe의 상태값과 Wall 그래프가 표시된 시점의 PNG를 검사합니다. 대상별 실패 사유, 인증 정보 제외, PPTX 장수와 이미지 비율, 현장 제출 증빙 첨부도 검증합니다. 결과는 `selftest-output/`에 저장합니다.

## 참고

- [W3C WebDriver](https://www.w3.org/TR/webdriver/)
- [EPEL ChromeDriver 패키지](https://packages.fedoraproject.org/pkgs/chromium/chromedriver/)
- [ABLESTACK Cube 웹 콘솔](https://docs.ablecloud.io/latest/admin-guide/cube/cube-admin-guide-ablestack-hci/)
- [Mold 기반 CloudStack UI 로그인 경로](https://docs.cloudstack.apache.org/en/latest/adminguide/ui.html)
