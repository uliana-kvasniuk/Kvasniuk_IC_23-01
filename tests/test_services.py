"""Тести бізнес-логіки services.py: видача талона, виклик, завершення, видалення, журнал."""

import unittest

from helpers import fresh_services, run_with_input, capture_output, snapshot
from models import STATUS_WAITING, STATUS_SERVING, STATUS_DONE


class ServicesTestCase(unittest.TestCase):
    def setUp(self):
        self.s = fresh_services()

    def add_visitors(self, *names):
        return [self.s.create_visitor(name, "Консультація") for name in names]


class CreationTests(ServicesTestCase):
    def test_visitor_ids_are_unique_and_sequential(self):
        a, b, c = self.add_visitors("Іван", "Марія", "Петро")
        self.assertEqual([a.id, b.id, c.id], [1, 2, 3])
        self.assertEqual(set(self.s.visitors), {1, 2, 3})

    def test_failed_creation_leaves_no_gap_in_ids(self):
        self.s.create_visitor("Іван", "Мета")
        with self.assertRaises(ValueError):
            self.s.create_visitor("", "Мета")
        self.assertEqual(self.s.create_visitor("Марія", "Мета").id, 2)
        self.assertEqual(len(self.s.visitors), 2)

    def test_create_operator_stores_object(self):
        operator = self.s.create_operator("Олена", 2)
        self.assertEqual(operator.id, 1)
        self.assertIs(self.s.operators[1], operator)

    def test_register_visitor_dialog_repeats_until_valid(self):
        output = run_with_input(self.s.register_visitor,
                                "", "Іван Петренко", "   ", "Консультація")
        self.assertIn("Ім'я не може бути порожнім", output)
        self.assertIn("Вкажіть мету візиту", output)
        self.assertIn("Відвідувача зареєстровано. Його ID: 1.", output)
        self.assertEqual(self.s.visitors[1].name, "Іван Петренко")
        self.assertEqual(len(self.s.visitors), 1)

    def test_add_operator_rejects_taken_window(self):
        self.s.create_operator("Олена", 2)
        output = run_with_input(self.s.add_operator, "Петро", "2", "3")
        self.assertIn("Вікно №2 уже зайняте: там працює оператор Олена.", output)
        self.assertEqual(self.s.operators[2].window_number, 3)


class QueueFlowTests(ServicesTestCase):
    def test_issue_ticket_puts_visitor_in_queue(self):
        visitor, = self.add_visitors("Іван")
        ticket, error = self.s.issue_ticket(visitor.id)
        self.assertIsNone(error)
        self.assertEqual((ticket.id, ticket.visitor_id, ticket.status), (1, 1, STATUS_WAITING))
        self.assertEqual(list(self.s.queue), [1])

    def test_issue_ticket_dialog_message(self):
        self.add_visitors("Іван Петренко")
        output = run_with_input(self.s.add_to_queue, "1")
        self.assertIn("Талон №1 видано. Відвідувач: Іван Петренко", output)
        self.assertIn("Перед вами в черзі: 0.", output)

    def test_fifo_order_of_calls(self):
        """BR-1: першим обслуговують того, хто став у чергу раніше."""
        a, b, c = self.add_visitors("Іван", "Марія", "Петро")
        operator = self.s.create_operator("Олена", 1)
        for visitor in (a, b, c):
            self.s.issue_ticket(visitor.id)
        served = []
        for _ in range(3):
            ticket, error = self.s.start_next_service(operator.id)
            self.assertIsNone(error)
            served.append(ticket.visitor_id)
            self.s.finish_current_service(operator.id)
        self.assertEqual(served, [a.id, b.id, c.id])

    def test_call_next_changes_ticket_operator_and_queue(self):
        a, b = self.add_visitors("Іван", "Марія")
        operator = self.s.create_operator("Олена", 2)
        self.s.issue_ticket(a.id)
        self.s.issue_ticket(b.id)
        ticket, error = self.s.start_next_service(operator.id)
        self.assertIsNone(error)
        self.assertEqual(ticket.id, 1)
        self.assertEqual(ticket.status, STATUS_SERVING)
        self.assertEqual(ticket.operator_id, operator.id)
        self.assertEqual(operator.current_ticket_id, 1)
        self.assertEqual(list(self.s.queue), [2])
        self.assertEqual(self.s.tickets[2].status, STATUS_WAITING)

    def test_finish_frees_operator_and_closes_ticket(self):
        a, = self.add_visitors("Іван")
        operator = self.s.create_operator("Олена", 2)
        self.s.issue_ticket(a.id)
        self.s.start_next_service(operator.id)
        ticket, error = self.s.finish_current_service(operator.id)
        self.assertIsNone(error)
        self.assertEqual(ticket.status, STATUS_DONE)
        self.assertIsNotNone(ticket.finished_at)
        self.assertTrue(operator.is_free())

    def test_new_ticket_allowed_after_finish(self):
        a, = self.add_visitors("Іван")
        operator = self.s.create_operator("Олена", 2)
        self.s.issue_ticket(a.id)
        self.s.start_next_service(operator.id)
        self.s.finish_current_service(operator.id)
        ticket, error = self.s.issue_ticket(a.id)
        self.assertIsNone(error)
        self.assertEqual(ticket.id, 2)


