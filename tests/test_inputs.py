"""Тести загальних функцій введення (inputs.py)."""

import unittest

import helpers  # noqa: F401
import inputs
from helpers import run_with_input


class ParseIntTests(unittest.TestCase):
    def test_valid_numbers(self):
        self.assertEqual(inputs.parse_int("5", 1, 99, "Вікно"), 5)
        self.assertEqual(inputs.parse_int("  42 ", 1, 99, "Вікно"), 42)

    def test_range_boundaries(self):
        self.assertEqual(inputs.parse_int("1", 1, 99, "Вікно"), 1)
        self.assertEqual(inputs.parse_int("99", 1, 99, "Вікно"), 99)
        for bad in ("0", "100", "-1"):
            with self.subTest(value=bad):
                with self.assertRaisesRegex(ValueError, "допустимі значення від 1 до 99"):
                    inputs.parse_int(bad, 1, 99, "Вікно")

    def test_empty_and_text_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "не може бути порожнім"):
            inputs.parse_int("   ", 1, 99, "Вікно")
        for bad in ("abc", "2.5", "1e3", "٣", "5 5"):
            with self.subTest(value=bad):
                with self.assertRaisesRegex(ValueError, "ціле число цифрами"):
                    inputs.parse_int(bad, 1, 99, "Вікно")

    def test_huge_number_is_rejected_without_crash(self):
        with self.assertRaisesRegex(ValueError, "занадто велике"):
            inputs.parse_int("9" * 5000, 1, inputs.MAX_ID, "ID")

    def test_id_limit(self):
        self.assertEqual(inputs.parse_int("999999", 1, inputs.MAX_ID, "ID"), 999999)
        with self.assertRaises(ValueError):
            inputs.parse_int("1000000", 1, inputs.MAX_ID, "ID")


class YesNoTests(unittest.TestCase):
    def test_yes_and_no_answers(self):
        for answer in ("т", "Так", "Y", " yes "):
            self.assertEqual(inputs.validate_yes_no(answer), "yes")
        for answer in ("н", "Ні", "n", "NO"):
            self.assertEqual(inputs.validate_yes_no(answer), "no")

    def test_unknown_answer_is_rejected(self):
        for answer in ("", "може", "1"):
            with self.subTest(answer=answer):
                with self.assertRaises(ValueError):
                    inputs.validate_yes_no(answer)


class AskTests(unittest.TestCase):
    def test_ask_id_repeats_until_valid(self):
        buffer_output = []

        def ask():
            buffer_output.append(inputs.ask_id("ID: "))

        output = run_with_input(ask, "", "abc", "0", "7")
        self.assertEqual(buffer_output, [7])
        self.assertEqual(output.count("ID:"), 3)       # три повідомлення про помилки

    def test_ask_optional_empty_means_keep(self):
        result = []
        run_with_input(lambda: result.append(inputs.ask_optional("Нове: ", str.strip)), "  ")
        self.assertEqual(result, [None])

    def test_ask_menu_choice_default_and_invalid(self):
        result = []
        options = {"1": "а", "2": "б"}
        run_with_input(lambda: result.append(inputs.ask_menu_choice("? ", options, "1")), "")
        run_with_input(lambda: result.append(inputs.ask_menu_choice("? ", options, "1")), "7", "2")
        self.assertEqual(result, ["1", "2"])


if __name__ == "__main__":
    unittest.main()
