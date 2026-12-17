# Результати автоматизованого тестування

**Варіант:** 4 — Система управління чергою відвідувачів
**Етап:** 18 — модульні тести (`unittest`)
**Дата запуску:** 16.12.2026 · **Середовище:** Python 3.13.18, Linux

## 1. Як запустити

З кореня проєкту (де лежить `main.py`):

```bash
python -m unittest discover -s tests -v
```

Додаткових пакетів не потрібно, лише стандартна бібліотека Python 3.10+. Без `-v` вивід скорочений (крапки й підсумок). Запустити один файл: `python -m unittest discover -s tests -p test_models.py -v`.

## 2. Структура тестів

| Файл | Що перевіряє | Тестів |
|------|--------------|--------|
| `tests/test_models.py` | класи `Visitor`, `Ticket`, `Operator`: конструктори, методи, межі полів, переходи станів | 27 |
| `tests/test_services.py` | бізнес-логіка: ID, видача талона, виклик за FIFO, завершення, відмови, видалення, журнал і статистика, показ черги | 27 |
| `tests/test_search.py` | пошук, фільтр за статусом, сортування, демо-дані | 13 |
| `tests/test_inputs.py` | розбір чисел, відповіді так/ні, повторні запити | 10 |
| `tests/test_main.py` | меню: неправильні пункти, повторний вибір, повний цикл, вихід | 6 |
| `tests/helpers.py` | допоміжні засоби (не тести): чисте сховище, підстановка введення, знімок даних | — |
| **Разом** | | **83** |

## 3. Покриття обов'язкових типів перевірок

| Вимога | Приклад тесту | Що перевіряє конкретно |
|--------|---------------|------------------------|
| Створення об'єкта | `test_models.VisitorTests.test_creation_sets_attributes`, `TicketTests.test_creation_initial_state`, `OperatorTests.test_creation_sets_attributes` | значення `id`, `name`, `purpose`, початковий статус `очікує`, порожні `operator_id`, `called_at`, `finished_at` |
| Метод класу | `TicketTests.test_start_service_changes_state`, `test_finish_changes_state`, `OperatorTests.test_take_and_release`, `test_str_shows_state` | статус `обслуговується`, `operator_id`, `called_at`; текст «Оператор #1: Олена, вікно №2 (вільний)» |
| Бізнес-правило | `test_services.QueueFlowTests.test_fifo_order_of_calls` (BR-1), `RejectedOperationTests.test_busy_operator_cannot_call_next` (BR-3), `test_second_active_ticket_is_rejected` (BR-4), `test_models.VisitorTests.test_empty_name_is_rejected` (BR-2) | порядок обслуговування `[1, 2, 3]`; точний текст відмови |
| Помилкова операція | `test_repeated_finish_is_rejected`, `test_call_with_empty_queue_is_rejected`, `test_unknown_visitor_gets_no_ticket`, `test_delete_dialog_blocked_for_served_visitor` | повернуто причину відмови, а знімок даних до й після збігається |

Крім чотирьох обов'язкових типів перевірено: граничні значення (ім'я 50/51, мета 100/101, вікно 0/1/99/100, ID 999999/1000000), усі 9 пар переходів статусу, неправильні пункти меню, кінець введення, відсутність змін даних пошуком.

## 4. Результат запуску

Команда: `python -m unittest discover -s tests -v`