class RejectedOperationTests(ServicesTestCase):
    """Помилкові операції повертають причину й не змінюють дані."""

    def assertRejected(self, result, expected_reason):
        ticket, reason = result
        self.assertIsNone(ticket)
        self.assertEqual(reason, expected_reason)

    def test_second_active_ticket_is_rejected(self):
        """BR-4: один активний талон на відвідувача."""
        a, = self.add_visitors("Іван")
        self.s.issue_ticket(a.id)
        before = snapshot(self.s)
        result = self.s.issue_ticket(a.id)
        self.assertRejected(result, "Відвідувач Іван уже має активний талон №1 [очікує].")
        self.assertEqual(snapshot(self.s), before)

    def test_unknown_visitor_gets_no_ticket(self):
        before = snapshot(self.s)
        self.assertRejected(self.s.issue_ticket(99), "Відвідувача з ID 99 не знайдено.")
        self.assertEqual(snapshot(self.s), before)

    def test_call_with_empty_queue_is_rejected(self):
        operator = self.s.create_operator("Олена", 2)
        before = snapshot(self.s)
        self.assertRejected(self.s.start_next_service(operator.id),
                            "Черга порожня, викликати нікого.")
        self.assertEqual(snapshot(self.s), before)

    def test_busy_operator_cannot_call_next(self):
        """BR-3: один відвідувач за раз."""
        a, b = self.add_visitors("Іван", "Марія")
        operator = self.s.create_operator("Олена", 2)
        self.s.issue_ticket(a.id)
        self.s.issue_ticket(b.id)
        self.s.start_next_service(operator.id)
        before = snapshot(self.s)
        self.assertRejected(
            self.s.start_next_service(operator.id),
            "Оператор Олена уже обслуговує талон №1. Спочатку завершіть обслуговування.")
        self.assertEqual(snapshot(self.s), before)
        self.assertEqual(list(self.s.queue), [2])

    def test_unknown_operator_cannot_call_or_finish(self):
        self.assertRejected(self.s.start_next_service(5), "Оператора з ID 5 не знайдено.")
        self.assertRejected(self.s.finish_current_service(5), "Оператора з ID 5 не знайдено.")

    def test_finish_without_service_is_rejected(self):
        operator = self.s.create_operator("Олена", 2)
        self.assertRejected(self.s.finish_current_service(operator.id),
                            "Немає активного обслуговування: оператор Олена вільний.")

    def test_repeated_finish_is_rejected(self):
        """BR-4: повторне завершення заборонене."""
        a, = self.add_visitors("Іван")
        operator = self.s.create_operator("Олена", 2)
        self.s.issue_ticket(a.id)
        self.s.start_next_service(operator.id)
        self.s.finish_current_service(operator.id)
        before = snapshot(self.s)
        self.assertRejected(
            self.s.finish_current_service(operator.id),
            "Немає активного обслуговування: талон №1 оператора Олена уже завершено.")
        self.assertEqual(snapshot(self.s), before)


