"""
Модуль автообновления MAX Checker
Проверяет GitHub releases и обновляет программу
"""
from __future__ import annotations
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import URLError

GITHUB_API = "https://api.github.com/repos/B0TN3T01/MAX-checker/releases/latest"
GITHUB_DOWNLOAD = "https://github.com/B0TN3T01/MAX-checker/releases/latest/download/MAX_Checker.zip"


def get_current_version() -> str:
    """Читает текущую версию из version.txt рядом с exe или скриптом."""
    try:
        # При запуске из EXE
        if getattr(sys, 'frozen', False):
            base = Path(sys.executable).parent
        else:
            base = Path(__file__).parent
        v = (base / "version.txt").read_text(encoding="utf-8").strip()
        return v
    except Exception:
        return "0.0.0"


def check_for_update() -> dict | None:
    """
    Проверяет наличие обновления на GitHub.
    Возвращает dict с {'version': str, 'url': str, 'notes': str} или None.
    """
    try:
        req = Request(GITHUB_API, headers={"User-Agent": "MAX-Checker-Updater"})
        with urlopen(req, timeout=5) as r:
            data = json.loads(r.read().decode())

        latest = data.get("tag_name", "").lstrip("v")
        current = get_current_version()

        if _version_newer(latest, current):
            # Ищем zip в assets
            url = GITHUB_DOWNLOAD
            for asset in data.get("assets", []):
                if asset["name"].endswith(".zip"):
                    url = asset["browser_download_url"]
                    break
            return {
                "version": latest,
                "url": url,
                "notes": data.get("body", "")[:200],
            }
    except Exception:
        pass
    return None


def _version_newer(latest: str, current: str) -> bool:
    """Сравнивает версии вида 1.2.3"""
    try:
        l = tuple(int(x) for x in latest.split("."))
        c = tuple(int(x) for x in current.split("."))
        return l > c
    except Exception:
        return False


def download_and_install(url: str, on_progress=None) -> bool:
    """
    Скачивает ZIP, распаковывает поверх текущей папки, перезапускает.
    on_progress(percent: int) — колбэк прогресса.
    """
    try:
        # Определяем папку назначения
        if getattr(sys, 'frozen', False):
            dest = Path(sys.executable).parent
        else:
            dest = Path(__file__).parent

        # Скачиваем во временный файл
        tmp_zip = Path(tempfile.mktemp(suffix=".zip"))
        req = Request(url, headers={"User-Agent": "MAX-Checker-Updater"})

        with urlopen(req, timeout=30) as r:
            total = int(r.headers.get("Content-Length", 0))
            downloaded = 0
            chunk_size = 8192
            with open(tmp_zip, "wb") as f:
                while True:
                    chunk = r.read(chunk_size)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total and on_progress:
                        on_progress(int(downloaded / total * 100))

        if on_progress:
            on_progress(100)

        # Распаковываем
        with zipfile.ZipFile(tmp_zip, "r") as z:
            for member in z.namelist():
                target = dest / member
                # Не перезаписываем config.py и settings.json
                if member in ("config.py", "settings.json", "proxies.txt"):
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(member) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)

        tmp_zip.unlink(missing_ok=True)

        # Перезапускаем
        _restart()
        return True

    except Exception as e:
        print(f"[Updater] Error: {e}")
        return False


def _restart():
    """Перезапускает программу."""
    if getattr(sys, 'frozen', False):
        exe = sys.executable
        subprocess.Popen([exe])
    else:
        python = sys.executable
        script = str(Path(__file__).parent / "gui.py")
        subprocess.Popen([python, script])
    sys.exit(0)
