from __future__ import annotations
import re
from dataclasses import dataclass, field


@dataclass
class PhoneEntry:
    num: str          # номер без + (79037908100)
    cnt: int = 0      # цифра в скобках (53)


@dataclass
class Contact:
    name: str
    dob: str
    inn_list: str
    phones: list[PhoneEntry]
    url: str
    _skip: bool = False


def parse_contacts(text: str) -> tuple[list[Contact], list[Contact]]:
    """Возвращает (contacts, no_inn) — контакты с ИНН и без ИНН."""
    contacts: list[Contact] = []
    no_inn: list[Contact] = []
    lines = text.splitlines()
    cur: Contact | None = None
    in_phones = False

    for raw in lines:
        line = raw.strip()

        # Новый контакт — строка вида "Иванов Иван Иванович 04.08.1964,"
        name_m = re.match(
            r'^([А-ЯЁ][а-яёА-ЯЁ\-]+(?:\s+[А-ЯЁ][а-яёА-ЯЁ\-]+){1,3})\s+(\d{2}\.\d{2}\.\d{4})',
            line
        )
        if name_m:
            if cur and cur.phones:
                if getattr(cur, "_skip", False):
                    no_inn.append(cur)
                else:
                    contacts.append(cur)
            cur = Contact(
                name=name_m.group(1),
                dob=name_m.group(2),
                inn_list='',
                phones=[],
                url=''
            )
            in_phones = False
            continue

        if cur is None:
            continue

        # ИНН
        if re.match(r'^ИНН\s*(ЮЛ|ФЛ)?:', line, re.IGNORECASE):
            inn_val = re.sub(r'^ИНН\s*(ЮЛ|ФЛ)?:\s*', '', line, flags=re.IGNORECASE).strip()
            if re.match(r'^отсутствует', inn_val, re.IGNORECASE):
                # Помечаем как пропускаемый
                cur._skip = True
            else:
                cur.inn_list = inn_val
            continue

        # Начало блока телефонов
        if re.match(r'^Телефоны', line, re.IGNORECASE):
            in_phones = True
            continue

        # URL
        if re.match(r'^URL:', line, re.IGNORECASE):
            cur.url = re.sub(r'^URL:\s*', '', line, flags=re.IGNORECASE).strip()
            in_phones = False
            continue

        # Номер телефона
        if in_phones and re.search(r'\+7\d{10}', line):
            m = re.search(r'\+7(\d{10})', line)
            cnt_m = re.search(r'\((\d+)\)', line)
            if m:
                cur.phones.append(PhoneEntry(
                    num='7' + m.group(1),
                    cnt=int(cnt_m.group(1)) if cnt_m else 0
                ))
            continue

        # Конец блока телефонов (непустая строка без номера)
        if in_phones and line and not re.search(r'\+', line):
            in_phones = False

    if cur and cur.phones:
        if getattr(cur, "_skip", False):
            no_inn.append(cur)
        else:
            contacts.append(cur)

    return contacts, no_inn