```text
test_ask_id_repeats_until_valid (test_inputs.AskTests.test_ask_id_repeats_until_valid) ... ok
test_ask_menu_choice_default_and_invalid (test_inputs.AskTests.test_ask_menu_choice_default_and_invalid) ... ok
test_ask_optional_empty_means_keep (test_inputs.AskTests.test_ask_optional_empty_means_keep) ... ok
test_empty_and_text_are_rejected (test_inputs.ParseIntTests.test_empty_and_text_are_rejected) ... ok
test_huge_number_is_rejected_without_crash (test_inputs.ParseIntTests.test_huge_number_is_rejected_without_crash) ... ok
test_id_limit (test_inputs.ParseIntTests.test_id_limit) ... ok
test_range_boundaries (test_inputs.ParseIntTests.test_range_boundaries) ... ok
test_valid_numbers (test_inputs.ParseIntTests.test_valid_numbers) ... ok
test_unknown_answer_is_rejected (test_inputs.YesNoTests.test_unknown_answer_is_rejected) ... ok
test_yes_and_no_answers (test_inputs.YesNoTests.test_yes_and_no_answers) ... ok
test_end_of_input_exits_gracefully (test_main.MenuTests.test_end_of_input_exits_gracefully) ... ok
test_error_messages_for_wrong_choices (test_main.MenuTests.test_error_messages_for_wrong_choices) ... ok
test_full_cycle_through_menu (test_main.MenuTests.test_full_cycle_through_menu) ... ok
test_menu_has_16_working_items_without_stubs (test_main.MenuTests.test_menu_has_16_working_items_without_stubs) ... ok
test_repeated_choice_returns_to_menu (test_main.MenuTests.test_repeated_choice_returns_to_menu) ... ok
test_wrong_choices_do_not_stop_program (test_main.MenuTests.test_wrong_choices_do_not_stop_program) ... ok
test_busy_operator_cannot_take_second_ticket (test_models.OperatorTests.test_busy_operator_cannot_take_second_ticket) ... ok
test_creation_sets_attributes (test_models.OperatorTests.test_creation_sets_attributes) ... ok
test_empty_operator_name_is_rejected (test_models.OperatorTests.test_empty_operator_name_is_rejected) ... ok
test_free_operator_cannot_release (test_models.OperatorTests.test_free_operator_cannot_release) ... ok
test_str_shows_state (test_models.OperatorTests.test_str_shows_state) ... ok
test_take_and_release (test_models.OperatorTests.test_take_and_release) ... ok
test_window_number_boundaries (test_models.OperatorTests.test_window_number_boundaries) ... ok
test_all_nine_transitions (test_models.TicketTests.test_all_nine_transitions) ... ok
test_creation_initial_state (test_models.TicketTests.test_creation_initial_state) ... ok
test_direct_status_assignment_follows_rules (test_models.TicketTests.test_direct_status_assignment_follows_rules) ... ok
test_final_state_has_no_transitions (test_models.TicketTests.test_final_state_has_no_transitions) ... ok
test_finish_changes_state (test_models.TicketTests.test_finish_changes_state) ... ok
test_finish_without_service_is_rejected (test_models.TicketTests.test_finish_without_service_is_rejected) ... ok
test_is_active_for_each_status (test_models.TicketTests.test_is_active_for_each_status) ... ok
test_repeated_finish_is_rejected (test_models.TicketTests.test_repeated_finish_is_rejected) ... ok
test_start_service_changes_state (test_models.TicketTests.test_start_service_changes_state) ... ok
test_start_service_twice_is_rejected (test_models.TicketTests.test_start_service_twice_is_rejected) ... ok
test_str_contains_number_status_visitor (test_models.TicketTests.test_str_contains_number_status_visitor) ... ok
test_unknown_status_is_rejected (test_models.TicketTests.test_unknown_status_is_rejected) ... ok
test_creation_sets_attributes (test_models.VisitorTests.test_creation_sets_attributes) ... ok
test_creation_trims_spaces (test_models.VisitorTests.test_creation_trims_spaces) ... ok
test_empty_name_is_rejected (test_models.VisitorTests.test_empty_name_is_rejected) ... ok
test_empty_purpose_is_rejected (test_models.VisitorTests.test_empty_purpose_is_rejected) ... ok
test_get_info_and_str (test_models.VisitorTests.test_get_info_and_str) ... ok
test_name_length_boundary (test_models.VisitorTests.test_name_length_boundary) ... ok
test_name_with_digits_is_rejected (test_models.VisitorTests.test_name_with_digits_is_rejected) ... ok
test_purpose_length_boundary (test_models.VisitorTests.test_purpose_length_boundary) ... ok
test_demo_data_created_through_normal_operations (test_search.SearchTests.test_demo_data_created_through_normal_operations) ... ok
test_demo_not_loaded_into_non_empty_system (test_search.SearchTests.test_demo_not_loaded_into_non_empty_system) ... ok
test_filter_by_status (test_search.SearchTests.test_filter_by_status) ... ok
test_invalid_parameters_are_rejected (test_search.SearchTests.test_invalid_parameters_are_rejected) ... ok
test_no_match_message_in_dialog (test_search.SearchTests.test_no_match_message_in_dialog) ... ok
test_no_matches_returns_empty_list (test_search.SearchTests.test_no_matches_returns_empty_list) ... ok
test_results_contain_only_matching_records (test_search.SearchTests.test_results_contain_only_matching_records) ... ok
test_search_and_filter_combined (test_search.SearchTests.test_search_and_filter_combined) ... ok
test_search_does_not_change_data (test_search.SearchTests.test_search_does_not_change_data) ... ok
test_search_in_single_field (test_search.SearchTests.test_search_in_single_field) ... ok
test_search_is_case_insensitive (test_search.SearchTests.test_search_is_case_insensitive) ... ok
test_sort_by_name_follows_ukrainian_alphabet (test_search.SearchTests.test_sort_by_name_follows_ukrainian_alphabet) ... ok
test_sort_descending_reverses_order (test_search.SearchTests.test_sort_descending_reverses_order) ... ok
test_add_operator_rejects_taken_window (test_services.CreationTests.test_add_operator_rejects_taken_window) ... ok
test_create_operator_stores_object (test_services.CreationTests.test_create_operator_stores_object) ... ok
test_failed_creation_leaves_no_gap_in_ids (test_services.CreationTests.test_failed_creation_leaves_no_gap_in_ids) ... ok
test_register_visitor_dialog_repeats_until_valid (test_services.CreationTests.test_register_visitor_dialog_repeats_until_valid) ... ok
test_visitor_ids_are_unique_and_sequential (test_services.CreationTests.test_visitor_ids_are_unique_and_sequential) ... ok
test_can_delete_visitor_without_tickets (test_services.DeleteVisitorTests.test_can_delete_visitor_without_tickets) ... ok
test_cannot_delete_visitor_in_queue (test_services.DeleteVisitorTests.test_cannot_delete_visitor_in_queue) ... ok
test_delete_after_finish_removes_visitor_and_finished_tickets (test_services.DeleteVisitorTests.test_delete_after_finish_removes_visitor_and_finished_tickets) ... ok
test_delete_cancelled_by_user_keeps_data (test_services.DeleteVisitorTests.test_delete_cancelled_by_user_keeps_data) ... ok
test_delete_dialog_blocked_for_served_visitor (test_services.DeleteVisitorTests.test_delete_dialog_blocked_for_served_visitor) ... ok
test_history_records_success_and_rejection (test_services.HistoryAndQueueViewTests.test_history_records_success_and_rejection) ... ok
test_show_queue_lists_serving_and_waiting (test_services.HistoryAndQueueViewTests.test_show_queue_lists_serving_and_waiting) ... ok
test_show_queue_when_empty (test_services.HistoryAndQueueViewTests.test_show_queue_when_empty) ... ok
test_statistics_match_actions (test_services.HistoryAndQueueViewTests.test_statistics_match_actions) ... ok
test_call_next_changes_ticket_operator_and_queue (test_services.QueueFlowTests.test_call_next_changes_ticket_operator_and_queue) ... ok
test_fifo_order_of_calls (test_services.QueueFlowTests.test_fifo_order_of_calls) — BR-1: першим обслуговують того, хто став у чергу раніше. ... ok
test_finish_frees_operator_and_closes_ticket (test_services.QueueFlowTests.test_finish_frees_operator_and_closes_ticket) ... ok
test_issue_ticket_dialog_message (test_services.QueueFlowTests.test_issue_ticket_dialog_message) ... ok
test_issue_ticket_puts_visitor_in_queue (test_services.QueueFlowTests.test_issue_ticket_puts_visitor_in_queue) ... ok
test_new_ticket_allowed_after_finish (test_services.QueueFlowTests.test_new_ticket_allowed_after_finish) ... ok
test_busy_operator_cannot_call_next (test_services.RejectedOperationTests.test_busy_operator_cannot_call_next) — BR-3: один відвідувач за раз. ... ok
test_call_with_empty_queue_is_rejected (test_services.RejectedOperationTests.test_call_with_empty_queue_is_rejected) ... ok
test_finish_without_service_is_rejected (test_services.RejectedOperationTests.test_finish_without_service_is_rejected) ... ok
test_repeated_finish_is_rejected (test_services.RejectedOperationTests.test_repeated_finish_is_rejected) — BR-4: повторне завершення заборонене. ... ok
test_second_active_ticket_is_rejected (test_services.RejectedOperationTests.test_second_active_ticket_is_rejected) — BR-4: один активний талон на відвідувача. ... ok
test_unknown_operator_cannot_call_or_finish (test_services.RejectedOperationTests.test_unknown_operator_cannot_call_or_finish) ... ok
test_unknown_visitor_gets_no_ticket (test_services.RejectedOperationTests.test_unknown_visitor_gets_no_ticket) ... ok

----------------------------------------------------------------------
Ran 83 tests in 0.032s

OK
```

