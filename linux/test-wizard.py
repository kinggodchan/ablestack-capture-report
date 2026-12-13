"""Exercise the installed Rocky Linux launcher through a real terminal."""

from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import pty
from select import select
import socket
import subprocess
from tempfile import TemporaryDirectory
import termios
from threading import Thread
from time import monotonic, sleep
from uuid import uuid4

from selftest import handler_for, scenario_config, verify_run


def run_wizard(folder, responses, expected_code):
    master, slave = pty.openpty()
    process = subprocess.Popen(
        ["ablestack-capture-report"], cwd=folder, stdin=slave, stdout=slave, stderr=slave,
        env={**os.environ, "ABLESTACK_CONSOLE_LANGUAGE": "en"},
    )
    transcript = bytearray()
    cursor = 0
    try:
        for prompt, response in responses:
            marker = (prompt + " > ").encode()
            deadline = monotonic() + 8
            while (position := transcript.find(marker, cursor)) < 0:
                remaining = deadline - monotonic()
                if process.poll() is not None or remaining <= 0 or not select([master], [], [], remaining)[0]:
                    raise AssertionError(f"Missing prompt: {prompt}")
                transcript.extend(os.read(master, 4096))
            cursor = position + len(marker)
            if "password (hidden)" in prompt:
                while termios.tcgetattr(slave)[3] & termios.ECHO:
                    if monotonic() >= deadline:
                        raise AssertionError("Password input left terminal echo enabled")
                    sleep(0.01)
            os.write(master, b"\x04" if response is None else (response + "\n").encode())
        deadline = monotonic() + 90
        while process.poll() is None or select([master], [], [], 0)[0]:
            if monotonic() >= deadline:
                raise AssertionError("Launcher did not finish in time")
            if select([master], [], [], 0.1)[0]:
                transcript.extend(os.read(master, 4096))
        if process.wait(timeout=5) != expected_code:
            raise AssertionError(f"Unexpected launcher exit code: {process.returncode}")
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        os.close(master)
        os.close(slave)
    return transcript.decode()


def run_test():
    password = uuid4().hex
    token = uuid4().hex
    with (TemporaryDirectory(dir=Path.home()) as directory, socket.socket() as unused,
          ThreadingHTTPServer(("127.0.0.1", 0), handler_for(password, token)) as server):
        folder = Path(directory)
        config_path = folder / "site.json"
        deployment = "Deployment type (1 HCI / 2 VM / 3 Standalone)"
        run_wizard(folder, [(deployment, None)], 2)
        assert not config_path.exists()

        unused.bind(("127.0.0.1", 0))
        port = unused.getsockname()[1]
        config, expected = scenario_config("hci-dashboards", f"http://127.0.0.1:{server.server_port}",
                                           password, token, f"http://127.0.0.1:{port}/")
        original = json.dumps(config).encode()
        config_path.write_bytes(original)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            reuse = "Use the existing site.json file? (y/n) [y]"
            logs = run_wizard(folder, [(reuse, "y")], 0)
            assert password not in logs and token not in logs
            assert config_path.read_bytes() == original
            report = next((folder / "output").glob("*/report.pptx"))
            verify_run(report.parent, expected, [password, token], False)
            assert report.stat().st_uid == os.geteuid()
        finally:
            server.shutdown()
            worker.join()

        responses = [
            (reuse, "n"), (deployment, "1"), ("Project name [ABLESTACK]", "Rocky HCI"),
            ("Operator", "Operator"), ("Number of hosts", "2"),
            ("Allow untrusted HTTPS certificates from site equipment? (y/n) [y]", ""),
            ("Use the same account for all Cube hosts? (y/n) [y]", "n"),
        ]
        for index in (1, 2):
            name = f"ablecube{index}"
            responses.extend([
                (f"Cube {index} name [{name}]", ""), (f"{name} IP", "127.0.0.1"),
                (f"{name} port [19090]", "" if index == 1 else str(port)), (f"{name} username", name),
                (f"{name} password (hidden)", password),
            ])
        responses.extend([
            ("Master host number [1]", "2"),
            ("Glue IP", "127.0.0.1"), ("Glue port [18443]", ""),
            ("Glue username", "glue"), ("Glue password (hidden)", password),
            ("Mold IP", "127.0.0.1"), ("Does Mold use HTTPS? (y/n) [n]", ""), ("Mold port [18080]", ""),
            ("Mold username", "mold"), ("Mold password (hidden)", password),
            ("Wall port [18081]", ""), ("Wall username", "wall"), ("Wall password (hidden)", password),
        ])
        logs = run_wizard(folder, responses, 1)
        assert password not in logs
        saved = json.loads(config_path.read_text())
        assert config_path.stat().st_mode & 0o777 == 0o600
        assert next(folder.glob("site.backup-*.json")).read_bytes() == original
        assert saved["deployment_type"] == "hci" and saved["master_host"] == "ablecube2"
        assert [host["port"] for host in saved["hosts"]] == [19090, port]
        assert [host["account"] for host in saved["hosts"]] == ["cockpit_1", "cockpit_2"]
        assert saved["services"]["glue"]["port"] == 18443
        assert saved["services"]["mold"]["port"] == 18080 and "scheme" not in saved["services"]["mold"]
        assert saved["services"]["wall"]["port"] == 18081 and "ip" not in saved["services"]["wall"]
        assert saved["services"]["glue"]["ip"] == "127.0.0.1"
        assert len(list((folder / "output").glob("*/report.pptx"))) == 2
        print(f"Rocky Linux wizard verified for UID {os.geteuid()}: "
              "setup, backup, password masking, and PPTX generation")


if __name__ == "__main__":
    run_test()