class DeleteVisitorTests(ServicesTestCase):
    def test_can_delete_visitor_without_tickets(self):
        a, = self.add_visitors("Іван")
        self.assertEqual(self.s.can_delete_visitor(a.id), (True, ""))

    def test_cannot_delete_visitor_in_queue(self):
        a, = self.add_visitors("Іван")
        self.s.issue_ticket(a.id)
        allowed, reason = self.s.can_delete_visitor(a.id)
        self.assertFalse(allowed)
        self.assertIn("активний талон №1 [очікує]", reason)

    def test_delete_dialog_blocked_for_served_visitor(self):
        a, = self.add_visitors("Іван")
        operator = self.s.create_operator("Олена", 2)
        self.s.issue_ticket(a.id)
        self.s.start_next_service(operator.id)
        before = snapshot(self.s)
        output = run_with_input(self.s.delete_visitor, "1")
        self.assertIn("Видалення неможливе. Відвідувач має активний талон №1 [обслуговується].",
                      output)
        self.assertEqual(snapshot(self.s), before)

    def test_delete_after_finish_removes_visitor_and_finished_tickets(self):
        a, b = self.add_visitors("Іван", "Марія")
        operator = self.s.create_operator("Олена", 2)
        self.s.issue_ticket(a.id)
        self.s.start_next_service(operator.id)
        self.s.finish_current_service(operator.id)
        output = run_with_input(self.s.delete_visitor, "1", "т")
        self.assertIn("Відвідувача з ID 1 видалено.", output)
        self.assertNotIn(1, self.s.visitors)
        self.assertIn(2, self.s.visitors)
        self.assertEqual(self.s.tickets, {})

    def test_delete_cancelled_by_user_keeps_data(self):
        self.add_visitors("Іван")
        before = snapshot(self.s)
        output = run_with_input(self.s.delete_visitor, "1", "н")
        self.assertIn("Видалення скасовано.", output)
        self.assertEqual(snapshot(self.s), before)


class HistoryAndQueueViewTests(ServicesTestCase):
    def test_history_records_success_and_rejection(self):
        a, = self.add_visitors("Іван")
        operator = self.s.create_operator("Олена", 2)
        self.s.issue_ticket(a.id)
        self.s.issue_ticket(a.id)                       # відхилено
        self.s.start_next_service(operator.id)
        records = self.s.history
        self.assertEqual([(r["action"], r["success"]) for r in records],
                         [("видача талона", True), ("видача талона", False),
                          ("виклик наступного", True)])
        self.assertIn("уже має активний талон", records[1]["reason"])

    def test_statistics_match_actions(self):
        a, b = self.add_visitors("Іван", "Марія")
        operator = self.s.create_operator("Олена", 2)
        self.s.issue_ticket(a.id)
        self.s.issue_ticket(b.id)
        self.s.start_next_service(operator.id)
        self.s.start_next_service(operator.id)          # відхилено: оператор зайнятий
        self.s.finish_current_service(operator.id)
        stats = self.s.statistics
        self.assertEqual((stats.issued, stats.called, stats.finished, stats.rejected),
                         (2, 1, 1, 1))

    def test_show_queue_when_empty(self):
        self.assertIn("Черга порожня.", capture_output(self.s.show_queue))

    def test_show_queue_lists_serving_and_waiting(self):
        a, b, c = self.add_visitors("Іван Петренко", "Марія Коваль", "Петро Бондар")
        operator = self.s.create_operator("Олена", 2)
        for visitor in (a, b, c):
            self.s.issue_ticket(visitor.id)
        self.s.start_next_service(operator.id)
        output = capture_output(self.s.show_queue)
        self.assertIn("Талон №1 — Іван Петренко → вікно №2, Олена", output)
        self.assertIn("1. Талон №2 — Марія Коваль (Консультація) [очікує]", output)
        self.assertIn("2. Талон №3 — Петро Бондар (Консультація) [очікує]", output)
        self.assertIn("Очікують: 2.", output)


if __name__ == "__main__":
    unittest.main()