| Показник | Значення |
|----------|----------|
| Виконано тестів | **83** |
| Пройдено | **83** |
| Не пройдено (failures) | 0 |
| Помилок виконання (errors) | 0 |
| Пропущено | 0 |
| Час | близько 0,03 с |

Скорочений запуск (`python -m unittest discover -s tests`) виконано повторно: `Ran 83 tests ... OK`.

## 5. Повторюваність і відсутність змін даних

- Кожен тест створює чисте сховище (`helpers.fresh_services()` перезавантажує модуль `services`), тому результат не залежить від порядку тестів і від попередніх запусків. Запуск виконано кілька разів поспіль, результат щоразу однаковий.
- Тести працюють лише в пам'яті процесу тестів: не створюють і не змінюють файли. Контрольні суми всіх файлів проєкту (крім кешу `__pycache__`) до й після запусків збігаються.
- Введення підставляється через `unittest.mock.patch("builtins.input")`, вивід перехоплюється, тож у терміналі тестів не з'являється інтерактивних запитів. Якщо функція запитала більше або менше значень, ніж передано, тест падає.
- Тести викликають справжні функції програми (`services`, `search`, `models`, `inputs`, `main`) і порівнюють точні значення та тексти, а не лише відсутність винятків.

## 6. Чи справді тести ловлять помилки

