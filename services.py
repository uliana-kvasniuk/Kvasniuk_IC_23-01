from collections import deque
from itertools import count

from inputs import ask_valid, ask_id, ask_optional, parse_int, validate_yes_no
from models import (Visitor, Ticket, Operator, STATUS_SERVING, STATUS_DONE,
                    ALLOWED_TRANSITIONS, MIN_WINDOW_NUMBER, MAX_WINDOW_NUMBER, TIME_FORMAT,
                    clean_person_name, clean_purpose, check_window_number,
                    describe_operator_state)
from observers import (EventBus, OperationEvent, HistoryObserver, CallBoardObserver,
                       StatisticsObserver, ACTION_ISSUE, ACTION_CALL, ACTION_FINISH)

# Сховище в оперативній пам'яті (див. docs/data-model.md)
visitors = {}           # dict[int, Visitor]
tickets = {}            # dict[int, Ticket]
operators = {}          # dict[int, Operator]
queue = deque()         # номери талонів зі статусом «очікує» (FIFO)

# Лічильники унікальних ідентифікаторів
visitor_ids = count(1)
ticket_ids = count(1)
operator_ids = count(1)


# ---------- Створення об'єктів (єдине місце видачі ID та запису в сховище) ----------

def create_visitor(name, purpose):
    """Створює відвідувача й зберігає його. Правила полів перевіряє конструктор Visitor.

    ID видається лише після успішної перевірки, тому відмова не лишає пропусків у нумерації.
    Некоректні дані викликають ValueError.
    """
    visitor = Visitor(None, name, purpose)
    visitor.id = next(visitor_ids)
    visitors[visitor.id] = visitor
    return visitor


def create_operator(name, window_number):
    """Створює оператора й зберігає його (див. create_visitor)."""
    operator = Operator(None, name, window_number)
    operator.id = next(operator_ids)
    operators[operator.id] = operator
    return operator


def visitor_display_name(visitor_id):
    """Ім'я відвідувача або «відвідувач #N», якщо його вже видалено."""
    visitor = visitors.get(visitor_id)
    return visitor.name if visitor else f"відвідувач #{visitor_id}"


# ---------- Перевірки введення, що залежать від сховища ----------

def _window_taken_by(window_number, ignore_operator_id=None):
    """Повертає оператора, який уже працює у вікні, або None."""
    for operator in operators.values():
        if operator.window_number == window_number and operator.id != ignore_operator_id:
            return operator
    return None


def _validate_object_kind(raw):
    """Тип об'єкта для перегляду: «1» (відвідувач) або «2» (оператор)."""
    raw = raw.strip()
    if raw not in ("1", "2"):
        raise ValueError("Невірний тип об'єкта. Введіть 1 (відвідувач) або 2 (оператор).")
    return raw


def _validate_free_window(raw):
    """Номер вікна: правильний діапазон і вікно ще не зайняте іншим оператором."""
    number = check_window_number(parse_int(raw, MIN_WINDOW_NUMBER, MAX_WINDOW_NUMBER,
                                           "Номер вікна"))
    holder = _window_taken_by(number)
    if holder is not None:
        raise ValueError(f"Вікно №{number} уже зайняте: там працює оператор {holder.name}.")
    return number


# ---------- Додавання об'єктів ----------

def register_visitor():
    """Реєстрація нового відвідувача (BR-2: ім'я та мета обов'язкові)."""
    print("--- Реєстрація відвідувача ---")
    name = ask_valid("Введіть ім'я: ", clean_person_name)
    purpose = ask_valid("Введіть мету візиту: ", clean_purpose)

    visitor = create_visitor(name, purpose)
    print(f"Відвідувача зареєстровано. Його ID: {visitor.id}.")


def add_operator():
    """Додавання оператора (вікна обслуговування)."""
    print("--- Додавання оператора ---")
    if len(operators) >= MAX_WINDOW_NUMBER:
        print("Додати оператора неможливо: усі вікна зайняті.")
        return
    name = ask_valid("Введіть ім'я оператора: ",
                     lambda raw: clean_person_name(raw, "Ім'я оператора не може бути порожнім"))
    window_number = ask_valid("Введіть номер вікна: ", _validate_free_window)

    operator = create_operator(name, window_number)
    print(f"Оператора додано. Його ID: {operator.id}.")


# ---------- Перегляд об'єктів ----------

