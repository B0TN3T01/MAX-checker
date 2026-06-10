from __future__ import annotations

import asyncio
from dataclasses import dataclass, field

from config import WS_URL, PROXY_FILE
from account_pool import AccountPool, MaxAccount
from fio_match import check_fio_match
from max_client import MaxClient, ContactResult, TokenInvalid, RateLimited, ProxyError, ProtocolError
from parser import Contact, PhoneEntry

WORKERS = 5


@dataclass
class MaxPhone:
    phone: str
    max_name: str | None
    fio_match: bool
    user_id: int | None = None
    username: str | None = None


@dataclass
class CheckedContact:
    contact: Contact
    max_phones: list[MaxPhone] = field(default_factory=list)


async def _check_one(phone: str, account: MaxAccount, retries: int = 3) -> ContactResult:
    last_err = None
    for attempt in range(retries):
        try:
            async with MaxClient(WS_URL, account.token, account.device_id, proxy=account.proxy) as client:
                await client.handshake()
                await client.login()
                return await client._check_one(phone)
        except TokenInvalid:
            raise
        except RateLimited:
            await asyncio.sleep(10 * (attempt + 1))
            last_err = "rate_limited"
        except Exception as e:
            last_err = str(e)
            if attempt < retries - 1:
                await asyncio.sleep(2)
    raise Exception(last_err or "connection failed")


async def _worker(
    worker_id: int,
    queue: asyncio.Queue,
    results: dict,
    account_pool: AccountPool,
    on_progress,
    stop_event: asyncio.Event,
    total: int,
    done_counter: list,
):
    while not stop_event.is_set():
        try:
            contact, phone_entry = queue.get_nowait()
        except asyncio.QueueEmpty:
            break

        try:
            account = await account_pool.acquire(timeout=60.0)
        except RuntimeError as e:
            if on_progress:
                on_progress(-1, total, str(e), phone_entry.num, False)
            stop_event.set()
            queue.task_done()
            break

        result = None
        success = True
        try:
            result = await _check_one(phone_entry.num, account)
        except TokenInvalid:
            account_pool.mark_dead(account)
            success = False
            if on_progress:
                on_progress(-1, total, f"Токен протух: {account.short_id}", phone_entry.num, False)
            if account_pool.alive_count > 0:
                await queue.put((contact, phone_entry))
                queue.task_done()
                continue
            else:
                stop_event.set()
                queue.task_done()
                break
        except Exception as e:
            success = False
            if on_progress:
                on_progress(-1, total, str(e), phone_entry.num, False)
            result = ContactResult(phone=phone_entry.num, found=False)
        finally:
            account_pool.release(account, success=success)

        if result is None:
            result = ContactResult(phone=phone_entry.num, found=False)

        key = contact.name
        if key not in results:
            results[key] = (contact, [])
        if result.found:
            fio_match = check_fio_match(contact.name, result.name or "")
            results[key][1].append(MaxPhone(
                phone=phone_entry.num,
                max_name=result.name,
                fio_match=fio_match,
                user_id=result.user_id,
                username=result.username,
            ))

        done_counter[0] += 1
        if on_progress:
            on_progress(done_counter[0], total, contact.name, phone_entry.num, result.found)

        queue.task_done()


async def _check_all(
    contacts: list[Contact],
    account_pool: AccountPool,
    on_progress=None,
) -> list[CheckedContact]:
    queue: asyncio.Queue = asyncio.Queue()
    for contact in contacts:
        for phone_entry in contact.phones:
            await queue.put((contact, phone_entry))

    total = queue.qsize()
    results: dict = {}
    done_counter = [0]
    stop_event = asyncio.Event()

    workers = [
        asyncio.create_task(_worker(
            i, queue, results, account_pool,
            on_progress, stop_event, total, done_counter
        ))
        for i in range(WORKERS)
    ]

    await asyncio.gather(*workers, return_exceptions=True)

    checked = []
    no_max = []
    for contact in contacts:
        key = contact.name
        if key in results and results[key][1]:
            checked.append(CheckedContact(contact=results[key][0], max_phones=results[key][1]))
        else:
            # Контакт без MAX — создаём с пустым списком номеров
            no_max.append(CheckedContact(contact=contact, max_phones=[]))

    return checked, no_max


def run_check(
    contacts: list[Contact],
    account_lines: list[str],
    use_proxy: bool = True,
    on_progress=None,
) -> tuple[list[CheckedContact], list[CheckedContact]]:
    # Читаем прокси если нужно
    proxy_lines: list[str] = []
    if use_proxy and PROXY_FILE:
        try:
            from pathlib import Path
            proxy_lines = Path(PROXY_FILE).read_text(encoding='utf-8').splitlines()
        except Exception as e:
            print(f"[!] Прокси не загружены: {e}")

    account_pool = AccountPool(account_lines, proxy_lines=proxy_lines if use_proxy else None)
    return asyncio.run(_check_all(contacts, account_pool, on_progress))