Щоб переконатися, що тести не проходять формально, у тимчасовій копії проєкту (оригінал не змінювався) по одному вносилися пошкодження в код і запускалися всі тести:

| Пошкодження | Результат запуску |
|-------------|-------------------|
| `queue.popleft()` замінено на `queue.pop()` (порушення FIFO) | FAILED, 7 тестів |
| Прибрано перевірку зайнятого оператора (BR-3) | FAILED, 2 помилки |
| Прибрано перевірку другого активного талона (BR-4) | FAILED, 2 тести |
| Дозволено будь-які переходи статусів | FAILED, 10 тестів |
| Межу довжини імені змінено з 50 на 60 | FAILED, 1 тест |
| Верхню межу вікна змінено з 99 на 100 | FAILED, 1 тест |
| Прибрано заборону видалення відвідувача з активним талоном | FAILED, 2 тести |
| Пошук зроблено чутливим до регістру | FAILED, 1 тест |

У всіх 8 випадках тести виявили пошкодження, отже вони перевіряють реальну поведінку.

## 7. Обмеження

- Тести не запускають `main.py` як окремий процес із терміналом: меню перевіряється викликом `main.main()` з підстановкою введення. Запуск окремим процесом перевірено вручну (`docs/manual-test-results.md`).
- Вимірювання відсотка покриття коду не виконувалося (пакет `coverage` не входить до вимог проєкту).
- Тести зв'язані з текстами повідомлень: зміна тексту повідомлення в програмі потребує оновлення відповідного тесту.