def list_visitors():
    """Перегляд списку всіх зареєстрованих відвідувачів."""
    print("--- Список відвідувачів ---")
    if not visitors:
        print("Список відвідувачів порожній.")
        return
    for visitor in visitors.values():
        print(visitor)
    print(f"Усього відвідувачів: {len(visitors)}.")


def list_operators():
    """Перегляд списку всіх операторів."""
    print("--- Список операторів ---")
    if not operators:
        print("Список операторів порожній.")
        return
    for operator in operators.values():
        print(operator)
    print(f"Усього операторів: {len(operators)}.")


def view_by_id():
    """Перегляд конкретного відвідувача або оператора за ID."""
    print("--- Перегляд об'єкта за ID ---")
    print("1. Відвідувач")
    print("2. Оператор")
    kind = ask_valid("Оберіть тип об'єкта (1 або 2): ", _validate_object_kind)

    object_id = ask_id("Введіть ID: ")

    if kind == "1":
        visitor = visitors.get(object_id)
        if visitor is None:
            print(f"Відвідувача з ID {object_id} не знайдено.")
            return
        print(f"ID: {visitor.id}")
        print(f"Ім'я: {visitor.name}")
        print(f"Мета візиту: {visitor.purpose}")
        print(f"Час реєстрації: {visitor.registered_at:{TIME_FORMAT}}")
    else:
        operator = operators.get(object_id)
        if operator is None:
            print(f"Оператора з ID {object_id} не знайдено.")
            return
        print(f"ID: {operator.id}")
        print(f"Ім'я: {operator.name}")
        print(f"Вікно: №{operator.window_number}")
        print(f"Стан: {describe_operator_state(operator)}")


# ---------- Редагування та видалення відвідувача ----------


def find_visitor(visitor_id):
    """Повертає відвідувача за ID або None, якщо такого немає."""
    return visitors.get(visitor_id)


def visitor_tickets(visitor_id):
    """Усі талони відвідувача (активні й завершені)."""
    return [t for t in tickets.values() if t.visitor_id == visitor_id]


def can_delete_visitor(visitor_id):
    """Перевіряє, чи можна видалити відвідувача.

    Повертає (True, "") або (False, причина). Не можна видаляти відвідувача,
    який стоїть у черзі або обслуговується: це порушило б порядок черги (BR-1)
    і розірвало б зв'язок талона з відвідувачем (BR-4).
    """
    active = [t for t in visitor_tickets(visitor_id) if t.is_active()]
    if active:
        ticket = active[0]
        return False, (f"Відвідувач має активний талон №{ticket.id} "
                       f"[{ticket.status}]. Спочатку завершіть обслуговування.")
    return True, ""


def _ask_existing_visitor(action_title):
    """Запитує ID і повертає знайденого відвідувача (або None з повідомленням)."""
    print(f"--- {action_title} ---")
    if not visitors:
        print("Список відвідувачів порожній.")
        return None
    visitor_id = ask_id("Введіть ID відвідувача: ")
    visitor = find_visitor(visitor_id)
    if visitor is None:
        print(f"Відвідувача з ID {visitor_id} не знайдено.")
    return visitor


def edit_visitor():
    """Редагування імені та мети візиту (id і час реєстрації не змінюються)."""
    visitor = _ask_existing_visitor("Редагування відвідувача")
    if visitor is None:
        return

    print(f"Поточні дані: {visitor}")
    print("Залиште поле порожнім, щоб не змінювати його.")
    # Нові значення перевіряються тими самими правилами, що й при реєстрації;
    # дані змінюються лише після того, як обидва значення прийнято.
    new_name = ask_optional(f"Нове ім'я [{visitor.name}]: ", clean_person_name)
    new_purpose = ask_optional(f"Нова мета візиту [{visitor.purpose}]: ", clean_purpose)

    if new_name is None and new_purpose is None:
        print("Нічого не змінено.")
        return
    if new_name is not None:
        visitor.name = new_name
    if new_purpose is not None:
        visitor.purpose = new_purpose
    print(f"Дані оновлено: {visitor}")


