"""Тести консольного меню: неправильні пункти, повторний вибір, вихід."""

import contextlib
import io
import unittest
from unittest.mock import patch

from helpers import fresh_services, run_with_input
import main


class MenuTests(unittest.TestCase):
    def setUp(self):
        fresh_services()

    def test_menu_has_16_working_items_without_stubs(self):
        self.assertEqual(len(main.MENU_ITEMS), 16)
        for number, (title, action) in main.MENU_ITEMS.items():
            self.assertTrue(callable(action), number)

    def test_error_messages_for_wrong_choices(self):
        self.assertEqual(main.menu_error_message(""),
                         "Ви нічого не ввели. Введіть номер пункту від 0 до 16.")
        self.assertEqual(main.menu_error_message("99"),
                         "Пункту меню 99 не існує. Введіть число від 0 до 16.")
        self.assertEqual(main.menu_error_message("abc"),
                         "Невірний пункт меню «abc»: потрібно ввести число цифрами від 0 до 16.")
        self.assertIn("потрібно ввести число цифрами", main.menu_error_message("٣"))

    def test_wrong_choices_do_not_stop_program(self):
        output = run_with_input(main.main, "abc", "99", "", "-1", "0")
        self.assertIn("Пункту меню 99 не існує", output)
        self.assertIn("Ви нічого не ввели", output)
        self.assertIn("Невірний пункт меню «abc»", output)
        self.assertIn("Роботу програми завершено. До побачення!", output)

    def test_repeated_choice_returns_to_menu(self):
        output = run_with_input(main.main, "3", "3", "9", "0")
        self.assertEqual(output.count("Список відвідувачів порожній."), 2)
        self.assertIn("Черга порожня.", output)

    def test_full_cycle_through_menu(self):
        output = run_with_input(
            main.main,
            "1", "Іван Петренко", "Консультація",
            "2", "Олена", "2",
            "8", "1",
            "10", "1",
            "11", "1",
            "0")
        self.assertIn("Запрошується талон №1, Іван Петренко, вікно №2.", output)
        self.assertIn("Обслуговування талона №1 (Іван Петренко) завершено.", output)

    def test_end_of_input_exits_gracefully(self):
        buffer = io.StringIO()
        with patch("builtins.input", side_effect=["3", EOFError()]):
            with contextlib.redirect_stdout(buffer):
                main.main()                                  # не має кидати виняток
        output = buffer.getvalue()
        self.assertIn("Список відвідувачів порожній.", output)
        self.assertIn("Введення перервано.", output)
        self.assertIn("Роботу програми завершено. До побачення!", output)


if __name__ == "__main__":
    unittest.main()
