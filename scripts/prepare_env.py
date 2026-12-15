"""Creates backend/.env and frontend/.env.local on first run. Never overwrites existing files."""
import secrets
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

env = ROOT / "backend" / ".env"
if not env.exists():
    text = (ROOT / "backend" / ".env.example").read_text(encoding="utf-8")
    text = text.replace("change-me-to-a-long-random-string", secrets.token_urlsafe(50))
    env.write_text(text, encoding="utf-8")
    print("Created backend/.env")

local = ROOT / "frontend" / ".env.local"
if not local.exists():
    shutil.copy(ROOT / "frontend" / ".env.example", local)
    print("Created frontend/.env.local")
