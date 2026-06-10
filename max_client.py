from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

import aiofiles
import websockets
try:
    from websockets.asyncio.client import ClientConnection as WebSocketClientProtocol
except ImportError:
    from websockets.client import WebSocketClientProtocol

from config import (
    HEADER_USER_AGENT,
    MAX_WS_DEBUG,
    WS_CONNECT_TIMEOUT,
    WS_DEBUG_LOG,
    WS_RECV_TIMEOUT,
)


class MaxError(Exception):
    pass

class TokenInvalid(MaxError):
    pass

class RateLimited(MaxError):
    pass

class ProxyError(MaxError):
    pass

class ProtocolError(MaxError):
    pass


@dataclass
class ContactResult:
    phone: str
    found: bool
    user_id: int | None = None
    name: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    username: str | None = None
    about: str | None = None
    photo_url: str | None = None
    last_seen: int | None = None
    raw: dict[str, Any] | None = None


OPCODE_HANDSHAKE     = 6
OPCODE_LOGIN         = 19
OPCODE_CONTACT_LOOKUP = 41


def _pick(d: dict[str, Any], *keys: str) -> Any:
    for k in keys:
        v = d.get(k)
        if v not in (None, "", 0):
            return v
    return None


def _pick_photo(d: dict[str, Any]) -> str | None:
    direct = _pick(d, "photoUrl", "photo_url", "avatarUrl", "avatar_url", "pictureUrl", "picture_url")
    if isinstance(direct, str):
        return direct
    photo = d.get("photo") or d.get("avatar") or d.get("picture")
    if isinstance(photo, dict):
        url = _pick(photo, "url", "original", "max", "big", "xl", "l", "m", "s")
        if isinstance(url, str):
            return url
        base_url = photo.get("baseUrl") or photo.get("base_url")
        photo_id = photo.get("photoId") or photo.get("id")
        if isinstance(base_url, str) and photo_id:
            return f"{base_url}/{photo_id}"
    if isinstance(photo, str):
        return photo
    return None


def _build_name(first: str | None, last: str | None, fallback: str | None) -> str | None:
    parts = [p for p in (first, last) if isinstance(p, str) and p.strip()]
    if parts:
        return " ".join(parts)
    return fallback if isinstance(fallback, str) and fallback.strip() else None


async def _debug_log(direction: str, payload: Any) -> None:
    if not MAX_WS_DEBUG:
        return
    try:
        dump = json.dumps(payload, ensure_ascii=True)
    except (TypeError, ValueError):
        dump = json.dumps({"_dump_error": repr(payload)[:500]})
    line = f"{time.time():.3f} {direction} {dump}\n"
    try:
        async with aiofiles.open(WS_DEBUG_LOG, "a", encoding="utf-8", errors="backslashreplace") as f:
            await f.write(line)
    except Exception:
        pass


def build_handshake_payload(device_id: str) -> dict[str, Any]:
    return {
        "userAgent": {
            "deviceType": "WEB",
            "locale": "ru",
            "deviceLocale": "ru",
            "osVersion": "Windows",
            "deviceName": "Chrome",
            "headerUserAgent": HEADER_USER_AGENT,
            "appVersion": "25.1.7",
            "screen": "1920x1080 1.0x",
            "timezone": "Europe/Moscow",
        },
        "deviceId": device_id,
    }


def build_login_payload(token: str) -> dict[str, Any]:
    return {
        "interactive": True,
        "token": token,
        "chatsSync": 0,
        "contactsSync": 0,
        "presenceSync": 0,
        "draftsSync": 0,
        "chatsCount": 40,
    }


def build_opcode_41_payload(phone: str) -> dict[str, Any]:
    return {"phone": phone.lstrip("+")}