def delete_visitor():
    """Видалення відвідувача з підтвердженням і перевіркою бізнес-правил."""
    visitor = _ask_existing_visitor("Видалення відвідувача")
    if visitor is None:
        return

    allowed, reason = can_delete_visitor(visitor.id)
    if not allowed:
        print(f"Видалення неможливе. {reason}")
        return

    finished_tickets = visitor_tickets(visitor.id)      # активних немає: це перевірив can_delete_visitor
    print(f"Буде видалено: {visitor}")
    if finished_tickets:
        print(f"Разом із ним буде видалено завершених талонів: {len(finished_tickets)}.")
    answer = ask_valid("Підтвердіть видалення (т/н): ", validate_yes_no)
    if answer != "yes":
        print("Видалення скасовано.")
        return

    for ticket in finished_tickets:
        del tickets[ticket.id]
    del visitors[visitor.id]
    print(f"Відвідувача з ID {visitor.id} видалено.")


# ---------- Події операцій (патерн Observer, див. observers.py) ----------

event_bus = EventBus()
history_log = HistoryObserver()         # журнал операцій
call_board = CallBoardObserver()        # табло останніх викликів
statistics = StatisticsObserver()       # лічильники та середня тривалість
for _observer in (history_log, call_board, statistics):
    event_bus.subscribe(_observer)

history = history_log.records           # той самий список: журнал доступний як і раніше


def _publish(action, success, **fields):
    """Публікує подію про результат операції; реакції на неї обробляють спостерігачі."""
    event_bus.publish(OperationEvent(action, success, **fields))


def _reject(action, reason, **ids):
    """Публікує подію про відхилену операцію та повертає (None, причина)."""
    _publish(action, False, reason=reason, **ids)
    return None, reason


def show_history():
    """Перегляд історії операцій (успішних і відхилених)."""
    print("--- Історія операцій ---")
    if not history:
        print("Історія операцій порожня.")
        return
    for rec in history:
        parts = []
        if rec["ticket_id"] is not None:
            parts.append(f"талон №{rec['ticket_id']}")
        if rec["visitor_id"] is not None:
            parts.append(f"відвідувач #{rec['visitor_id']}")
        if rec["operator_id"] is not None:
            parts.append(f"оператор #{rec['operator_id']}")
        details = ", ".join(parts) if parts else "—"
        result = "успішно" if rec["success"] else f"ВІДХИЛЕНО: {rec['reason']}"
        print(f"{rec['number']}. [{rec['time']:%H:%M:%S}] {rec['action']} "
              f"({details}) — {result}")
    done = sum(1 for r in history if r["success"])
    print(f"Усього записів: {len(history)} (успішних: {done}, відхилених: {len(history) - done}).")


def show_board():
    """Табло останніх викликів і статистика роботи (дані з спостерігачів)."""
    print(f"--- Табло викликів (останні {call_board.calls.maxlen}) ---")
    if not call_board.calls:
        print("Поки що викликів не було.")
    else:
        for call in reversed(call_board.calls):            # найновіші зверху
            print(f"[{call['time']:%H:%M:%S}] талон №{call['ticket_id']} "
                  f"{call['visitor_name'] or '—'} → вікно №{call['window_number']}")

    print("\n--- Статистика ---")
    print(f"Видано талонів: {statistics.issued}")
    print(f"Викликів: {statistics.called}")
    average = statistics.average_service_seconds
    print(f"Завершено обслуговувань: {statistics.finished}"
          + (f" (середня тривалість: {average:.1f} с)" if average is not None else ""))
    print(f"Відхилених операцій: {statistics.rejected}")
    print(f"У черзі зараз: {len(queue)}")


# ---------- Основний бізнес-процес: черга, виклик, початок обслуговування ----------

def active_ticket_of(visitor_id):
    """Повертає активний талон відвідувача (очікує / обслуговується) або None."""
    for ticket in visitor_tickets(visitor_id):
        if ticket.is_active():
            return ticket
    return None


def issue_ticket(visitor_id):
    """Видає талон відвідувачу й ставить його в кінець черги.

    Перевірка: один активний талон на відвідувача (BR-4).
    Повертає (талон, None) або (None, причина відмови).
    """
    visitor = find_visitor(visitor_id)
    if visitor is None:
        return _reject(ACTION_ISSUE, f"Відвідувача з ID {visitor_id} не знайдено.",
                       visitor_id=visitor_id)
    existing = active_ticket_of(visitor_id)
    if existing is not None:
        return _reject(ACTION_ISSUE,
                       f"Відвідувач {visitor.name} уже має активний талон "
                       f"№{existing.id} [{existing.status}].",
                       ticket_id=existing.id, visitor_id=visitor_id)

    ticket = Ticket(next(ticket_ids), visitor.id)   # зв'язок Ticket -> Visitor
    tickets[ticket.id] = ticket
    queue.append(ticket.id)                         # кінець черги (FIFO)
    _publish(ACTION_ISSUE, True, ticket_id=ticket.id, visitor_id=visitor.id)
    return ticket, None


