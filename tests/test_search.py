"""Тести пошуку, фільтрації, сортування та демонстраційних даних."""

import unittest

from helpers import fresh_services, run_with_input, snapshot
import demo
import search


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.s = fresh_services()
        demo.load_demo_data()

    def ids(self, **kwargs):
        return [visitor.id for visitor, _ in search.search_visitors(**kwargs)]

    def test_demo_data_created_through_normal_operations(self):
        self.assertEqual((len(self.s.visitors), len(self.s.operators), len(self.s.tickets)),
                         (10, 3, 7))
        statuses = [self.s.tickets[i].status for i in range(1, 8)]
        self.assertEqual(statuses, ["завершено"] * 2 + ["обслуговується"] * 2 + ["очікує"] * 3)
        self.assertEqual(list(self.s.queue), [5, 6, 7])

    def test_demo_not_loaded_into_non_empty_system(self):
        before = snapshot(self.s)
        self.assertFalse(demo.load_demo_data())
        self.assertEqual(snapshot(self.s), before)

    def test_search_is_case_insensitive(self):
        self.assertEqual(self.ids(query="іван"), self.ids(query="ІВАН"))
        self.assertIn(1, self.ids(query="ІВАН"))

    def test_results_contain_only_matching_records(self):
        for visitor, _ in search.search_visitors(query="оплат"):
            self.assertIn("оплат", (visitor.name + " " + visitor.purpose).casefold())

    def test_search_in_single_field(self):
        by_name = self.ids(query="оплат", field="name")
        by_purpose = self.ids(query="оплат", field="purpose")
        self.assertEqual(by_name, [])
        self.assertTrue(by_purpose)

    def test_no_matches_returns_empty_list(self):
        self.assertEqual(self.ids(query="zzzz"), [])

    def test_no_match_message_in_dialog(self):
        output = run_with_input(search.search_menu, "zzzz", "", "", "", "")
        self.assertIn("Збігів не знайдено. Змініть запит або фільтри.", output)

    def test_filter_by_status(self):
        self.assertEqual(self.ids(status="очікує"), [5, 6, 7])
        self.assertEqual(self.ids(status="завершено"), [1, 2])
        self.assertEqual(self.ids(status="без талона"), [8, 9, 10])

    def test_search_and_filter_combined(self):
        for visitor_id in self.ids(query="а", status="очікує"):
            self.assertIn(visitor_id, (5, 6, 7))

    def test_sort_by_name_follows_ukrainian_alphabet(self):
        self.assertEqual(self.ids(sort_by="name"), [6, 7, 5, 1, 10, 4, 2, 3, 8, 9])

    def test_sort_descending_reverses_order(self):
        self.assertEqual(self.ids(sort_by="id", descending=True), list(range(10, 0, -1)))

    def test_invalid_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            search.search_visitors(field="phone")
        with self.assertRaises(ValueError):
            search.search_visitors(status="скасовано")
        with self.assertRaises(ValueError):
            search.search_visitors(sort_by="age")

    def test_search_does_not_change_data(self):
        before, history_len = snapshot(self.s), len(self.s.history)
        self.ids(query="іван")
        run_with_input(search.search_menu, "оплата", "", "", "", "")
        self.assertEqual(snapshot(self.s), before)
        self.assertEqual(len(self.s.history), history_len)


if __name__ == "__main__":
    unittest.main()
