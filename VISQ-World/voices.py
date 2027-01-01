"""Install Rhubarb Lip Sync for original human-recorded voice-over."""
import hashlib
import subprocess
import zipfile
from pathlib import Path

URL = "https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/Rhubarb-Lip-Sync-1.14.0-Windows.zip"
SHA256 = "62fa416a8d5e382a3828ee4bef358ce520d0b4cabdeaea75a7ac266d098d1fe3"


def setup():
    archive = Path("tools/rhubarb.zip")
    archive.parent.mkdir(parents=True, exist_ok=True)
    if not archive.is_file():
        subprocess.run(["curl", "-fsSL", "--retry", "2", "--max-time", "600",
                        URL, "-o", str(archive)], check=True)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Rhubarb archive SHA-256 mismatch.")
    with zipfile.ZipFile(archive) as bundle:
        bundle.extractall("tools")
    print("Rhubarb Lip Sync is ready for original recorded audio.")


if __name__ == "__main__":
    import sys
    if sys.argv[1:] != ["setup"]:
        raise SystemExit("Usage: python voices.py setup")
    setup()