def start_next_service(operator_id):
    """Основна операція: оператор викликає першого відвідувача з черги.

    Перевірки (дані змінюються лише після успішного проходження всіх):
      1. оператор існує;
      2. оператор вільний (BR-3);
      3. у черзі є очікуючі.
    Талон вибирається з початку черги (BR-1, FIFO).
    Повертає (талон, None) або (None, причина відмови).
    """
    operator = operators.get(operator_id)
    if operator is None:
        return _reject(ACTION_CALL, f"Оператора з ID {operator_id} не знайдено.",
                       operator_id=operator_id)
    if not operator.is_free():
        return _reject(ACTION_CALL,
                       f"Оператор {operator.name} уже обслуговує талон "
                       f"№{operator.current_ticket_id}. Спочатку завершіть обслуговування.",
                       ticket_id=operator.current_ticket_id, operator_id=operator.id)
    if not queue:
        return _reject(ACTION_CALL, "Черга порожня, викликати нікого.",
                       operator_id=operator.id)

    ticket = tickets[queue.popleft()]
    ticket.start_service(operator.id)               # статус «обслуговується»
    operator.take(ticket.id)                        # оператор зайнятий
    visitor = visitors.get(ticket.visitor_id)
    _publish(ACTION_CALL, True, ticket_id=ticket.id, visitor_id=ticket.visitor_id,
             operator_id=operator.id, window_number=operator.window_number,
             visitor_name=visitor.name if visitor else None)
    return ticket, None


def add_to_queue():
    """Додавання відвідувача в чергу: видача талона (діалог з користувачем)."""
    print("--- Видача талона ---")
    if not visitors:
        print("Немає зареєстрованих відвідувачів. Спочатку зареєструйте відвідувача.")
        return
    visitor_id = ask_id("Введіть ID відвідувача: ")
    ticket, error = issue_ticket(visitor_id)
    if error:
        print(f"Талон не видано. {error}")
        return
    ahead = len(queue) - 1
    print(f"Талон №{ticket.id} видано. Відвідувач: {visitors[ticket.visitor_id].name}")
    print(f"Перед вами в черзі: {ahead}.")


def _ask_operator_id(title):
    """Друкує заголовок операції й запитує ID оператора; None, якщо операторів ще немає."""
    print(f"--- {title} ---")
    if not operators:
        print("Немає операторів. Спочатку додайте оператора.")
        return None
    return ask_id("Введіть ID оператора: ")


def call_next():
    """Виклик наступного відвідувача (діалог з користувачем)."""
    operator_id = _ask_operator_id("Виклик наступного відвідувача")
    if operator_id is None:
        return
    ticket, error = start_next_service(operator_id)
    if error:
        print(f"Виклик неможливий. {error}")
        return
    visitor = visitors[ticket.visitor_id]
    operator = operators[ticket.operator_id]
    print(f"Запрошується талон №{ticket.id}, {visitor.name}, "
          f"вікно №{operator.window_number}.")
    print(f"Мета візиту: {visitor.purpose}. Статус талона: {ticket.status}.")
    print(f"Залишилось в черзі: {len(queue)}.")


