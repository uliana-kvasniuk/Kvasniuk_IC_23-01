"""Універсальне введення з консолі: розбір чисел і повторний запит до коректного значення.

Модуль нічого не знає про відвідувачів, талони чи операторів: правила конкретних
полів передаються сюди як функції-валідатори, які кидають ValueError з поясненням.
"""

import re

MAX_ID = 999_999            # верхня межа ID, яку приймає введення

YES_ANSWERS = ("т", "так", "y", "yes")
NO_ANSWERS = ("н", "ні", "n", "no")


def parse_int(raw, minimum, maximum, what):
    """Перетворює рядок на ціле число з перевіркою типу й діапазону.

    Кидає ValueError з поясненням: порожнє значення, не число, поза діапазоном.
    Приймає лише ASCII-цифри з необов'язковим мінусом.
    """
    raw = raw.strip()
    if not raw:
        raise ValueError(f"{what}: значення не може бути порожнім.")
    if not re.fullmatch(r"-?[0-9]+", raw):
        raise ValueError(f"{what}: введіть ціле число цифрами, а не текст.")
    if len(raw) > 12:                                   # захист від надвеликих чисел
        raise ValueError(f"{what}: число занадто велике (допустимо від {minimum} до {maximum}).")
    number = int(raw)
    if not minimum <= number <= maximum:
        raise ValueError(f"{what}: допустимі значення від {minimum} до {maximum}.")
    return number


def ask_valid(prompt, validator):
    """Запитує значення, доки validator (кидає ValueError) його не прийме."""
    while True:
        try:
            return validator(input(prompt))
        except ValueError as error:
            print(error)


def ask_id(prompt):
    """Запитує ID (ціле число від 1 до MAX_ID)."""
    return ask_valid(prompt, lambda raw: parse_int(raw, 1, MAX_ID, "ID"))


def ask_optional(prompt, validator):
    """Як ask_valid, але порожній ввід означає «не змінювати» (повертає None)."""
    while True:
        raw = input(prompt)
        if not raw.strip():
            return None
        try:
            return validator(raw)
        except ValueError as error:
            print(error)


def ask_menu_choice(prompt, options, default):
    """Запитує один із варіантів (ключі словника options); Enter — значення за замовчуванням."""
    def validate(raw):
        raw = raw.strip()
        if not raw:
            return default
        if raw not in options:
            raise ValueError("Невірний вибір. Введіть одне з чисел: " + ", ".join(options) + ".")
        return raw
    return ask_valid(prompt, validate)


def validate_yes_no(raw):
    """Відповідь на запит підтвердження: «yes» або «no»; інше відхиляється."""
    answer = raw.strip().lower()
    if answer in YES_ANSWERS:
        return "yes"
    if answer in NO_ANSWERS:
        return "no"
    raise ValueError("Невідома відповідь. Введіть «т» (так) або «н» (ні).")
