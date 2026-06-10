from __future__ import annotations
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from checker import CheckedContact


def _format_contact_max(c, match_only: bool = False) -> str:
    """Форматирует контакт с MAX номерами."""
    phones = [p for p in c.max_phones if not match_only or p.fio_match]
    if not phones:
        return ""
    lines = []
    lines.append(f"{c.contact.name} {c.contact.dob}")
    if c.contact.inn_list:
        lines.append(f"ИНН ЮЛ: {c.contact.inn_list}")
    lines.append("Телефоны с MAX:")
    for p in phones:
        name_tag = f" {p.max_name}" if p.max_name else ""
        match_tag = " +++++" if p.fio_match else ""
        lines.append(f"  +{p.phone}{name_tag}{match_tag}")
    if c.contact.url:
        lines.append("")
        lines.append(f"URL: {c.contact.url}")
    return "\n".join(lines)


def _format_contact_nomax(c) -> str:
    """Форматирует контакт у которого нет MAX номеров."""
    lines = []
    lines.append(f"{c.contact.name} {c.contact.dob}")
    lines.append("ИНН ЮЛ: отсутствует")
    lines.append("Телефоны:")
    for p in c.contact.phones:
        lines.append(f"  +{p.num}")
    if c.contact.url:
        lines.append("")
        lines.append(f"URL: {c.contact.url}")
    return "\n".join(lines)


def export_txt(
    contacts: list["CheckedContact"],
    path: str,
    match_only: bool = False,
    no_max: bool = False,
) -> None:
    blocks = []
    if no_max:
        # Контакты у которых НЕТ ни одного MAX номера
        for c in contacts:
            phones = [p for p in c.max_phones if not match_only or p.fio_match]
            if not phones:
                block = _format_contact_nomax(c)
                if block:
                    blocks.append(block)
    else:
        # Контакты у которых ЕСТЬ MAX номера
        for c in contacts:
            block = _format_contact_max(c, match_only)
            if block:
                blocks.append(block)

    Path(path).write_text("\n\n\n".join(blocks), encoding="utf-8")
    print(f"[Export] TXT {'No INN' if no_max else 'MAX'}: {path} ({len(blocks)} контактов)")


def export_xlsx(
    contacts: list["CheckedContact"],
    path: str,
    match_only: bool = False,
    no_max: bool = False,
) -> None:
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError:
        import subprocess, sys
        subprocess.check_call([sys.executable, "-m", "pip", "install", "openpyxl", "-q"])
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "No INN контакты" if no_max else "MAX контакты"

    title = "Контакты без ИНН" if no_max else "Контакты с MAX"
    header_cell = ws.cell(row=1, column=1, value=title)
    header_cell.font = Font(color="FFFFFF", bold=True, name="Arial", size=11)
    header_cell.fill = PatternFill("solid", fgColor="1F4E79" if not no_max else "4E1F1F")
    header_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.column_dimensions["A"].width = 80

    row = 2
    green_fill  = PatternFill("solid", fgColor="E2EFDA")
    normal_fill = PatternFill("solid", fgColor="1A1A2E")
    base_font   = Font(name="Consolas", size=10)

    if no_max:
        for c in contacts:
            phones = [p for p in c.max_phones if not match_only or p.fio_match]
            if phones:
                continue  # пропускаем те у кого есть MAX
            block = _format_contact_nomax(c)
            if not block:
                continue
            cell = ws.cell(row=row, column=1, value=block)
            cell.font = base_font
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            ws.row_dimensions[row].height = max(15 * (block.count("\n") + 1), 30)
            row += 1
    else:
        for c in contacts:
            block = _format_contact_max(c, match_only)
            if not block:
                continue
            has_match = any(p.fio_match for p in c.max_phones if not match_only or p.fio_match)
            cell = ws.cell(row=row, column=1, value=block)
            cell.font = base_font
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if has_match:
                cell.fill = green_fill
            ws.row_dimensions[row].height = max(15 * (block.count("\n") + 1), 30)
            row += 1

    wb.save(path)
    print(f"[Export] Excel {'No INN' if no_max else 'MAX'}: {path} ({row - 2} контактов)")
