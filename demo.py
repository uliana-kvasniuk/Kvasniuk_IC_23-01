"""Демонстраційні дані: 10 відвідувачів, 3 оператори й талони в різних статусах.

Дані створюються звичайними операціями системи (services), а не прямим записом у сховище.
"""

from datetime import datetime, timedelta

import services

DEMO_VISITORS = [
    ("Іван Петренко", "Консультація"),
    ("Марія Коваль", "Подання документів"),
    ("Олег Шевченко", "Отримання довідки"),
    ("Ірина Бондаренко", "Оплата послуг"),
    ("Єва Мельник", "Консультація щодо оплати"),
    ("Андрій Ткачук", "Подання документів"),
    ("Ганна Кравченко", "Отримання довідки"),
    ("Петро Іваненко", "Консультація"),
    ("Юлія Ґудзь", "Оплата послуг"),
    ("Ігор Савчук", "Реєстрація"),
]
DEMO_OPERATORS = [("Олена", 1), ("Максим", 2), ("Софія", 3)]


def load_demo_data():
    """Завантажує 10 відвідувачів і 3 операторів через звичайні операції системи.

    Підсумковий стан: завершено — перші два талони; обслуговуються — третій і четвертий;
    очікують — п'ятий, шостий, сьомий; без талона — останні три відвідувачі.
    Завантаження можливе лише в порожню систему, щоб не змішувати з реальними даними.
    Повертає True, якщо дані завантажено.
    """
    if services.visitors or services.operators or services.tickets:
        return False

    base = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    created = []
    for index, (name, purpose) in enumerate(DEMO_VISITORS):
        visitor = services.create_visitor(name, purpose)
        visitor.registered_at = base + timedelta(minutes=7 * index)   # різний час реєстрації
        created.append(visitor)
    operator_ids = [services.create_operator(name, window).id for name, window in DEMO_OPERATORS]
    first, second, third = operator_ids

    # ID беремо з створених об'єктів: лічильники можуть бути не з одиниці,
    # якщо раніше в системі вже були (й видалені) відвідувачі.
    for visitor in created[:7]:                 # талони отримують перші сім відвідувачів
        services.issue_ticket(visitor.id)
    for _ in range(2):                          # перший оператор обслуговує й завершує два талони
        services.start_next_service(first)
        services.finish_current_service(first)
    services.start_next_service(second)         # третій талон обслуговується
    services.start_next_service(third)          # четвертий талон обслуговується
    return True


def load_demo_menu():
    """Завантаження демонстраційних даних (діалог з користувачем)."""
    print("--- Демонстраційні дані ---")
    if load_demo_data():
        print(f"Завантажено відвідувачів: {len(services.visitors)}, "
              f"операторів: {len(services.operators)}, талонів: {len(services.tickets)}.")
        print("Тепер можна перевірити пошук (пункт 14).")
    else:
        print("Завантаження неможливе: у системі вже є дані. "
              "Демонстраційні дані завантажуються лише в порожню систему.")
