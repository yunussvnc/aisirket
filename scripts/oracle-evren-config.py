"""Split a legacy Oracle environment file without printing credentials."""
import os
import re
import stat
import sys
import tempfile
from pathlib import Path

EVREN_SETTING = re.compile(r"^\s*(?:export\s+)?(EVREN_[A-Z0-9_]+)\s*=(.*)$")


def regular(path: Path) -> None:
    if not stat.S_ISREG(path.lstat().st_mode):
        raise SystemExit(f"Normal dosya gerekli: {path.name}")


def migrate(production: Path, evren: Path) -> None:
    if os.geteuid() != 0 or production == evren:
        raise SystemExit("Ayrı dosyalarla root olarak çalıştırın.")
    regular(production)
    os.chmod(production, 0o600)
    os.chown(production, 0, 0)
    if not os.path.lexists(evren):
        settings = {}
        for line in production.read_text(encoding="utf-8").splitlines():
            match = EVREN_SETTING.fullmatch(line)
            if match:
                settings[match[1]] = match[2]
        settings.setdefault("EVREN_ENABLED", "false")
        settings["PAID_API_ENABLED"] = "false"
        descriptor, temporary = tempfile.mkstemp(dir=evren.parent, prefix=".evren-")
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as out:
                out.writelines(f"{name}={value}\n" for name, value in settings.items())
                os.fchown(out.fileno(), 0, 1000)
                os.fchmod(out.fileno(), 0o640)
            os.link(temporary, evren)
        finally:
            os.unlink(temporary)
    regular(evren)
    os.chown(evren, 0, 1000)
    os.chmod(evren, 0o640)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Kullanım: oracle-evren-config.py PRODUCTION_ENV EVREN_ENV")
    migrate(Path(sys.argv[1]), Path(sys.argv[2]))
