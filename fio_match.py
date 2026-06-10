from __future__ import annotations
import re

_T1 = {
    'а':'a','б':'b','в':'v','г':'g','д':'d','е':'e','ё':'yo','ж':'zh','з':'z',
    'и':'i','й':'j','к':'k','л':'l','м':'m','н':'n','о':'o','п':'p','р':'r',
    'с':'s','т':'t','у':'u','ф':'f','х':'h','ц':'ts','ч':'ch','ш':'sh','щ':'sch',
    'ъ':'','ы':'y','ь':'','э':'e','ю':'yu','я':'ya'
}
_T2 = {
    'а':'a','б':'b','в':'w','г':'g','д':'d','е':'e','ж':'j','з':'z',
    'и':'i','й':'y','к':'k','л':'l','м':'m','н':'n','о':'o','п':'p','р':'r',
    'с':'c','т':'t','у':'u','ф':'f','х':'x','ц':'c','ч':'ch','ш':'sh','щ':'shch',
    'э':'e','ю':'iu','я':'ia'
}


def _translit(s: str, table: dict) -> str:
    return ''.join(table.get(c, c) for c in s.lower())


def _variants(word: str) -> set:
    w = word.lower().strip()
    if len(w) < 3:
        return set()
    return {v for v in [w, _translit(w, _T1), _translit(w, _T2)] if v}


def check_fio_match(fio: str, max_name: str) -> bool:
    """
    Точное совпадение слова из ФИО со словом из имени МАКСа.
    Без обрезания окончаний — Матвеева != Матвеев.
    """
    if not max_name or not max_name.strip():
        return False

    fio_words  = [w for w in re.split(r'[\s.\-_]+', fio)      if len(w) >= 3]
    max_words  = [w for w in re.split(r'[\s.\-_]+', max_name) if len(w) >= 3]

    if not fio_words or not max_words:
        return False

    max_set: set = set()
    for mw in max_words:
        max_set.update(_variants(mw))

    for fw in fio_words:
        if _variants(fw) & max_set:
            return True

    return False
