"""Тесты разбора и проверки данных, введённых пользователем."""

import pytest

from finance_calc.exceptions import (
    CalculationError,
    ExportError,
    FinanceError,
    ValidationError,
)
from finance_calc.validation import (
    parse_amount,
    parse_number,
    parse_rate,
    parse_term_months,
    parse_window_size,
)


@pytest.mark.parametrize("text, expected", [
    ("100", 100.0),
    ("  42  ", 42.0),
    ("1 000 000", 1_000_000.0),
    ("1 000", 1000.0),
    ("12,5", 12.5),
    ("12.5", 12.5),
    ("-3", -3.0),
    ("0", 0.0),
    ("1e3", 1000.0),
])
def test_parse_number_accepts(text, expected):
    assert parse_number(text, "Поле") == expected


@pytest.mark.parametrize("text", [
    "", "   ", "abc", "12abc", "1,2,3", "--5", "nan", "inf", "-inf", "5 %",
])
def test_parse_number_rejects(text):
    with pytest.raises(ValidationError):
        parse_number(text, "Поле")


def test_parse_number_message_contains_field_name():
    with pytest.raises(ValidationError, match="Сумма кредита"):
        parse_number("abc", "Сумма кредита")


def test_parse_number_zero_not_allowed():
    with pytest.raises(ValidationError, match="больше нуля"):
        parse_number("0", "Поле", allow_zero=False)


def test_parse_number_range():
    assert parse_number("5", "Поле", minimum=1, maximum=10) == 5
    with pytest.raises(ValidationError):
        parse_number("0", "Поле", minimum=1)
    with pytest.raises(ValidationError):
        parse_number("11", "Поле", maximum=10)


def test_parse_amount():
    assert parse_amount("1 500,50", "Сумма") == 1500.5
    with pytest.raises(ValidationError):
        parse_amount("0", "Сумма")
    assert parse_amount("0", "Сумма", allow_zero=True) == 0
    with pytest.raises(ValidationError):
        parse_amount("-1", "Сумма")
    with pytest.raises(ValidationError):
        parse_amount("1e15", "Сумма")


def test_parse_rate():
    assert parse_rate("0") == 0
    assert parse_rate("100") == 100
    assert parse_rate("7,5") == 7.5
    for bad in ("-0,1", "100,1", "x"):
        with pytest.raises(ValidationError):
            parse_rate(bad)


def test_parse_term_months():
    assert parse_term_months("12", "мес.") == 12
    assert parse_term_months("2", "лет") == 24
    assert parse_term_months("50", "лет") == 600


@pytest.mark.parametrize("text, unit", [
    ("0", "мес."),
    ("-5", "мес."),
    ("1,5", "мес."),
    ("abc", "лет"),
    ("", "мес."),
    ("601", "мес."),
    ("51", "лет"),
])
def test_parse_term_months_rejects(text, unit):
    with pytest.raises(ValidationError):
        parse_term_months(text, unit)


LIMITS = ((700, 520), (1920, 1080))


@pytest.mark.parametrize("text, expected", [
    ("1000x700", (1000, 700)),
    (" 800 x 600 ", (800, 600)),
    ("1000X700", (1000, 700)),
    ("1000х700", (1000, 700)),     # русская «х»
    ("1000×700", (1000, 700)),
    ("700x520", (700, 520)),
    ("1920x1080", (1920, 1080)),
])
def test_parse_window_size_ok(text, expected):
    assert parse_window_size(text, *LIMITS) == expected


@pytest.mark.parametrize("text", [
    "", "abc", "1000", "1000x", "x700", "1000x700x1", "-1000x700",
    "699x600", "800x519", "1921x800", "800x1081",
])
def test_parse_window_size_rejects(text):
    with pytest.raises(ValidationError):
        parse_window_size(text, *LIMITS)


def test_exception_hierarchy():
    for error in (ValidationError, CalculationError, ExportError):
        assert issubclass(error, FinanceError)
