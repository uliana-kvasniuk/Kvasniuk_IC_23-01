"""Спільні допоміжні засоби для тестів.

Кожен тест починає з порожнього сховища (fresh_services), тому тести не залежать
один від одного й не змінюють основні дані програми: усе працює лише в пам'яті
процесу тестів, файли не створюються й не змінюються.
"""

import contextlib
import importlib
import io
import os
import sys
from unittest.mock import patch

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import services  # noqa: E402


def fresh_services():
    """Повертає модуль services з порожнім сховищем, журналом і лічильниками ID."""
    return importlib.reload(services)


def run_with_input(function, *answers):
    """Викликає функцію діалогу з підставленим введенням; повертає виведений текст.

    Якщо функція запитала більше значень, ніж передано, тест падає (StopIteration),
    якщо менше, виклик перевіряється на зайві невикористані відповіді.
    """
    buffer = io.StringIO()
    with patch("builtins.input", side_effect=list(answers)) as fake_input:
        with contextlib.redirect_stdout(buffer):
            function()
    if fake_input.call_count != len(answers):
        raise AssertionError(f"Функція використала {fake_input.call_count} відповідей "
                             f"із {len(answers)}")
    return buffer.getvalue()


def capture_output(function, *args):
    """Виконує функцію без введення й повертає все, що вона вивела."""
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        function(*args)
    return buffer.getvalue()


def snapshot(module):
    """Знімок усіх даних системи для порівняння стану до й після операції."""
    return {
        "visitors": {k: (v.name, v.purpose) for k, v in module.visitors.items()},
        "tickets": {k: (t.visitor_id, t.operator_id, t.status, t.called_at, t.finished_at)
                    for k, t in module.tickets.items()},
        "operators": {k: (o.name, o.window_number, o.current_ticket_id)
                      for k, o in module.operators.items()},
        "queue": list(module.queue),
    }
