#!/usr/bin/env bash
set -euo pipefail

source /etc/os-release
if [[ ${ID:-} != rocky || ${VERSION_ID%%.*} != 9 || $(uname -m) != x86_64 ]]; then
    echo 'Rocky Linux 9 x86_64에서 이 파일을 빌드하세요.' >&2
    exit 1
fi
if (( EUID != 0 )); then
    echo '빌드는 관리자 권한으로 실행하세요.' >&2
    exit 1
fi

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
output_dir=$PWD/dist
installer=$output_dir/CaptureReport-Rocky9-x86_64.sh
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

bundle=$work/bundle
install -d "$bundle"/{app,keys,rpms} "$output_dir"
cp -- browser.py capture_pages.py capture_report.py config.py console_text.py report.py \
    layout.pptx hci.example.json vm.example.json standalone.example.json "$bundle/app/"

cat > "$bundle/packages.txt" <<'EOF'
python3
/usr/bin/curl
chromium
chromedriver
google-noto-sans-cjk-ttc-fonts
EOF
mapfile -t packages < "$bundle/packages.txt"

dnf -y --noplugins --disablerepo='*' --enablerepo=baseos,appstream,extras \
    install createrepo_c epel-release golang
CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -trimpath -ldflags="-s -w" -o "$bundle/launcher" .

# An empty RPM database includes dependencies that happen to be present on the build host.
dnf -y --noplugins --installroot="$work/installroot" --releasever=9 \
    --setopt=reposdir=/etc/yum.repos.d --setopt=varsdir=/etc/dnf/vars,/etc/yum/vars \
    --setopt=module_platform_id=platform:el9 --setopt=install_weak_deps=False \
    --disablerepo='*' --enablerepo=baseos,appstream,crb,epel \
    install --downloadonly --downloaddir="$bundle/rpms" "${packages[@]}"

cp -- /etc/pki/rpm-gpg/RPM-GPG-KEY-{Rocky-9,EPEL-9} "$bundle/keys/"
rpm --root "$work/installroot" --import "$bundle/keys/"*
rpmkeys --root "$work/installroot" --checksig "$bundle/rpms/"*.rpm
rpm --root "$work/installroot" -qp \
    --qf '%{NAME}\t%{VERSION}-%{RELEASE}\t%{ARCH}\t%{SOURCERPM}\t%{LICENSE}\n' \
    "$bundle/rpms/"*.rpm | LC_ALL=C sort > "$bundle/rpm-manifest.tsv"
createrepo_c "$bundle/rpms"

staged=$(mktemp "$output_dir/.CaptureReport-Rocky9.XXXXXXXX")
trap 'rm -f -- "$staged"; rm -rf -- "$work"' EXIT
cat linux/install-offline.sh > "$staged"
tar -C "$bundle" -czf - . >> "$staged"
chmod 0755 "$staged"
mv -f -- "$staged" "$installer"
(
    cd -- "$output_dir"
    sha256sum "${installer##*/}" > "${installer##*/}.sha256"
)
printf '설치 파일을 만들었습니다. %s\n' "$installer"
