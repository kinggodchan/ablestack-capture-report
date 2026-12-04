# Rocky Linux 9 폐쇄망에서 보고서 만들기

[프로젝트 홈](../README.md) · [운영·개발 참고서](reference.md)

Rocky Linux 9 **x86_64**용 RPM입니다. 보고서 프로그램과 실행용 셸 파일, Python·curl·Chromium·ChromeDriver·한글 글꼴을 준비하는 데 필요한 패키지가 들어 있습니다.

터미널에서 `cat /etc/rocky-release`와 `uname -m`을 실행하면 Rocky Linux 버전과 CPU 종류를 확인할 수 있습니다.

## 1. 설치 파일 가져오기

[릴리스 페이지](https://github.com/mincheol-jeong/ablestack-capture-report/releases/latest)의 **Assets**에서 **`ablestack-capture-report-1.2.0-1.el9.x86_64.rpm`**을 받습니다. 폐쇄망이라면 인터넷이 되는 컴퓨터에서 받아 현장이 허용한 방법으로 옮기세요.

`.sha256` 파일도 받았다면 설치 파일과 같은 폴더에서 아래 명령으로 파일을 확인할 수 있습니다.

```bash
sha256sum -c ablestack-capture-report-1.2.0-1.el9.x86_64.rpm.sha256
```

## 2. RPM 설치하기

설치 파일이 있는 곳에서 다음 명령을 실행합니다.

```bash
sudo rpm -Uvh ./ablestack-capture-report-1.2.0-1.el9.x86_64.rpm
```

설치를 마치면 프로그램과 `CaptureReport.sh`가 `/opt/ablestack-capture-report/`에 생깁니다. 필요한 패키지 파일도 이 폴더 안에 준비됩니다.

네트워크를 끈 Rocky Linux 9.9 x86_64 컨테이너에서 RPM 설치, 실행 스크립트의 패키지 준비와 PPTX 생성을 확인했습니다.

## 3. 터미널에서 설정하고 보고서 만들기

보고서를 저장할 폴더를 만들고 **일반 사용자**로 실행하세요.

```bash
mkdir -p ~/ablestack-report
cd ~/ablestack-report
bash /opt/ablestack-capture-report/CaptureReport.sh
```

1. 스크립트는 필요한 패키지가 준비되어 있는지 확인합니다. 설치가 필요하면 `sudo`를 사용해 RPM에 들어 있는 패키지로 설치합니다. 환경에 따라 이때 `sudo` 비밀번호를 묻습니다.
2. 작업 폴더에 `site.json`이 있으면 기존 설정을 사용할지 묻습니다. `y`를 누르면 기존 설정으로 진행합니다. `n`을 누르면 새 값을 입력하고 이전 파일을 `site.backup-*.json`으로 보관합니다.
3. 새 설정에서는 **HCI, VM, Standalone** 중 현장 구성을 고릅니다. 작업명, 작업자, 호스트 수, Cube의 IP·포트·계정을 입력합니다. Mold와 Wall 계정도 입력하고, HCI에서는 Glue의 IP·포트·계정을 입력합니다. Wall은 Mold에 입력한 CCVM IP를 사용합니다.
4. 입력을 마치면 같은 폴더에 `site.json`을 저장하고 바로 캡처를 시작합니다. 콘솔 마지막에 표시된 경로 또는 `output/<실행번호>/report.pptx`에서 보고서를 엽니다.

비밀번호를 입력하는 동안에는 화면에 글자가 나오지 않습니다. 다음부터는 `ablestack-capture-report` 명령으로도 같은 스크립트를 실행할 수 있습니다. 기존 설정의 캡처 목록만 확인하려면 `ablestack-capture-report site.json --check`를 실행합니다.

HA(고가용성)와 네트워크 이중화 같은 기능 테스트는 현장에서 직접 수행하고, 결과는 PPTX에 직접 작성하세요.

## 설치 파일을 다시 만드는 방법

인터넷에 연결된 Rocky Linux 9 x86_64에서 저장소를 내려받고 프로젝트 폴더에서 실행합니다.

```bash
sudo bash linux/build-offline.sh
```

빌드할 때 Rocky Linux와 EPEL 저장소에서 RPM을 받습니다. 빌드가 끝나면 `dist/ablestack-capture-report-1.2.0-1.el9.x86_64.rpm`이 생깁니다. 대상 PC에는 이 파일을 옮겨 설치합니다. 설치된 `/opt/ablestack-capture-report/rpm-manifest.tsv`에서 포함된 RPM의 버전, 아키텍처, 소스 RPM 이름과 라이선스를 확인할 수 있습니다. [Rocky Linux 저장소 안내](https://docs.rockylinux.org/uk/teams/rel_eng/repo/) · [EPEL ChromeDriver 패키지](https://packages.fedoraproject.org/pkgs/chromium/chromedriver/)
