from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "FileMind"
APP_VERSION = "1.0.0"

SUPPORTED_EXTENSIONS = {".pdf", ".doc", ".docx", ".txt"}

SKIP_DIR_NAMES = {
    "windows",
    "program files",
    "program files (x86)",
    "programdata",
    "appdata",
    "system volume information",
    "$recycle.bin",
    "temp",
    "tmp",
    "node_modules",
    ".git",
    ".venv",
    "__pycache__",
}

TEMP_FILE_PREFIXES = {"~$", ".~"}
TEMP_FILE_SUFFIXES = {".tmp", ".temp", ".bak"}

DEFAULT_CATEGORIES = [
    "Навчання",
    "Робота",
    "Фінанси",
    "Договори",
    "Особисті документи",
    "Наукові роботи",
    "Технічна документація",
    "Звіти",
    "Заяви",
    "Інше",
]

# Локальне сховище в профілі користувача
LOCAL_APPDATA = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
APP_DATA_DIR = LOCAL_APPDATA / APP_NAME
APP_DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = APP_DATA_DIR / "filemind.db"
LOG_PATH = APP_DATA_DIR / "filemind.log"

PAGE_SIZE = 200
MAX_DESCRIPTION_WORDS = 50
MIN_DESCRIPTION_WORDS = 30

DARK_THEME = "dark"
LIGHT_THEME = "light"
