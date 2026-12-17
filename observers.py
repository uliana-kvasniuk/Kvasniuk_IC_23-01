"""Патерн Observer (Спостерігач) для подій системи черги.

Операції (видача талона, виклик наступного, завершення обслуговування) не знають,
хто саме реагує на їхній результат: вони лише публікують подію в EventBus.
Реакції — журнал історії, табло викликів, статистика — підписуються окремо,
тому нову реакцію можна додати, не змінюючи жодної операції.

Учасники патерна:
    EventBus (Subject)         — зберігає підписників і розсилає їм події;
    OperationEvent             — подія з даними про операцію;
    HistoryObserver,
    CallBoardObserver,
    StatisticsObserver         — конкретні спостерігачі з методом update(event).
"""

import sys
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime

ACTION_ISSUE = "видача талона"
ACTION_CALL = "виклик наступного"
ACTION_FINISH = "завершення обслуговування"


@dataclass(frozen=True)
class OperationEvent:
    """Подія: результат однієї операції (успішної або відхиленої)."""

    action: str
    success: bool
    ticket_id: int | None = None
    visitor_id: int | None = None
    operator_id: int | None = None
    reason: str = ""                        # причина відмови (для відхилених)
    visitor_name: str | None = None         # для табло
    window_number: int | None = None        # для табло
    duration_seconds: float | None = None   # для статистики (завершення)
    time: datetime = field(default_factory=datetime.now)


class EventBus:
    """Subject: підписує спостерігачів і сповіщає їх про події."""

    def __init__(self):
        self._observers = []

    def subscribe(self, observer):
        """Підписує спостерігача (має мати метод update(event)); повторна підписка ігнорується."""
        if not callable(getattr(observer, "update", None)):
            raise TypeError("Спостерігач повинен мати метод update(event)")
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer):
        """Відписує спостерігача; відсутній підписник ігнорується."""
        if observer in self._observers:
            self._observers.remove(observer)

    def publish(self, event):
        """Передає подію всім підписникам.

        Несправність одного спостерігача не зупиняє бізнес-операцію і не заважає
        іншим спостерігачам: про неї виводиться попередження.
        """
        for observer in list(self._observers):
            try:
                observer.update(event)
            except Exception as error:
                print(f"Попередження: {type(observer).__name__} не обробив подію "
                      f"«{event.action}»: {error}", file=sys.stderr)


class HistoryObserver:
    """Зберігає журнал усіх операцій (успішних і відхилених) у порядку виконання."""

    def __init__(self):
        self.records = []

    def update(self, event):
        self.records.append({
            "number": len(self.records) + 1,
            "time": event.time,
            "action": event.action,
            "success": event.success,
            "ticket_id": event.ticket_id,
            "visitor_id": event.visitor_id,
            "operator_id": event.operator_id,
            "reason": event.reason,
        })


class CallBoardObserver:
    """Табло викликів: пам'ятає кілька останніх успішних викликів."""

    def __init__(self, max_items=5):
        self.calls = deque(maxlen=max_items)

    def update(self, event):
        if event.action == ACTION_CALL and event.success:
            self.calls.append({
                "ticket_id": event.ticket_id,
                "visitor_name": event.visitor_name,
                "window_number": event.window_number,
                "time": event.time,
            })


class StatisticsObserver:
    """Лічильники роботи системи й середня тривалість обслуговування."""

    def __init__(self):
        self.issued = 0
        self.called = 0
        self.finished = 0
        self.rejected = 0
        self.total_service_seconds = 0.0

    def update(self, event):
        if not event.success:
            self.rejected += 1
        elif event.action == ACTION_ISSUE:
            self.issued += 1
        elif event.action == ACTION_CALL:
            self.called += 1
        elif event.action == ACTION_FINISH:
            self.finished += 1
            self.total_service_seconds += event.duration_seconds or 0.0

    @property
    def average_service_seconds(self):
        """Середня тривалість обслуговування (секунди) або None, якщо ще нікого не завершено."""
        return self.total_service_seconds / self.finished if self.finished else None
