"""
Пул аккаунтов МАКСа с привязкой аккаунт → прокси.
Каждый аккаунт всегда ходит через один и тот же прокси.
"""
from __future__ import annotations
import asyncio
import json
import re
import time
from dataclasses import dataclass, field


def _parse_account_line(line: str):
    """Парсит строку аккаунта, возвращает (token, device_id) или None."""
    line = line.strip()
    if not line or line.startswith('#'):
        return None

    # Формат 1: простой token:device_id
    if not line.startswith('session') and not line.startswith('local'):
        parts = line.split(':', 1)
        if len(parts) == 2 and len(parts[0]) > 10 and len(parts[1]) > 10:
            return parts[0].strip(), parts[1].strip()

    # Формат 2: браузерный экспорт (одинарные или двойные кавычки)
    try:
        # device_id
        device_m = re.search(r"__oneme_device_id['\"],\s*['\"]([^'\"]+)['\"]", line)

        # token — ищем напрямую по ключу в JSON
        token_m = re.search(r'"token"\s*:\s*"([A-Za-z0-9_\-]+)"', line)

        if device_m and token_m:
            device_id = device_m.group(1)
            token = token_m.group(1)
            if token and device_id:
                return token, device_id
    except Exception:
        pass

    return None


@dataclass
class MaxAccount:
    token: str
    device_id: str
    proxy: str | None = None        # привязанный прокси
    cooldown: float = 1.2
    _last_used: float = field(default=0.0, repr=False)
    _in_use: bool = field(default=False, repr=False)
    _errors: int = field(default=0, repr=False)
    _dead: bool = field(default=False, repr=False)

    @property
    def available_at(self) -> float:
        return self._last_used + self.cooldown

    @property
    def is_available(self) -> bool:
        return not self._in_use and not self._dead and time.monotonic() >= self.available_at

    def mark_used(self):
        self._last_used = time.monotonic()
        self._in_use = True

    def release(self, success: bool = True):
        self._in_use = False
        if success:
            self._errors = 0
        else:
            self._errors += 1
            if self._errors >= 3:
                self._dead = True

    def mark_dead(self):
        self._dead = True

    @property
    def short_id(self) -> str:
        return self.token[:12] + "..."

    @property
    def proxy_short(self) -> str:
        if not self.proxy:
            return "прямой"
        parts = self.proxy.split(':')
        return f"{parts[0]}:{parts[1]}" if len(parts) >= 2 else self.proxy


class AccountPool:
    def __init__(
        self,
        account_lines: list[str],
        proxy_lines: list[str] | None = None,
        cooldown: float = 1.2
    ) -> None:
        self._accounts: list[MaxAccount] = []
        self._lock = asyncio.Lock()

        # Парсим прокси
        proxies: list[str] = []
        if proxy_lines:
            for line in proxy_lines:
                line = line.strip()
                if line and not line.startswith('#'):
                    proxies.append(line)

        # Парсим аккаунты и привязываем прокси
        for i, line in enumerate(account_lines):
            parsed = _parse_account_line(line)
            if parsed:
                token, device_id = parsed
                # Привязываем прокси по индексу — если прокси меньше чем аккаунтов,
                # распределяем по кругу; если прокси нет — прямое подключение
                proxy = proxies[i % len(proxies)] if proxies else None
                self._accounts.append(MaxAccount(
                    token=token,
                    device_id=device_id,
                    proxy=proxy,
                    cooldown=cooldown,
                ))

        if not self._accounts:
            raise ValueError("Нет валидных аккаунтов")

        # Выводим карту привязок
        print(f"[AccountPool] Загружено аккаунтов: {len(self._accounts)}, прокси: {len(proxies)}")
        for acc in self._accounts:
            print(f"  {acc.short_id} → {acc.proxy_short}")

    def __len__(self) -> int:
        return len(self._accounts)

    @property
    def alive_count(self) -> int:
        return sum(1 for a in self._accounts if not a._dead)

    async def acquire(self, timeout: float = 60.0) -> MaxAccount:
        """Ожидает и возвращает свободный аккаунт (с привязанным прокси)."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            async with self._lock:
                alive = [a for a in self._accounts if not a._dead]
                if not alive:
                    raise RuntimeError("Все аккаунты мертвы (токены протухли)")
                available = [a for a in alive if a.is_available]
                if available:
                    acc = available[0]
                    acc.mark_used()
                    return acc
                next_free = min(a.available_at for a in alive if not a._in_use)
                wait = max(0.05, next_free - time.monotonic())
            await asyncio.sleep(min(wait, 0.5))
        raise RuntimeError("Таймаут ожидания свободного аккаунта")

    def release(self, account: MaxAccount, success: bool = True):
        account.release(success)

    def mark_dead(self, account: MaxAccount):
        account.mark_dead()
        print(f"[AccountPool] {account.short_id} мёртв. Живых: {self.alive_count}")
