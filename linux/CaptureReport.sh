#!/bin/bash
set -euo pipefail

app=$(dirname -- "$(readlink -f -- "$0")")
if (( EUID == 0 )); then
    echo '보고서를 저장할 폴더에서 일반 사용자로 CaptureReport.sh를 실행하세요.' >&2
    exit 1
fi

echo '캡처에 필요한 패키지 설치 여부를 확인하고 있습니다.'
mapfile -t packages < "$app/packages.txt"
for package in "${packages[@]}"; do
    if /usr/bin/rpm -q --quiet --whatprovides "$package"; then
        continue
    fi
    if ! command -v sudo >/dev/null; then
        echo '첫 패키지 설치에는 sudo가 필요합니다. 현장 관리자에게 문의하세요.' >&2
        exit 1
    fi
    repo=ablestack-capture-report-offline
    keys="file://$app/keys/RPM-GPG-KEY-Rocky-9 file://$app/keys/RPM-GPG-KEY-EPEL-9"
    echo 'RPM에 포함된 로컬 저장소에서 필요한 패키지를 설치합니다.'
    sudo -- /usr/bin/dnf -y --noplugins --disablerepo='*' --refresh \
        --repofrompath="$repo,file://$app/rpms" --enablerepo="$repo" \
        --setopt=install_weak_deps=False --setopt="$repo.gpgcheck=True" --setopt="$repo.gpgkey=$keys" \
        install "${packages[@]}"
    break
done

exec "$app/launcher" "$@"