def finish_current_service(operator_id):
    """Завершує обслуговування поточного відвідувача оператора.

    Перевірки (дані змінюються лише після успішного проходження всіх):
      1. оператор існує;
      2. оператор обслуговує талон (інакше завершувати нічого або вже завершено);
      3. талон справді має статус «обслуговується» і належить цьому оператору.
    Після успіху талон стає «завершено», а оператор вільним.
    Повертає (талон, None) або (None, причина відмови).
    """
    operator = operators.get(operator_id)
    if operator is None:
        return _reject(ACTION_FINISH, f"Оператора з ID {operator_id} не знайдено.",
                       operator_id=operator_id)
    if operator.is_free():
        last = [t for t in tickets.values()
                if t.operator_id == operator.id and t.status == STATUS_DONE]
        if last:
            reason = (f"Немає активного обслуговування: талон №{last[-1].id} "
                      f"оператора {operator.name} уже завершено.")
        else:
            reason = f"Немає активного обслуговування: оператор {operator.name} вільний."
        return _reject(ACTION_FINISH, reason, operator_id=operator.id,
                       ticket_id=last[-1].id if last else None)

    ticket = tickets.get(operator.current_ticket_id)
    if ticket is None or ticket.status != STATUS_SERVING or ticket.operator_id != operator.id:
        return _reject(ACTION_FINISH,
                       f"Талон №{operator.current_ticket_id} не можна завершити: "
                       f"він не перебуває в обслуговуванні цього оператора.",
                       ticket_id=operator.current_ticket_id, operator_id=operator.id)

    ticket.finish()                                  # статус «завершено», finished_at
    operator.release()                               # оператор вільний
    _publish(ACTION_FINISH, True, ticket_id=ticket.id, visitor_id=ticket.visitor_id,
             operator_id=operator.id,
             duration_seconds=(ticket.finished_at - ticket.called_at).total_seconds())
    return ticket, None


def finish_service():
    """Завершення обслуговування (діалог з користувачем)."""
    operator_id = _ask_operator_id("Завершення обслуговування")
    if operator_id is None:
        return
    ticket, error = finish_current_service(operator_id)
    if error:
        print(f"Завершити неможливо. {error}")
        return
    duration = int((ticket.finished_at - ticket.called_at).total_seconds())
    print(f"Обслуговування талона №{ticket.id} ({visitor_display_name(ticket.visitor_id)}) завершено. "
          f"Тривалість: {duration} с.")
    print(f"Оператор {operators[ticket.operator_id].name} вільний, "
          f"можна викликати наступного.")


def show_ticket():
    """Перегляд талона за ID: поточний стан і дозволені переходи."""
    print("--- Перегляд талона за ID ---")
    if not tickets:
        print("Список талонів порожній.")
        return
    ticket_id = ask_id("Введіть ID талона: ")
    ticket = tickets.get(ticket_id)
    if ticket is None:
        print(f"Талона з ID {ticket_id} не знайдено.")
        return

    next_states = ALLOWED_TRANSITIONS[ticket.status]
    print(f"Талон №{ticket.id}")
    print(f"Відвідувач: {visitor_display_name(ticket.visitor_id)}")
    print(f"Поточний стан: {ticket.status}")
    print("Дозволені переходи: "
          + (", ".join(f"«{s}»" for s in next_states) if next_states
             else "немає (кінцевий стан)"))
    print(f"Створено: {ticket.created_at:{TIME_FORMAT}}")
    print("Викликано: " + (f"{ticket.called_at:{TIME_FORMAT}}" if ticket.called_at else "—"))
    print("Завершено: " + (f"{ticket.finished_at:{TIME_FORMAT}}" if ticket.finished_at else "—"))


def visitor_status_ticket(visitor_id):
    """Талон, який визначає «статус» відвідувача: активний, а якщо його немає, останній за номером.

    Повертає None, якщо в відвідувача ще не було талонів.
    """
    active = active_ticket_of(visitor_id)
    if active is not None:
        return active
    own = visitor_tickets(visitor_id)
    return max(own, key=lambda t: t.id) if own else None


def show_queue():
    """Поточна черга: хто обслуговується зараз і хто чекає (у порядку виклику, FIFO)."""
    print("--- Поточна черга ---")
    serving = [t for t in tickets.values() if t.status == STATUS_SERVING]
    if not queue and not serving:
        print("Черга порожня.")
        return

    if serving:
        print("Зараз обслуговуються:")
        for ticket in serving:
            operator = operators.get(ticket.operator_id)
            window = f"вікно №{operator.window_number}, {operator.name}" if operator else "—"
            print(f"  Талон №{ticket.id} — {visitor_display_name(ticket.visitor_id)} → {window}")
    if queue:
        print("Очікують (у порядку виклику):")
        for position, ticket_id in enumerate(queue, start=1):
            ticket = tickets[ticket_id]
            visitor = visitors.get(ticket.visitor_id)
            purpose = visitor.purpose if visitor else "—"
            print(f"  {position}. Талон №{ticket.id} — {visitor_display_name(ticket.visitor_id)} "
                  f"({purpose}) [{ticket.status}]")
    print(f"Очікують: {len(queue)}.")
