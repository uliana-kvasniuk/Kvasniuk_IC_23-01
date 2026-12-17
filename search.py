"""Пошук, фільтрація та сортування відвідувачів.

Логіка (search_visitors) відокремлена від діалогу (search_menu); дані беруться зі
сховища в services. Пошук нічого не змінює.
"""

import services
from inputs import ask_valid, ask_menu_choice
from models import STATUS_WAITING, STATUS_SERVING, STATUS_DONE

# ---------- Пошук, фільтрація та сортування відвідувачів ----------

STATUS_NONE = "без талона"      # відвідувач зареєстрований, але талона ще не мав
MAX_QUERY_LENGTH = 100

SEARCH_FIELDS = ("all", "name", "purpose")
SORT_FIELDS = ("id", "name", "purpose", "registered_at")
STATUS_FILTERS = (STATUS_WAITING, STATUS_SERVING, STATUS_DONE, STATUS_NONE)

# Український алфавіт: стандартне сортування за кодами символів ставить є, і, ї, ґ в кінець.
UA_ALPHABET = "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя"
_UA_ORDER = {letter: index for index, letter in enumerate(UA_ALPHABET)}


def text_sort_key(text):
    """Ключ сортування тексту з урахуванням українського алфавіту (без урахування регістру).

    Порядок: пробіли, цифри й розділові знаки → українські літери (за алфавітом) → інші літери.
    """
    key = []
    for ch in text.casefold():
        if ch in _UA_ORDER:
            key.append((1, _UA_ORDER[ch]))
        elif ch.isalpha():
            key.append((2, ord(ch)))
        else:
            key.append((0, ord(ch)))
    return key


def parse_search_query(raw):
    """Перевіряє пошуковий запит: прибирає зайві пробіли, обмежує довжину. Порожній запит дозволений."""
    query = " ".join(raw.split())
    if len(query) > MAX_QUERY_LENGTH:
        raise ValueError(f"Запит занадто довгий: максимум {MAX_QUERY_LENGTH} символів.")
    if not query.isprintable():
        raise ValueError("Запит містить недопустимі (керівні) символи.")
    return query


def _status_label(ticket):
    return ticket.status if ticket is not None else STATUS_NONE


def search_visitors(query="", field="all", status=None, sort_by="id", descending=False):
    """Шукає, фільтрує й сортує відвідувачів. Повертає список пар (відвідувач, талон або None).

    query      — слова через пробіл; регістр не враховується; кожне слово має бути
                 підрядком у вибраному полі (логіка «І»). Порожній запит — усі відвідувачі.
    field      — де шукати: "all" (ім'я або мета), "name", "purpose".
    status     — фільтр за статусом: «очікує», «обслуговується», «завершено», «без талона»
                 або None (будь-який).
    sort_by    — "id", "name", "purpose", "registered_at"; descending — за спаданням.
    Некоректні параметри викликають ValueError.
    """
    if field not in SEARCH_FIELDS:
        raise ValueError(f"Невідоме поле пошуку: «{field}».")
    if status is not None and status not in STATUS_FILTERS:
        raise ValueError(f"Невідомий статус для фільтра: «{status}».")
    if sort_by not in SORT_FIELDS:
        raise ValueError(f"Невідоме поле сортування: «{sort_by}».")

    words = query.casefold().split()
    rows = []
    for visitor in services.visitors.values():
        name, purpose = visitor.name.casefold(), visitor.purpose.casefold()
        if field == "name":
            haystacks = (name,)
        elif field == "purpose":
            haystacks = (purpose,)
        else:
            haystacks = (name, purpose)
        if not all(any(word in text for text in haystacks) for word in words):
            continue

        ticket = services.visitor_status_ticket(visitor.id)
        if status is not None and _status_label(ticket) != status:
            continue
        rows.append((visitor, ticket))

    keys = {
        "id": lambda row: row[0].id,
        "name": lambda row: (text_sort_key(row[0].name), row[0].id),
        "purpose": lambda row: (text_sort_key(row[0].purpose), row[0].id),
        "registered_at": lambda row: (row[0].registered_at, row[0].id),
    }
    rows.sort(key=keys[sort_by], reverse=descending)
    return rows


def format_search_row(visitor, ticket):
    """Рядок таблиці результатів пошуку."""
    status = _status_label(ticket)
    if ticket is not None:
        status += f" (№{ticket.id})"
    return f"{visitor.id:>3} | {visitor.name:<22} | {visitor.purpose:<28} | {status}"


def search_menu():
    """Пошук і фільтрація відвідувачів (діалог з користувачем)."""
    print("--- Пошук і фільтрація відвідувачів ---")
    if not services.visitors:
        print("Список відвідувачів порожній. Зареєструйте відвідувачів "
              "або завантажте демонстраційні дані (пункт 15).")
        return

    query = ask_valid("Текст для пошуку (Enter — без пошуку): ", parse_search_query)
    field = "all"
    if query:
        choice = ask_menu_choice(
            "Де шукати: 1 — ім'я і мета, 2 — лише ім'я, 3 — лише мета [1]: ",
            {"1": "all", "2": "name", "3": "purpose"}, "1")
        field = {"1": "all", "2": "name", "3": "purpose"}[choice]

    statuses = {"0": None, "1": STATUS_WAITING, "2": STATUS_SERVING,
                "3": STATUS_DONE, "4": STATUS_NONE}
    choice = ask_menu_choice(
        "Статус: 0 — будь-який, 1 — очікує, 2 — обслуговується, 3 — завершено, "
        "4 — без талона [0]: ", statuses, "0")
    status = statuses[choice]

    sorts = {"1": "id", "2": "name", "3": "purpose", "4": "registered_at"}
    choice = ask_menu_choice(
        "Сортувати за: 1 — ID, 2 — ім'ям, 3 — метою, 4 — часом реєстрації [1]: ", sorts, "1")
    sort_by = sorts[choice]
    direction = ask_menu_choice("Порядок: 1 — за зростанням, 2 — за спаданням [1]: ",
                                 {"1": False, "2": True}, "1")

    rows = search_visitors(query, field, status, sort_by, descending=(direction == "2"))

    sort_labels = {"id": "ID", "name": "ім'ям", "purpose": "метою", "registered_at": "часом реєстрації"}
    fields_labels = {"all": "ім'я і мета", "name": "лише ім'я", "purpose": "лише мета"}
    print()
    print(f"Запит: «{query or 'без тексту'}»" + (f" ({fields_labels[field]})" if query else "")
          + f", статус: {status or 'будь-який'}, "
          f"сортування за {sort_labels[sort_by]} {'↓' if direction == '2' else '↑'}")
    if not rows:
        print("Збігів не знайдено. Змініть запит або фільтри.")
        return
    print(f"{'ID':>3} | {'Ім' + chr(39) + 'я':<22} | {'Мета візиту':<28} | Статус талона")
    print("-" * 78)
    for visitor, ticket in rows:
        print(format_search_row(visitor, ticket))
    print(f"Знайдено: {len(rows)} з {len(services.visitors)}.")
