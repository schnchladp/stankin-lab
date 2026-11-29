"""Тесты экспорта в CSV, журнала расчётов и форматирования."""

import csv
from datetime import datetime

import pytest

from finance_calc.calculations import (
    calculate_deposit,
    calculate_loan,
)
from finance_calc.exceptions import ExportError
from finance_calc.export import deposit_rows, loan_rows, write_csv
from finance_calc.formatting import (
    format_money,
    format_percent,
    format_plain,
)
from finance_calc.history import History


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as file:
        return list(csv.reader(file, delimiter=";"))


# ----------------------------------------------------------- форматирование
@pytest.mark.parametrize("value, expected", [
    (0, "0,00"),
    (5, "5,00"),
    (1234567.8, "1 234 567,80"),
    (999.999, "1 000,00"),
    (-1500.5, "-1 500,50"),
])
def test_format_money(value, expected):
    assert format_money(value) == expected


def test_format_percent_and_plain():
    assert format_percent(12.5) == "12,50 %"
    assert format_plain(1234.5) == "1234,50"


# --------------------------------------------------------------------- CSV
def test_write_csv_roundtrip(tmp_path):
    path = tmp_path / "table.csv"
    write_csv(path, ["A", "B"], [[1, "x;y"], [2, "тест"]])
    assert read_csv(path) == [["A", "B"], ["1", "x;y"], ["2", "тест"]]


def test_write_csv_error_is_wrapped(tmp_path):
    missing_dir = tmp_path / "нет_такой_папки" / "file.csv"
    with pytest.raises(ExportError, match="Не удалось сохранить"):
        write_csv(missing_dir, ["A"], [[1]])


def test_loan_rows_for_csv(tmp_path):
    result = calculate_loan(120_000, 0, 12)
    header, rows = loan_rows(result)
    assert header[0] == "Месяц" and len(header) == 5
    assert len(rows) == 12
    assert rows[0] == [1, "10000,00", "10000,00", "0,00", "110000,00"]
    path = tmp_path / "loan.csv"
    write_csv(path, header, rows)
    assert read_csv(path)[-1][-1] == "0,00"


def test_deposit_rows_for_csv():
    result = calculate_deposit(1000, 0, 3, monthly_contribution=100)
    header, rows = deposit_rows(result)
    assert len(header) == 4 and len(rows) == 3
    assert rows[-1] == [3, "0,00", "100,00", "1300,00"]


# ----------------------------------------------------------------- журнал
def test_history_add_and_entries():
    history = History()
    assert len(history) == 0
    entry = history.add("Кредит", "100 ₽", "итог",
                        moment=datetime(2026, 11, 24, 10, 5, 3))
    assert entry.time == "24.11.2026 10:05:03"
    assert len(history) == 1
    assert history.entries == [entry]


def test_history_entries_is_a_copy():
    history = History()
    history.add("Вклад", "a", "b")
    history.entries.clear()
    assert len(history) == 1


def test_history_clear():
    history = History()
    history.add("Вклад", "a", "b")
    history.clear()
    assert len(history) == 0


def test_history_save_csv(tmp_path):
    history = History()
    history.add("Кредит", "параметры", "результат",
                moment=datetime(2026, 1, 2, 3, 4, 5))
    path = tmp_path / "history.csv"
    history.save_csv(path)
    assert read_csv(path) == [
        History.HEADER,
        ["02.01.2026 03:04:05", "Кредит", "параметры", "результат"],
    ]
