"""DNF command that can add packages while preserving installed RPMs."""

import dnf
import dnf.exceptions
from dnf.cli.commands.install import InstallCommand


class InstallOnlyCommand(InstallCommand):
    aliases = ("capture-report-install-only",)
    summary = "Install CaptureReport dependencies without replacing installed packages"


class ProtectInstalledRPMs(dnf.Plugin):
    name = "capture_report_install_only"

    def __init__(self, base, cli):
        super().__init__(base, cli)
        if cli:
            cli.register_command(InstallOnlyCommand)

    def resolved(self):
        transaction = self.base.transaction
        if transaction and transaction.remove_set:
            names = ", ".join(sorted(str(package) for package in transaction.remove_set))
            raise dnf.exceptions.Error(f"기존 RPM을 변경해야 하므로 설치를 중단합니다. 대상: {names}")

    # Check again with the RPM database locked, just before the transaction.
    pre_transaction = resolved
