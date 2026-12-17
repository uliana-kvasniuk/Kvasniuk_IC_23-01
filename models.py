"""Моделі предметної області: відвідувач, талон, оператор.

Класи відповідають docs/class-diagram.png та docs/data-model.md.
Зв'язки між об'єктами реалізовано через ідентифікатори:
    Ticket.visitor_id          -> Visitor.id
    Ticket.operator_id         -> Operator.id
    Operator.current_ticket_id -> Ticket.id
"""

from datetime import datetime

# Статуси талона (життєвий цикл: очікує -> обслуговується -> завершено)
STATUS_WAITING = "очікує"
STATUS_SERVING = "обслуговується"
STATUS_DONE = "завершено"

# Допустимі переходи між статусами талона (діаграма станів docs/state-diagram.png).
# Усе, чого немає в таблиці, заборонено. «завершено» — кінцевий стан.
ALLOWED_TRANSITIONS = {
    STATUS_WAITING: (STATUS_SERVING,),
    STATUS_SERVING: (STATUS_DONE,),
    STATUS_DONE: (),
}


def can_transition(old_status, new_status):
    """True, якщо перехід зі статусу old_status у new_status дозволений."""
    return new_status in ALLOWED_TRANSITIONS.get(old_status, ())


# Допустимі значення полів (docs/validation.md)
MAX_NAME_LENGTH = 50
MAX_PURPOSE_LENGTH = 100
MIN_WINDOW_NUMBER = 1
MAX_WINDOW_NUMBER = 99
NAME_EXTRA_CHARS = " -'’."          # крім літер у імені дозволені пробіл, дефіс, апостроф, крапка


def _clean_text(value, empty_message, too_long_message, max_length):
    """Прибирає зайві пробіли; перевіряє тип, порожність, довжину й керівні символи."""
    if not isinstance(value, str):
        raise ValueError(empty_message)
    value = " ".join(value.split())             # «Іван    Петренко » -> «Іван Петренко»
    if not value:
        raise ValueError(empty_message)
    if len(value) > max_length:
        raise ValueError(too_long_message.format(max=max_length))
    if not value.isprintable():
        raise ValueError("Текст містить недопустимі (керівні) символи.")
    return value


def clean_person_name(value, empty_message="Ім'я не може бути порожнім"):
    """Перевіряє ім'я (відвідувача чи оператора) і повертає очищене значення."""
    value = _clean_text(value, empty_message,
                        "Ім'я занадто довге: максимум {max} символів.", MAX_NAME_LENGTH)
    if not any(ch.isalpha() for ch in value):
        raise ValueError("Ім'я має містити хоча б одну літеру.")
    if any(not (ch.isalpha() or ch in NAME_EXTRA_CHARS) for ch in value):
        raise ValueError("Ім'я може містити лише літери, пробіли, дефіс, апостроф і крапку.")
    return value


def clean_purpose(value):
    """Перевіряє мету візиту й повертає очищене значення."""
    return _clean_text(value, "Вкажіть мету візиту",
                       "Мета візиту занадто довга: максимум {max} символів.", MAX_PURPOSE_LENGTH)


def check_window_number(value):
    """Номер вікна: ціле число (не bool) від MIN_WINDOW_NUMBER до MAX_WINDOW_NUMBER."""
    if (isinstance(value, bool) or not isinstance(value, int)
            or not MIN_WINDOW_NUMBER <= value <= MAX_WINDOW_NUMBER):
        raise ValueError(f"Номер вікна має бути цілим числом від "
                         f"{MIN_WINDOW_NUMBER} до {MAX_WINDOW_NUMBER}.")
    return value


TIME_FORMAT = "%d.%m.%Y %H:%M:%S"


def _format_time(value):
    """Повертає час у вигляді рядка або «—», якщо подія ще не відбулася."""
    return value.strftime(TIME_FORMAT) if value else "—"


class Visitor:
    """Відвідувач, який зареєструвався в системі."""

    def __init__(self, id, name, purpose):
        name = clean_person_name(name)          # BR-2
        purpose = clean_purpose(purpose)        # BR-2

        self.id = id
        self.name = name
        self.purpose = purpose
        self.registered_at = datetime.now()

    def get_info(self):
        """Ім'я та мета візиту для показу в черзі."""
        return f"{self.name} (мета візиту: {self.purpose})"

    def __str__(self):
        return f"Відвідувач #{self.id}: {self.get_info()}"


class Ticket:
    """Талон: місце відвідувача в черзі."""

    def __init__(self, id, visitor_id):
        self.id = id
        self.visitor_id = visitor_id
        self.operator_id = None
        self._status = STATUS_WAITING       # початковий стан після видачі талона
        self.created_at = datetime.now()
        self.called_at = None
        self.finished_at = None

    @property
    def status(self):
        """Поточний статус талона."""
        return self._status

    @status.setter
    def status(self, new_status):
        """Єдина точка зміни статусу: недозволені переходи відхиляються."""
        if new_status not in ALLOWED_TRANSITIONS:
            raise ValueError(f"Невідомий статус талона: «{new_status}»")
        if not can_transition(self._status, new_status):
            raise ValueError(
                f"Недопустимий перехід статусу талона №{self.id}: "
                f"«{self._status}» → «{new_status}»"
            )
        self._status = new_status

    def is_active(self):
        """Активний талон: відвідувач очікує або його обслуговують (BR-4)."""
        return self.status in (STATUS_WAITING, STATUS_SERVING)

    def start_service(self, operator_id):
        """Початок обслуговування: очікує -> обслуговується."""
        self.status = STATUS_SERVING        # перевірка переходу; при помилці нічого не змінюється
        self.operator_id = operator_id
        self.called_at = datetime.now()

    def finish(self):
        """Завершення: обслуговується -> завершено (повторно заборонено, BR-4)."""
        if self.status == STATUS_DONE:
            raise ValueError(f"Обслуговування талона №{self.id} уже завершено")
        self.status = STATUS_DONE           # перевірка переходу
        self.finished_at = datetime.now()

    def __str__(self):
        return (
            f"Талон №{self.id} [{self.status}] "
            f"(відвідувач #{self.visitor_id}, "
            f"створено: {_format_time(self.created_at)})"
        )


class Operator:
    """Оператор, який обслуговує відвідувачів за своїм вікном."""

    def __init__(self, id, name, window_number):
        name = clean_person_name(name, "Ім'я оператора не може бути порожнім")
        window_number = check_window_number(window_number)

        self.id = id
        self.name = name
        self.window_number = window_number
        self.current_ticket_id = None

    def is_free(self):
        """Оператор вільний, якщо не обслуговує жодного талона."""
        return self.current_ticket_id is None

    def take(self, ticket_id):
        """Закріплює талон за оператором (лише якщо він вільний, BR-3)."""
        if not self.is_free():
            raise ValueError(
                f"Оператор {self.name} зайнятий: обслуговує талон №{self.current_ticket_id}"
            )
        self.current_ticket_id = ticket_id

    def release(self):
        """Звільняє оператора після завершення обслуговування."""
        if self.is_free():
            raise ValueError(f"Оператор {self.name} не обслуговує жодного талона")
        self.current_ticket_id = None

    def __str__(self):
        return (f"Оператор #{self.id}: {self.name}, вікно №{self.window_number} "
                f"({describe_operator_state(self)})")


def describe_operator_state(operator):
    """Текст стану оператора: «вільний» або «обслуговує талон №N»."""
    if operator.is_free():
        return "вільний"
    return f"обслуговує талон №{operator.current_ticket_id}"
