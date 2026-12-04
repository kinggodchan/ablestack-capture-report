#!/usr/bin/env bash
set -euo pipefail
umask 077

source /etc/os-release
if [[ ${ID:-} != rocky || ${VERSION_ID%%.*} != 9 || $(uname -m) != x86_64 ]]; then
    echo '이 설치 파일은 Rocky Linux 9 x86_64용입니다.' >&2
    exit 1
fi
if (( EUID != 0 )); then
    printf '관리자 권한으로 설치하세요. sudo bash %q\n' "$0" >&2
    exit 1
fi

work=$(mktemp -d /var/tmp/ablestack-capture-report.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
payload_line=$(awk '/^__ABLESTACK_OFFLINE_PAYLOAD__$/ { print NR + 1; exit }' "$0")
echo '내장 패키지를 푸는 중입니다.'
if ! tail -n "+$payload_line" -- "$0" | tar -xzf - -C "$work"; then
    echo 'RPM이 들어 있는 완성된 설치 파일을 다시 확인하세요.' >&2
    exit 1
fi

mapfile -t packages < "$work/packages.txt"
repo=ablestack-capture-report-offline
keys="file://$work/keys/RPM-GPG-KEY-Rocky-9 file://$work/keys/RPM-GPG-KEY-EPEL-9"
echo '내장 RPM에서 필요한 패키지를 확인하고 설치합니다.'
dnf -y --noplugins --disablerepo='*' \
    --repofrompath="$repo,file://$work/rpms" --enablerepo="$repo" \
    --setopt=install_weak_deps=False --setopt="$repo.gpgcheck=True" --setopt="$repo.gpgkey=$keys" \
    install "${packages[@]}"

app=/opt/ablestack-capture-report
install -d -m 0755 "$app" /usr/local/bin
install -m 0644 -- "$work/app/"* "$work/rpm-manifest.tsv" "$app/"
install -m 0755 "$work/launcher" "$app/launcher"
cat > "$work/ablestack-capture-report" <<'EOF'
#!/bin/sh
exec /opt/ablestack-capture-report/launcher "$@"
EOF
install -m 0755 "$work/ablestack-capture-report" /usr/local/bin/ablestack-capture-report
printf '\n설치 완료. 예시 설정은 %s에 있습니다.\n' "$app"
echo '보고서를 만들 폴더에서 일반 사용자로 ablestack-capture-report 명령을 실행하세요.'
exit 0
__ABLESTACK_OFFLINE_PAYLOAD__
