# ABLESTACK 구축 완료 보고서

ABLESTACK 관리 화면에 접속해 필요한 화면을 찍고 **PowerPoint 보고서**를 만드는 도구입니다. 작업명과 작업자를 입력하면 캡처한 화면과 확인 항목이 보고서에 들어갑니다.

**[Windows EXE 다운로드](https://github.com/mincheol-jeong/ablestack-capture-report/releases/latest/download/CaptureReport.exe)** · **[처음부터 따라 하기](docs/quickstart.md)** · [운영·개발 참고서](docs/reference.md)

| 실행 환경 | 이용 방법 |
| --- | --- |
| 지원 대상 (64비트 x64) | Windows 10 이상, Windows Server 2019 이상 |
| 실행 테스트 완료 | Windows 10, Windows 11, Windows Server 2022 |
| 폐쇄망과 인터넷 연결 환경 | 같은 EXE를 사용합니다. 폐쇄망에서는 EXE 안의 패키지로 준비합니다. |
| 한국어·영어 콘솔 | 현재 Windows 사용자 표시 언어에 따라 자동으로 표시합니다. |
| **Rocky Linux 9.8 기반 (x86_64)** | [9.8 전용 RPM 다운로드 (`el9_8`)](https://github.com/mincheol-jeong/ablestack-capture-report/releases/download/v1.4.2/ablestack-capture-report-1.4.2-1.el9_8.x86_64.rpm). 이미 설치된 `glibc`와 Python 버전을 그대로 사용합니다. |
| **Rocky Linux 9.9 기반 (x86_64)** | [9.9용 RPM 다운로드 (`el9_9`)](https://github.com/mincheol-jeong/ablestack-capture-report/releases/download/v1.4.2/ablestack-capture-report-1.4.2-1.el9_9.x86_64.rpm). Rocky Linux 9.9에서 빌드하고 실행을 확인했습니다. |

Windows Server 2019 등 테스트 완료 목록에 없는 지원 대상 버전은 사용하기 전에 해당 환경에서 실행 테스트가 필요합니다.

ABLESTACK OS는 기반 Rocky Linux 버전에 맞춰 RPM을 고르고 `aspkg`로 설치합니다. `root`와 일반 사용자 모두 `/usr/share/ablestack/CaptureReport.sh`를 실행해 보고서를 만들 수 있습니다. [Linux 설치 가이드](docs/rocky9.md) · [버전별 릴리스 노트](https://github.com/mincheol-jeong/ablestack-capture-report/releases)

![ABLESTACK 구축 완료 보고서의 화면 캡처와 작업 상세 정보 예시](docs/images/report-example.png)

*테스트용 화면으로 만든 보고서 예시입니다.*

## 빠르게 시작하기

1. [릴리스 페이지](https://github.com/mincheol-jeong/ablestack-capture-report/releases/latest)의 **Assets**에서 `CaptureReport.exe`를 받습니다. 폐쇄망에서는 인터넷이 되는 PC에서 받아 현장에 허용된 방법으로 옮깁니다.
2. ABLESTACK 관리 화면에 접속할 수 있는 Windows PC에서 EXE를 더블클릭합니다. 현장 구성, 작업명, 장비 IP와 로그인 정보를 입력합니다.
3. 콘솔에 표시된 경로를 따라 EXE 옆 `output` 폴더에서 **`report.pptx`**를 엽니다. 원본 화면은 같은 실행 폴더의 `screenshots`에 있습니다.

처음 실행하거나 어떤 값을 입력해야 할지 모르겠다면 [Windows 처음 사용하기](docs/quickstart.md)를 따라가세요.

## 어떤 화면이 들어가나요?

| 화면 | 수집 내용 |
| --- | --- |
| **Cube** | 호스트별 개요, 저장소, 네트워크, ABLESTACK, 터미널. HCI는 호스트별 SCVM 터미널도 수집합니다. CCVM 터미널은 지정한 마스터 호스트에서 한 번 수집합니다. |
| **Mold** | 대시보드, 가상머신, 네트워크, 템플릿, 인프라 정보. 존재하는 물리 네트워크와 트래픽 유형도 캡처합니다. |
| **Wall** | 종합 대시보드, 호스트 종합현황, 가상머신 종합현황을 수집합니다. |
| **Glue** | HCI에서 대시보드, 클러스터 호스트, 물리 디스크, 스토리지 디바이스, 데이터 풀을 수집합니다. |

Mold와 Glue는 목록의 마지막 페이지까지 캡처합니다. 한 페이지가 한 화면에 들어가지 않으면 상단과 하단을 보고서에 넣습니다. 실패한 화면은 보고서와 `results.json`에서 사유를 확인할 수 있습니다.

## 수동으로 작성하는 기능 테스트

HA(고가용성) 테스트와 네트워크 이중화 테스트 등은 작업자가 현장에서 직접 수행해야 합니다. 시험 결과는 작업자가 구축 완료 보고서에 직접 작성합니다.

## 필요한 문서 찾기

이 가이드는 기본 구축 완료 보고서 양식을 바탕으로 작성했습니다.

| 하고 싶은 일 | 읽을 문서 |
| --- | --- |
| 처음 다운로드하고 PPTX 만들기 | [Windows 처음 사용하기](docs/quickstart.md) |
| 폐쇄망 Rocky Linux 9에서 설치하고 PPTX 만들기 | [Rocky Linux 설치 가이드](docs/rocky9.md) |
| 설정 파일 수정, 터미널 수집, 결과 해석 | [운영·개발 참고서](docs/reference.md) |
| 소스에서 빌드하거나 Linux에서 실행하기 | [운영·개발 참고서](docs/reference.md#소스에서-windows-exe-빌드) |

실제 현장 정보가 든 `site.json`과 결과 폴더는 장비 담당자와 정한 위치에 보관하세요. 공개 이슈에는 오류 문구와 사용한 Windows 버전만으로 설명을 시작하면 됩니다.
