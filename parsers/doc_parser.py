from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def parse_doc(path: Path) -> tuple[str, int | None, str]:
    antiword = shutil.which("antiword")
    if not antiword:
        return "", None, "antiword_missing"

    try:
        result = subprocess.run(
            [antiword, str(path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=30,
            check=False,
        )
        if result.returncode != 0:
            return "", None, "parse_error"
        text = (result.stdout or "").strip()
        return text, None, "ok" if text else "empty"
    except Exception:
        return "", None, "parse_error"
