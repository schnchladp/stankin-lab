"""Журнал выполненных расчётов."""

from dataclasses import dataclass
from datetime import datetime

from finance_calc.export import write_csv


@dataclass(frozen=True)
class HistoryEntry:
    """Одна запись журнала."""

    time: str
    kind: str
    parameters: str
    result: str


class History:
    """Список расчётов текущего сеанса."""

    HEADER = ["Время", "Калькулятор", "Параметры", "Результат"]

    def __init__(self):
        self._entries = []

    def add(self, kind, parameters, result, moment=None):
        """Добавляет запись и возвращает её."""
        moment = moment or datetime.now()
        entry = HistoryEntry(moment.strftime("%d.%m.%Y %H:%M:%S"), kind,
                             parameters, result)
        self._entries.append(entry)
        return entry

    def clear(self):
        """Удаляет все записи."""
        self._entries.clear()

    @property
    def entries(self):
        """Копия списка записей (внешний код не меняет журнал)."""
        return list(self._entries)

    def __len__(self):
        return len(self._entries)

    def save_csv(self, path):
        """Сохраняет журнал в CSV-файл."""
        rows = [[e.time, e.kind, e.parameters, e.result]
                for e in self._entries]
        write_csv(path, self.HEADER, rows)
