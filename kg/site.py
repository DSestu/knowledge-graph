"""Site: build (or serve) a Quartz static site with graph view from knowledge/."""
import shutil
import subprocess
from pathlib import Path

QUARTZ = "https://github.com/jackyzha0/quartz.git"
CACHE = Path.home() / ".cache" / "kg"  # outside the vault so Quartz never indexes its own files


def site(vault, serve=False):
    for tool in ("git", "npm", "npx"):
        if not shutil.which(tool):
            raise SystemExit(f"kg site needs `{tool}` (Node 22+ and git)")
    vault = Path(vault).resolve()
    quartz = CACHE / "quartz"
    if not quartz.exists():
        subprocess.run(["git", "clone", "--depth", "1", QUARTZ, str(quartz)], check=True)
        subprocess.run(["npm", "ci"], cwd=quartz, check=True)
    out = CACHE / "sites" / vault.parent.name
    cmd = ["npx", "quartz", "build", "-d", str(vault), "-o", str(out)] + (["--serve"] if serve else [])
    subprocess.run(cmd, cwd=quartz, check=True)
    return out
