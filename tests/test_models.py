"""Тести класів Visitor, Ticket, Operator: створення, методи, правила, помилки."""

import unittest
from datetime import datetime

import helpers  # noqa: F401  (додає корінь проєкту до шляху імпорту)
from models import (Visitor, Ticket, Operator, can_transition, ALLOWED_TRANSITIONS,
                    STATUS_WAITING, STATUS_SERVING, STATUS_DONE)

STATUSES = (STATUS_WAITING, STATUS_SERVING, STATUS_DONE)


class VisitorTests(unittest.TestCase):
    def test_creation_sets_attributes(self):
        visitor = Visitor(1, "Іван Петренко", "Консультація")
        self.assertEqual(visitor.id, 1)
        self.assertEqual(visitor.name, "Іван Петренко")
        self.assertEqual(visitor.purpose, "Консультація")
        self.assertIsInstance(visitor.registered_at, datetime)

    def test_creation_trims_spaces(self):
        visitor = Visitor(1, "  Марія Коваль  ", "  Оплата ")
        self.assertEqual(visitor.name, "Марія Коваль")
        self.assertEqual(visitor.purpose, "Оплата")

    def test_get_info_and_str(self):
        visitor = Visitor(3, "Іван Петренко", "Консультація")
        self.assertEqual(visitor.get_info(), "Іван Петренко (мета візиту: Консультація)")
        self.assertEqual(str(visitor), "Відвідувач #3: Іван Петренко (мета візиту: Консультація)")

    def test_empty_name_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Ім'я не може бути порожнім"):
            Visitor(1, "   ", "Консультація")

    def test_empty_purpose_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Вкажіть мету візиту"):
            Visitor(1, "Іван", "")

    def test_name_with_digits_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "лише літери"):
            Visitor(1, "Іван123", "Мета")

    def test_name_length_boundary(self):
        self.assertEqual(len(Visitor(1, "А" * 50, "Мета").name), 50)
        with self.assertRaisesRegex(ValueError, "максимум 50 символів"):
            Visitor(1, "А" * 51, "Мета")

    def test_purpose_length_boundary(self):
        self.assertEqual(len(Visitor(1, "Іван", "м" * 100).purpose), 100)
        with self.assertRaisesRegex(ValueError, "максимум 100 символів"):
            Visitor(1, "Іван", "м" * 101)


