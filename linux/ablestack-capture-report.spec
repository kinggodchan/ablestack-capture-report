%global appdir /opt/ablestack-capture-report
%global debug_package %{nil}
%global _build_id_links none
%global _binary_payload w3.zstdio

Name:           ablestack-capture-report
Version:        1.2.0
Release:        1%{?dist}
Summary:        ABLESTACK capture reports for offline Rocky Linux 9 systems
License:        LicenseRef-CaptureReport AND LicenseRef-Bundled-RPMs
URL:            https://github.com/mincheol-jeong/ablestack-capture-report
Source0:        capture-report-payload.tar
ExclusiveArch:  x86_64
Requires:       rocky-release >= 9
Requires:       rocky-release < 10
Requires:       dnf
Requires:       rpm

%description
Installs the ABLESTACK capture report launcher and a signed-package RPM
repository on disk. CaptureReport.sh prepares the capture dependencies
from that repository on its first run and then starts the report tool.
Bundled RPM licenses are listed in rpm-manifest.tsv.

%prep
%setup -q -c

%install
install -d %{buildroot}%{appdir} %{buildroot}%{_bindir}
cp -a app/. %{buildroot}%{appdir}/
cp -a keys rpms %{buildroot}%{appdir}/
install -m 0644 packages.txt rpm-manifest.tsv %{buildroot}%{appdir}/
install -m 0755 launcher CaptureReport.sh %{buildroot}%{appdir}/
ln -s %{appdir}/CaptureReport.sh %{buildroot}%{_bindir}/ablestack-capture-report

%files
%{appdir}
%{_bindir}/ablestack-capture-report
