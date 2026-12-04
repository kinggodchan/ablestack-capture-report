# Rocky Linux 9 폐쇄망에서 보고서 만들기

[프로젝트 홈](../README.md) · [운영·개발 참고서](reference.md)

Rocky Linux 9 **x86_64**에서 실행하는 설치 파일입니다. Python, curl, Chromium, ChromeDriver, 한글 글꼴과 함께 필요한 RPM을 담았습니다. RPM은 Rocky Linux에서 프로그램을 설치할 때 쓰는 꾸러미 파일입니다.

터미널에서 `cat /etc/rocky-release`와 `uname -m`을 실행하면 Rocky Linux 버전과 CPU 종류를 확인할 수 있습니다.

## 1. 설치 파일 가져오기

[릴리스 페이지](https://github.com/mincheol-jeong/ablestack-capture-report/releases/latest)의 **Assets**에서 **`CaptureReport-Rocky9-x86_64.sh`**를 받습니다. 폐쇄망이라면 인터넷이 되는 컴퓨터에서 받아 현장이 허용한 방법으로 옮기세요.

`.sha256` 파일도 받았다면 설치 파일과 같은 폴더에서 아래 명령으로 파일을 확인할 수 있습니다.

```bash
sha256sum -c CaptureReport-Rocky9-x86_64.sh.sha256
```

## 2. 설치 파일 실행하기

설치 파일이 있는 곳에서 다음 명령을 실행합니다.

```bash
sudo bash CaptureReport-Rocky9-x86_64.sh
```

설치 프로그램은 파일 안에 들어 있는 로컬 저장소에서 필요한 RPM만 설치합니다. Chromium과 ChromeDriver는 같은 버전으로 준비합니다. 설치를 마치면 `ablestack-capture-report` 명령과 예시 설정을 사용할 수 있습니다.

네트워크를 끈 Rocky Linux 9.9 x86_64 컨테이너에서 처음 설치, 재설치, 테스트 화면 캡처와 PPTX 생성을 확인했습니다.

## 3. 설정 파일 만들고 보고서 열기

아래는 VM 현장의 예시입니다. **일반 사용자**로 실행하세요.

```bash
mkdir -p ~/ablestack-report
cd ~/ablestack-report
install -m 600 /opt/ablestack-capture-report/vm.example.json site.json
vi site.json
ablestack-capture-report site.json --check
ablestack-capture-report site.json --out ./output
```

1. HCI 현장에서는 `hci.example.json`, Standalone 현장에서는 `standalone.example.json`을 사용하세요.
2. `vi`에서 `i`를 누르고 `site.json`의 예시 IP, 계정, `CHANGE_ME`를 현장 값으로 바꾸세요. `Esc`를 누른 뒤 `:wq`와 Enter를 누르면 저장하고 나옵니다. 항목별 입력 방법은 [현장 JSON 작성](reference.md#현장-json-작성)을 참고하세요.
3. `--check`에서 캡처할 목록을 확인한 후 마지막 줄을 실행합니다. 콘솔에 표시된 경로에서 `report.pptx`를 엽니다.

HA(고가용성)와 네트워크 이중화 같은 기능 테스트는 현장에서 직접 수행하고, 결과는 PPTX에 직접 작성하세요.

## 설치 파일을 다시 만드는 방법

인터넷에 연결된 Rocky Linux 9 x86_64에서 저장소를 내려받고 프로젝트 폴더에서 실행합니다.

```bash
sudo bash linux/build-offline.sh
```

빌드할 때 Rocky Linux와 EPEL 저장소에서 RPM을 받습니다. 빌드가 끝나면 `dist/CaptureReport-Rocky9-x86_64.sh`가 생깁니다. 대상 PC에는 이 파일을 옮겨 설치합니다. 설치된 `/opt/ablestack-capture-report/rpm-manifest.tsv`에서 포함된 RPM의 버전, 아키텍처, 소스 RPM 이름과 라이선스를 확인할 수 있습니다. [Rocky Linux 저장소 안내](https://docs.rockylinux.org/uk/teams/rel_eng/repo/) · [EPEL ChromeDriver 패키지](https://packages.fedoraproject.org/pkgs/chromium/chromedriver/)
