"""Install into a project-local venv and build the React app on Windows/Linux/macOS."""

import argparse
import os
import re
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(args, cwd=ROOT):
    subprocess.run([str(arg) for arg in args], cwd=cwd, check=True)


def check_prerequisites():
    if sys.version_info < (3, 12):
        raise RuntimeError("Python 3.12 veya daha yeni bir sürüm gerekli.")
    node = shutil.which("node")
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not node or not npm:
        raise RuntimeError("Node.js 22.12+ veya 24 LTS ve npm kurulu olmalı; kurulumdan sonra terminali yeniden açın.")
    version = subprocess.check_output([node, "--version"], text=True).strip()
    match = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)", version)
    if not match or tuple(map(int, match.groups())) < (22, 12, 0):
        raise RuntimeError(f"Node.js 22.12+ gerekli; bulunan sürüm: {version}")
    print(f"Python {sys.version.split()[0]} / Node {version}: hazır", flush=True)
    return npm


def main():
    # Redirected Windows CI terminals can default to cp1252, which cannot encode
    # Turkish messages. Keep setup output consistent without OS locale changes.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Sadece ön gereksinimleri kontrol et; dosyaları değiştirme.")
    args = parser.parse_args()
    npm = check_prerequisites()
    if args.check:
        return
    environment = ROOT / ".venv"
    python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.exists():
        print("Proje içinde .venv oluşturuluyor…", flush=True)
        venv.EnvBuilder(with_pip=True).create(environment)
    run([python, "-m", "pip", "install", "-r", "requirements.txt"])
    run([npm, "ci", "--no-audit", "--no-fund"], cwd=ROOT / "frontend")
    run([npm, "run", "build"], cwd=ROOT / "frontend")
    destination = ROOT / ".env"
    if not destination.exists():
        shutil.copyfile(ROOT / ".env.example", destination)
        if os.name != "nt":
            destination.chmod(0o600)
        print("Anahtarsız, kurallı mod için yerel .env oluşturuldu. Gemini isterseniz kendi anahtarınızı yalnızca bu dosyaya ekleyin.", flush=True)
    else:
        print("Mevcut .env korundu; anahtarlar ekrana yazılmadı.", flush=True)
    print("\nKurulum tamamlandı. Başlatma komutu:", flush=True)
    print(f'"{python}" scripts/run.py\nAdres: http://127.0.0.1:8000', flush=True)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        # Commands carry no secrets; never inspect the .env file here.
        print(f"Kurulum tamamlanamadı: {exc}", file=sys.stderr)
        sys.exit(1)
