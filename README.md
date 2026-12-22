# ABLESTACK 구축 완료 보고서

ABLESTACK 관리 화면에 접속해 필요한 화면을 찍고 **PowerPoint 보고서**를 만드는 도구입니다. 작업명과 작업자를 입력하면 캡처한 화면과 확인 항목이 보고서에 들어갑니다.

## 최신 배포 파일

**v1.4.5**의 Windows EXE와 Linux RPM입니다. Linux는 ABLESTACK OS의 기반 버전이나 일반 Rocky Linux의 버전에 맞는 파일을 선택하세요. **[v1.4.5 릴리스 노트](https://github.com/kinggodchan/ablestack-capture-report/releases/tag/v1.4.5)** · [전체 버전별 변경 사항](https://github.com/kinggodchan/ablestack-capture-report/releases)

v1.4.5부터 보고서가 **구축결과서 형식**(표지, 기본 개요, 일정계획, 아키텍처 구성도, 구성 계획(HW·NW·IP), 설치 현황(SW))으로 만들어집니다. [보고서 구성](#보고서-예시) v1.4.4부터 보안 설정으로 Mold를 HTTPS로 바꾼 현장도 지원합니다. 설정 화면에서 Mold IP를 입력한 뒤 `Mold에 HTTPS로 접속할까요?`에 `y`를 입력하세요. v1.4.3부터 Mold의 **이미지 > ISO** 목록을 템플릿 다음에 캡처합니다.

| 실행 환경 | 다운로드 | 설치·실행 가이드 |
| --- | --- | --- |
| Windows 10 이상, Windows Server 2019 이상 (x64) | [CaptureReport.exe](https://github.com/kinggodchan/ablestack-capture-report/releases/download/v1.4.5/CaptureReport.exe) | [Windows 처음 사용하기](docs/quickstart.md) |
| Rocky Linux 9.8 기반 (x86_64) | [`1.4.5-1.el9_8` RPM](https://github.com/kinggodchan/ablestack-capture-report/releases/download/v1.4.5/ablestack-capture-report-1.4.5-1.el9_8.x86_64.rpm) | [Linux 설치 가이드](docs/rocky9.md) |
| Rocky Linux 9.9 기반 (x86_64) | [`1.4.5-1.el9_9` RPM](https://github.com/kinggodchan/ablestack-capture-report/releases/download/v1.4.5/ablestack-capture-report-1.4.5-1.el9_9.x86_64.rpm) | [Linux 설치 가이드](docs/rocky9.md) |

Windows 10·11 및 Windows Server 2022에서 실행을 확인했고, v1.4.2 EXE의 폐쇄망 PPTX 생성은 Windows Server 2022에서 확인했습니다. Windows Server 2019 등 그 밖의 지원 대상 버전은 해당 환경에서 실행 테스트가 필요합니다.

Linux는 Rocky Linux 9.8·9.9 컨테이너에서 폐쇄망 설치와 PPTX 생성을 확인했습니다. 9.8용 RPM은 설치된 `glibc`와 Python 등 기존 시스템 패키지의 버전을 보존합니다.

## 빠르게 시작하기

### Windows

1. 위 표에서 `CaptureReport.exe`를 받고 작업 폴더에 넣습니다. 폐쇄망이라면 인터넷이 되는 PC에서 받아 허용된 방법으로 옮깁니다.
2. ABLESTACK 관리 화면에 접속할 수 있는 Windows PC에서 EXE를 더블클릭합니다. 현장 구성, 작업명, 장비 IP와 로그인 정보를 입력합니다.
3. EXE 옆 `output/<실행번호>/report.pptx`를 엽니다.

인터넷 연결 환경과 폐쇄망에서 같은 EXE를 사용합니다. 폐쇄망에서는 EXE에 들어 있는 패키지를 사용하며, 자동 브라우저 선택은 설치된 Chrome·Edge 또는 내장 Chromium을 사용합니다. 콘솔은 Windows 사용자 표시 언어에 따라 한국어 또는 영어로 표시됩니다.

### ABLESTACK OS와 Rocky Linux

1. `cat /etc/rocky-release`로 기반 버전을 확인하고 위 표에서 해당 RPM을 받습니다.
2. ABLESTACK OS에서는 `aspkg -Uvh`, 일반 Rocky Linux에서는 `rpm -Uvh`로 받은 RPM을 설치하거나 업그레이드합니다. [설치 명령 예시](docs/rocky9.md#2-rpm-설치하기)
3. 보고서를 저장할 폴더에서 `bash /usr/share/ablestack/CaptureReport.sh`를 실행합니다. `root`와 일반 사용자 모두 같은 명령을 사용합니다. ABLESTACK OS에서는 `aspkg`로 설치 여부를 확인하고, 빠진 패키지는 `aspm`으로 내장 저장소에서 설치합니다.
4. 설정 입력이 끝나면 작업 폴더의 `output/<실행번호>/report.pptx`를 엽니다.

### 기본 접속 포트

| Cube | Glue | Mold | Wall |
| --- | --- | --- | --- |
| `19090` | `18443` | `18080` | `18081` |

Windows와 Linux 모두 포트 질문에서 Enter를 누르면 기본값을 사용합니다. 현장 포트가 다르면 직접 입력하세요. 기존 `site.json`에 포트나 전체 URL이 지정되어 있으면 그 값을 사용합니다.

## 보고서 예시

보고서는 구축결과서 형식으로 만들어집니다. 표지 다음에 **1. 기본 개요, 2. 일정계획, 3. 아키텍처 구성도, 4. 구성 계획(HW), 5. 구성 계획(NW), 6. 구성 계획(IP)**이 오고, 7번부터 캡처 화면이 `N. 설치 현황(SW) - 1번 호스트 개요`, `Mold(클라우드센터) 대시보드` 같은 제목으로 이어집니다.

- IP 구성 계획에는 설정한 호스트, Glue, Mold, Wall 주소가 자동으로 들어갑니다. IPMI, Subnet, Gateway와 HW 사양, 일정, 구성도는 작업자가 PowerPoint에서 채웁니다.
- 기본 개요의 일정, 장소, 작업자는 `site.json`의 `overview`에 적어 두면 자동으로 들어갑니다. 비워 두면 빨간 `(작성 필요)`로 표시됩니다. [설정 방법](docs/reference.md)
- 캡처 화면 아래에는 확인 항목, 대상 주소, 기록 시각이 작게 표시됩니다. 캡처 원본은 `screenshots`, 대상별 결과는 `results.json`에서 확인할 수 있습니다.

## 어떤 화면이 들어가나요?

| 화면 | 수집 내용 |
| --- | --- |
| **Cube** | 호스트별 개요, 저장소, 네트워크, ABLESTACK, 터미널. HCI는 호스트별 SCVM 터미널도 수집합니다. CCVM 터미널은 지정한 마스터 호스트에서 한 번 수집합니다. |
| **Mold** | 대시보드, 가상머신, 네트워크, 템플릿, ISO, 인프라 정보. 존재하는 물리 네트워크와 트래픽 유형도 캡처합니다. |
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
| 폐쇄망 Rocky Linux 9.8·9.9에서 설치하고 PPTX 만들기 | [Linux 설치 가이드](docs/rocky9.md) |
| 설정 파일 수정, 터미널 수집, 결과 해석 | [운영·개발 참고서](docs/reference.md) |
| 소스에서 Windows EXE나 Linux RPM 빌드 | [Windows EXE 빌드](docs/reference.md#소스에서-windows-exe-빌드) · [Linux RPM 빌드](docs/rocky9.md#설치-파일을-다시-만드는-방법) |

실제 현장 정보가 든 `site.json`과 결과 폴더는 장비 담당자와 정한 위치에 보관하세요. 공개 이슈에는 오류 문구와 사용한 Windows 버전만으로 설명을 시작하면 됩니다.