def _parse_single_contact(phone: str, payload: dict[str, Any]) -> ContactResult:
    contact = payload.get("contact") or payload
    if not isinstance(contact, dict):
        return ContactResult(phone=phone, found=False, raw=payload if MAX_WS_DEBUG else None)

    user_id = _pick(contact, "id", "userId", "user_id")
    names = contact.get("names")
    first_name: str | None = None
    last_name: str | None = None
    display: str | None = None
    if isinstance(names, list) and names:
        preferred = next(
            (n for n in names if isinstance(n, dict) and n.get("type") == "ONEME"),
            names[0] if isinstance(names[0], dict) else None,
        )
        if isinstance(preferred, dict):
            first_name = _pick(preferred, "firstName", "first_name")
            last_name  = _pick(preferred, "lastName", "last_name", "surname")
            display    = _pick(preferred, "name", "displayName", "display_name")
    if first_name is None:
        first_name = _pick(contact, "firstName", "first_name")
    if last_name is None:
        last_name = _pick(contact, "lastName", "last_name", "surname")
    if display is None:
        display = _pick(contact, "displayName", "display_name", "fullName", "full_name", "name")

    name = _build_name(
        first_name if isinstance(first_name, str) else None,
        last_name  if isinstance(last_name, str) else None,
        display    if isinstance(display, str) else None,
    )
    username = _pick(contact, "link", "username", "userName", "nick", "nickname")
    about    = _pick(contact, "description", "about", "bio", "status", "statusText")

    base_raw = _pick(contact, "baseRawUrl")
    base_url = _pick(contact, "baseUrl")
    photo_id = _pick(contact, "photoId", "photo_id")
    photo_url: str | None = None
    if isinstance(base_raw, str) and base_raw:
        photo_url = base_raw
    elif isinstance(base_url, str) and base_url and photo_id:
        photo_url = f"{base_url.rstrip('/')}/{photo_id}"
    elif isinstance(base_url, str) and base_url:
        photo_url = base_url
    elif (nested := _pick_photo(contact)):
        photo_url = nested

    last_seen = _pick(contact, "lastSeen", "last_seen", "lastOnline", "last_online")
    return ContactResult(
        phone=phone,
        found=bool(user_id),
        user_id=int(user_id) if isinstance(user_id, (int, str)) and str(user_id).isdigit() else None,
        name=name,
        first_name=first_name if isinstance(first_name, str) else None,
        last_name=last_name  if isinstance(last_name, str) else None,
        username=username    if isinstance(username, str) else None,
        about=about          if isinstance(about, str) else None,
        photo_url=photo_url,
        last_seen=int(last_seen) if isinstance(last_seen, (int, str)) and str(last_seen).isdigit() else None,
        raw=contact if MAX_WS_DEBUG else None,
    )


def _ws_headers() -> dict[str, str]:
    return {
        "User-Agent": HEADER_USER_AGENT,
        "Origin": "https://web.max.ru",
    }


def _proxy_to_socks_url(proxy_str: str) -> str:
    """Конвертирует ip:port:login:password → socks5://login:password@ip:port"""
    parts = proxy_str.strip().split(":")
    if len(parts) == 4:
        ip, port, login, password = parts
        return f"socks5://{login}:{password}@{ip}:{port}"
    elif len(parts) == 2:
        ip, port = parts
        return f"socks5://{ip}:{port}"
    return proxy_str  # уже в готовом формате


async def _open_ws(url: str, proxy: str | None) -> WebSocketClientProtocol:
    if proxy:
        return await _open_ws_via_proxy(url, _proxy_to_socks_url(proxy))
    import websockets
    try:
        # websockets >= 14
        from websockets.asyncio.client import connect
        return await asyncio.wait_for(
            connect(
                url,
                additional_headers=_ws_headers(),
                max_size=8 * 1024 * 1024,
            ),
            timeout=WS_CONNECT_TIMEOUT,
        )
    except ImportError:
        # websockets < 14
        return await asyncio.wait_for(
            websockets.connect(
                url,
                extra_headers=_ws_headers(),
                max_size=8 * 1024 * 1024,
                ping_interval=20,
                ping_timeout=20,
            ),
            timeout=WS_CONNECT_TIMEOUT,
        )


async def _open_ws_via_proxy(url: str, proxy_url: str) -> WebSocketClientProtocol:
    import ssl as ssl_module
    from python_socks.async_.asyncio import Proxy as SocksProxy

    parsed = urlparse(url)
    host = parsed.hostname
    port = parsed.port or (443 if parsed.scheme == "wss" else 80)
    if not host:
        raise ProtocolError(f"bad ws url: {url}")

    try:
        proxy = SocksProxy.from_url(proxy_url)
        sock = await asyncio.wait_for(
            proxy.connect(dest_host=host, dest_port=port),
            timeout=WS_CONNECT_TIMEOUT,
        )
    except Exception as e:
        raise ProxyError(f"proxy connect failed: {e}") from e

    ssl_ctx = ssl_module.create_default_context() if parsed.scheme == "wss" else None

    try:
        return await asyncio.wait_for(
            websockets.connect(
                url,
                sock=sock,
                ssl=ssl_ctx,
                server_hostname=host if ssl_ctx else None,
                extra_headers=_ws_headers(),
                max_size=8 * 1024 * 1024,
                ping_interval=20,
                ping_timeout=20,
            ),
            timeout=WS_CONNECT_TIMEOUT,
        )
    except Exception as e:
        try:
            sock.close()
        except Exception:
            pass
        raise ProxyError(f"ws handshake via proxy failed: {e}") from e