class TicketTests(unittest.TestCase):
    def test_creation_initial_state(self):
        ticket = Ticket(5, 2)
        self.assertEqual((ticket.id, ticket.visitor_id), (5, 2))
        self.assertEqual(ticket.status, STATUS_WAITING)
        self.assertIsNone(ticket.operator_id)
        self.assertIsNone(ticket.called_at)
        self.assertIsNone(ticket.finished_at)
        self.assertIsInstance(ticket.created_at, datetime)

    def test_start_service_changes_state(self):
        ticket = Ticket(1, 1)
        ticket.start_service(operator_id=7)
        self.assertEqual(ticket.status, STATUS_SERVING)
        self.assertEqual(ticket.operator_id, 7)
        self.assertIsInstance(ticket.called_at, datetime)

    def test_finish_changes_state(self):
        ticket = Ticket(1, 1)
        ticket.start_service(1)
        ticket.finish()
        self.assertEqual(ticket.status, STATUS_DONE)
        self.assertIsInstance(ticket.finished_at, datetime)

    def test_is_active_for_each_status(self):
        ticket = Ticket(1, 1)
        self.assertTrue(ticket.is_active())
        ticket.start_service(1)
        self.assertTrue(ticket.is_active())
        ticket.finish()
        self.assertFalse(ticket.is_active())

    def test_str_contains_number_status_visitor(self):
        text = str(Ticket(4, 9))
        self.assertIn("Талон №4 [очікує]", text)
        self.assertIn("відвідувач #9", text)

    def test_repeated_finish_is_rejected(self):
        ticket = Ticket(1, 1)
        ticket.start_service(1)
        ticket.finish()
        finished_at = ticket.finished_at
        with self.assertRaisesRegex(ValueError, "уже завершено"):
            ticket.finish()
        self.assertEqual(ticket.finished_at, finished_at)

    def test_finish_without_service_is_rejected(self):
        ticket = Ticket(1, 1)
        with self.assertRaisesRegex(ValueError, "Недопустимий перехід"):
            ticket.finish()
        self.assertEqual(ticket.status, STATUS_WAITING)
        self.assertIsNone(ticket.finished_at)

    def test_start_service_twice_is_rejected(self):
        ticket = Ticket(1, 1)
        ticket.start_service(1)
        called_at = ticket.called_at
        with self.assertRaises(ValueError):
            ticket.start_service(2)
        self.assertEqual(ticket.operator_id, 1)
        self.assertEqual(ticket.called_at, called_at)

    def test_direct_status_assignment_follows_rules(self):
        ticket = Ticket(1, 1)
        with self.assertRaisesRegex(ValueError, "«очікує» → «завершено»"):
            ticket.status = STATUS_DONE
        self.assertEqual(ticket.status, STATUS_WAITING)

    def test_unknown_status_is_rejected(self):
        ticket = Ticket(1, 1)
        with self.assertRaises(ValueError):
            ticket.status = "скасовано"
        self.assertEqual(ticket.status, STATUS_WAITING)

    def test_all_nine_transitions(self):
        allowed = {(STATUS_WAITING, STATUS_SERVING), (STATUS_SERVING, STATUS_DONE)}
        for old in STATUSES:
            for new in STATUSES:
                with self.subTest(old=old, new=new):
                    ticket = Ticket(1, 1)
                    ticket._status = old
                    self.assertEqual(can_transition(old, new), (old, new) in allowed)
                    if (old, new) in allowed:
                        ticket.status = new
                        self.assertEqual(ticket.status, new)
                    else:
                        with self.assertRaises(ValueError):
                            ticket.status = new
                        self.assertEqual(ticket.status, old)

    def test_final_state_has_no_transitions(self):
        self.assertEqual(ALLOWED_TRANSITIONS[STATUS_DONE], ())


class OperatorTests(unittest.TestCase):
    def test_creation_sets_attributes(self):
        operator = Operator(1, "Олена", 2)
        self.assertEqual((operator.id, operator.name, operator.window_number), (1, "Олена", 2))
        self.assertIsNone(operator.current_ticket_id)
        self.assertTrue(operator.is_free())

    def test_take_and_release(self):
        operator = Operator(1, "Олена", 2)
        operator.take(10)
        self.assertFalse(operator.is_free())
        self.assertEqual(operator.current_ticket_id, 10)
        operator.release()
        self.assertTrue(operator.is_free())

    def test_str_shows_state(self):
        operator = Operator(1, "Олена", 2)
        self.assertEqual(str(operator), "Оператор #1: Олена, вікно №2 (вільний)")
        operator.take(5)
        self.assertEqual(str(operator), "Оператор #1: Олена, вікно №2 (обслуговує талон №5)")

    def test_busy_operator_cannot_take_second_ticket(self):
        operator = Operator(1, "Олена", 2)
        operator.take(1)
        with self.assertRaisesRegex(ValueError, "зайнятий: обслуговує талон №1"):
            operator.take(2)
        self.assertEqual(operator.current_ticket_id, 1)

    def test_free_operator_cannot_release(self):
        with self.assertRaisesRegex(ValueError, "не обслуговує жодного талона"):
            Operator(1, "Олена", 2).release()

    def test_window_number_boundaries(self):
        self.assertEqual(Operator(1, "Оля", 1).window_number, 1)
        self.assertEqual(Operator(1, "Оля", 99).window_number, 99)
        for bad in (0, 100, -1, "5", 2.5, True, None):
            with self.subTest(window=bad):
                with self.assertRaises(ValueError):
                    Operator(1, "Оля", bad)

    def test_empty_operator_name_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Ім'я оператора не може бути порожнім"):
            Operator(1, "", 2)


if __name__ == "__main__":
    unittest.main()
