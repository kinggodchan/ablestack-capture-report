#!/usr/bin/env python3
"""사용자가 입력한 JSON으로 화면을 캡처하고 완료 보고서를 작성합니다."""
import argparse
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit
from uuid import uuid4

from browser import CaptureError, DriverError, capture, local_driver
from config import KINDS, account_password, load
from report import png_dimensions, write_report

KST = timezone(timedelta(hours=9))


def timestamp():
    return datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S KST")


def report_endpoint(url):
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"


def collect_evidence(entries, folder=None):
    rows = []
    for index, item in enumerate(entries, 1):
        try:
            image = item["png"].read_bytes()
            png_dimensions(image)
        except (OSError, ValueError):
            raise ValueError(f"추가 증빙 {index}번의 PNG 파일을 확인합니다.") from None
        if folder is not None:
            relative = f"evidence/{index:03}.png"
            (folder / relative).write_bytes(image)
            rows.append({**item, "png": relative})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", help="현장 설정 JSON")
    parser.add_argument("--check", action="store_true", help="접속 없이 설정과 캡처 목록 확인")
    parser.add_argument("--out", type=Path, default=Path("output"), help="결과 디렉터리")
    args = parser.parse_args()
    project, mode, accounts, targets, timeout, evidence = load(args.config)
    print(f"{project} / {mode} / 캡처 대상 {len(targets)}개")
    for index, target in enumerate(targets, 1):
        print(f"  {index:02}  {target['name']}  {target['kind']}  {report_endpoint(target['url'])}")
    if args.check:
        collect_evidence(evidence)
        if evidence:
            print(f"  현장 증빙 {len(evidence)}건")
        return 0
    os.umask(0o077)
    folder = args.out / (datetime.now(KST).strftime("%Y%m%d-%H%M%S-") + uuid4().hex[:8])
    shots = folder / "screenshots"
    shots.mkdir(parents=True)
    if evidence:
        (folder / "evidence").mkdir()
    evidence_rows = collect_evidence(evidence, folder)
    rows = []
    with ExitStack() as stack:
        try:
            driver = stack.enter_context(local_driver(timeout))
            startup_error = None
        except (CaptureError, OSError) as exc:
            startup_error = str(exc) if isinstance(exc, CaptureError) else "ChromeDriver 실행 권한과 경로를 확인합니다."
        for index, target in enumerate(targets, 1):
            row = {"name": target["name"], "service": KINDS[target["kind"]][0],
                   "endpoint": report_endpoint(target["url"]), "service_health": "unverified"}
            try:
                if startup_error:
                    raise CaptureError(startup_error)
                account = accounts[target["account"]]
                image = capture(driver, target, account["username"], account_password(account))
                png_dimensions(image)
                path = shots / f"{index:03}-{target['kind']}.png"
                path.write_bytes(image)
                row.update(status="success", png=path.relative_to(folder).as_posix())
            except (CaptureError, ValueError) as exc:
                row.update(status="failed", reason=str(exc))
            except DriverError as exc:
                reason = {
                    "timeout": "브라우저 응답 시간 초과. 연결과 대기 시간을 확인합니다.",
                    "insecure certificate": "접속 오류. 관리 PC의 인증서 신뢰 설정을 확인합니다.",
                    "session not created": "브라우저 시작 실패. Chrome과 ChromeDriver 버전 및 경로를 확인합니다.",
                }.get(str(exc), f"브라우저 오류({exc}). 브라우저 버전, 접속 주소와 선택자를 확인합니다.")
                row.update(status="failed", reason=reason)
            row["time"] = timestamp()
            rows.append(row)
            message = "캡처 완료" if row["status"] == "success" else row["reason"]
            print(f"[{index}/{len(targets)}] {target['name']}  {message}", flush=True)
    stamp = timestamp()
    result = {"project": project, "deployment_type": mode, "generated": stamp, "targets": rows}
    if evidence_rows:
        result["verification_evidence"] = evidence_rows
    (folder / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    result_file = write_report(folder, project, mode, rows, stamp, evidence_rows)
    print(result_file.resolve())
    return int(any(r["status"] != "success" for r in rows))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as exc:
        print(f"실행 오류: {exc}", file=sys.stderr)
        sys.exit(2)