class MaxClient:
    def __init__(self, ws_url: str, token: str, device_id: str, proxy: str | None = None) -> None:
        self.ws_url    = ws_url
        self.token     = token
        self.device_id = device_id
        self.proxy     = proxy
        self._ws: WebSocketClientProtocol | None = None
        self._seq = 0

    async def __aenter__(self) -> "MaxClient":
        self._ws = await _open_ws(self.ws_url, self.proxy)
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.close()

    async def close(self) -> None:
        if self._ws is not None:
            try:
                await self._ws.close()
            except Exception:
                pass
            self._ws = None

    def _next_seq(self) -> int:
        self._seq += 1
        return self._seq

    async def _send(self, opcode: int, payload: dict[str, Any]) -> int:
        assert self._ws is not None
        seq   = self._next_seq()
        frame = {"ver": 11, "cmd": 0, "seq": seq, "opcode": opcode, "payload": payload}
        await _debug_log("> ", frame)
        await self._ws.send(json.dumps(frame, ensure_ascii=False, separators=(",", ":")))
        return seq

    async def _recv_for(self, seq: int) -> dict[str, Any]:
        assert self._ws is not None
        deadline = time.monotonic() + WS_RECV_TIMEOUT
        while time.monotonic() < deadline:
            remaining = deadline - time.monotonic()
            raw = await asyncio.wait_for(self._ws.recv(), timeout=remaining)
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                continue
            await _debug_log("< ", msg)
            if isinstance(msg, dict) and msg.get("seq") == seq:
                return msg
        raise ProtocolError(f"no response for seq={seq} within {WS_RECV_TIMEOUT}s")

    async def handshake(self) -> dict[str, Any]:
        seq  = await self._send(OPCODE_HANDSHAKE, build_handshake_payload(self.device_id))
        resp = await self._recv_for(seq)
        payload = resp.get("payload") or {}
        err = payload.get("error") or resp.get("error")
        if err:
            code = str(err).lower()
            if "auth" in code or "token" in code or "401" in code:
                raise TokenInvalid(f"handshake rejected: {err}")
            if "rate" in code or "429" in code or "flood" in code:
                raise RateLimited(f"handshake rate-limited: {err}")
            raise ProtocolError(f"handshake error: {err}")
        return payload

    async def login(self) -> dict[str, Any]:
        seq  = await self._send(OPCODE_LOGIN, build_login_payload(self.token))
        resp = await self._recv_for(seq)
        payload = resp.get("payload") or {}
        err = payload.get("error") or resp.get("error")
        if err:
            code = str(err).lower()
            if "auth" in code or "token" in code or "401" in code or "unauth" in code:
                raise TokenInvalid(f"login rejected: {err}")
            if "rate" in code or "429" in code or "flood" in code:
                raise RateLimited(f"login rate-limited: {err}")
            raise ProtocolError(f"login error: {err}")
        return payload

    async def check_contacts(self, phones: list[str]) -> list[ContactResult]:
        results: list[ContactResult] = []
        for phone in phones:
            results.append(await self._check_one(phone))
        return results

    async def _check_one(self, phone: str) -> ContactResult:
        seq  = await self._send(OPCODE_CONTACT_LOOKUP, build_opcode_41_payload(phone))
        resp = await self._recv_for(seq)
        payload = resp.get("payload") or {}
        err = payload.get("error") or resp.get("error")
        if err:
            code = str(err).lower()
            if "not.found" in code or "not_found" in code or "notfound" in code:
                return ContactResult(phone=phone, found=False, raw=payload if MAX_WS_DEBUG else None)
            if "invalid-phone" in code or "invalid_phone" in code:
                return ContactResult(phone=phone, found=False)
            if "auth" in code or "token" in code or "unauth" in code or "401" in code:
                raise TokenInvalid(f"opcode41 rejected: {err}")
            if "rate" in code or "429" in code or "flood" in code:
                raise RateLimited(f"opcode41 rate-limited: {err}")
            raise ProtocolError(f"opcode41 error: {err}")
        return _parse_single_contact(phone, payload)
