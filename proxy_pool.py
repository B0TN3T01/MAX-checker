from __future__ import annotations
import itertools
from pathlib import Path


class ProxyPool:
    """Читает прокси из файла (ip:port:login:password) и ротирует по кругу."""

    def __init__(self, path: str) -> None:
        raw = Path(path).read_text(encoding='utf-8').splitlines()
        self._proxies = [l.strip() for l in raw if l.strip() and not l.startswith('#')]
        if not self._proxies:
            raise ValueError(f"Прокси-файл пустой: {path}")
        self._cycle = itertools.cycle(self._proxies)
        print(f"[ProxyPool] Загружено прокси: {len(self._proxies)}")

    def next(self) -> str:
        return next(self._cycle)

    def __len__(self) -> int:
        return len(self._proxies)
