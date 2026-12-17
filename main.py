import demo
import search
import services

PROGRAM_NAME = "Система управління чергою відвідувачів"
VARIANT_NUMBER = 4

EXIT_CHOICE = "0"

# Пункти меню: номер -> (назва, функція)
MENU_ITEMS = {
    "1": ("Зареєструвати відвідувача", services.register_visitor),
    "2": ("Додати оператора", services.add_operator),
    "3": ("Показати всіх відвідувачів", services.list_visitors),
    "4": ("Показати всіх операторів", services.list_operators),
    "5": ("Переглянути відвідувача або оператора за ID", services.view_by_id),
    "6": ("Редагувати відвідувача", services.edit_visitor),
    "7": ("Видалити відвідувача", services.delete_visitor),
    "8": ("Додати відвідувача в чергу (видати талон)", services.add_to_queue),
    "9": ("Показати чергу", services.show_queue),
    "10": ("Викликати наступного відвідувача", services.call_next),
    "11": ("Завершити обслуговування", services.finish_service),
    "12": ("Показати історію операцій", services.show_history),
    "13": ("Переглянути стан талона за ID", services.show_ticket),
    "14": ("Пошук і фільтрація відвідувачів", search.search_menu),
    "15": ("Завантажити демонстраційні дані", demo.load_demo_menu),
    "16": ("Табло викликів і статистика", services.show_board),
}


def print_header():
    print("=" * 50)
    print(f"Назва програми: {PROGRAM_NAME}")
    print(f"Номер варіанта: {VARIANT_NUMBER}")
    print("=" * 50)
    print("Програму успішно запущено.")


def print_menu():
    print()
    print("--- МЕНЮ ---")
    for key, (title, _) in MENU_ITEMS.items():
        print(f"{key}. {title}")
    print(f"{EXIT_CHOICE}. Вихід")


def menu_error_message(choice):
    """Пояснення, чому введений пункт меню неправильний."""
    last = len(MENU_ITEMS)
    if not choice:
        return f"Ви нічого не ввели. Введіть номер пункту від {EXIT_CHOICE} до {last}."
    if not (choice.isascii() and choice.isdigit()):
        return (f"Невірний пункт меню «{choice}»: потрібно ввести число цифрами "
                f"від {EXIT_CHOICE} до {last}.")
    return f"Пункту меню {choice} не існує. Введіть число від {EXIT_CHOICE} до {last}."


def main():
    print_header()

    while True:
        print_menu()
        try:
            choice = input("Оберіть пункт меню: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nВведення перервано.")
            break

        if choice == EXIT_CHOICE:
            break

        if choice in MENU_ITEMS:
            print()
            _, action = MENU_ITEMS[choice]
            try:
                action()
            except KeyboardInterrupt:
                print("\nОперацію скасовано.")
            except EOFError:
                print("\nВведення перервано.")
                break
            except Exception as error:      # непередбачена помилка не має зупиняти програму
                print(f"Операцію не виконано через внутрішню помилку: {error}")
        else:
            print(menu_error_message(choice))

    print("Роботу програми завершено. До побачення!")


if __name__ == "__main__":
    main()
