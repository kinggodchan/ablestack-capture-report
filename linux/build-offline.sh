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
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

bundle=$work/bundle
rpmbuild_dir=$work/rpmbuild
install -d "$bundle"/{app,keys,rpms} "$rpmbuild_dir/SOURCES" "$output_dir"
cp -- browser.py capture_pages.py capture_report.py config.py console_text.py report.py \
    layout.pptx hci.example.json vm.example.json standalone.example.json "$bundle/app/"
install -m 0755 linux/CaptureReport.sh "$bundle/CaptureReport.sh"

cat > "$bundle/packages.txt" <<'EOF'
python3
/usr/bin/curl
chromium
chromedriver
google-noto-sans-cjk-ttc-fonts
EOF
mapfile -t packages < "$bundle/packages.txt"

dnf -y --noplugins --disablerepo='*' --enablerepo=baseos,appstream,extras \
    install createrepo_c epel-release golang rpm-build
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

tar -C "$bundle" -cf "$rpmbuild_dir/SOURCES/capture-report-payload.tar" .
rpmbuild -bb --define "_topdir $rpmbuild_dir" --define "dist .el9" linux/ablestack-capture-report.spec
packages=("$rpmbuild_dir/RPMS/x86_64/"ablestack-capture-report-*.rpm)
if [[ ${#packages[@]} != 1 || ! -f ${packages[0]} ]]; then
    echo '빌드 결과에서 설치용 RPM 하나를 찾지 못했습니다.' >&2
    exit 1
fi
filename=${packages[0]##*/}
mv -f -- "${packages[0]}" "$output_dir/$filename"
(
    cd -- "$output_dir"
    sha256sum "$filename" > "$filename.sha256"
)
printf '설치 파일을 만들었습니다. %s\n' "$output_dir/$filename"
