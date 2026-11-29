"""Проверка и разбор данных, введённых пользователем в поля формы."""

import math
import re

from finance_calc.exceptions import ValidationError

# Верхняя граница сумм: защищает от переполнения и нереалистичных данных.
MAX_AMOUNT = 1_000_000_000_000
MAX_RATE = 100.0
MAX_TERM_MONTHS = 600  # 50 лет

UNIT_MONTHS = "мес."
UNIT_YEARS = "лет"

_SIZE_RE = re.compile(r"^\s*(\d+)\s*[xXхХ×*]\s*(\d+)\s*$")


def parse_number(text, field, minimum=None, maximum=None,
                 allow_zero=True):
    """Преобразует строку из поля ввода в число.

    Допускаются пробелы-разделители тысяч и запятая как десятичный знак:
    «1 000 000,50» -> 1000000.5.

    >>> parse_number("1 500,5", "Сумма")
    1500.5
    >>> parse_number("abc", "Сумма")
    Traceback (most recent call last):
    ...
    finance_calc.exceptions.ValidationError: Поле «Сумма» должно быть числом
    """
    cleaned = str(text).strip().replace(" ", "").replace(" ", "")
    cleaned = cleaned.replace(",", ".")
    if not cleaned:
        raise ValidationError(f"Поле «{field}» не заполнено")
    try:
        value = float(cleaned)
    except ValueError:
        raise ValidationError(
            f"Поле «{field}» должно быть числом") from None
    if not math.isfinite(value):
        raise ValidationError(f"Поле «{field}» должно быть числом")
    if value == 0 and not allow_zero:
        raise ValidationError(f"Поле «{field}» должно быть больше нуля")
    if minimum is not None and value < minimum:
        raise ValidationError(
            f"Поле «{field}» не может быть меньше {minimum:g}")
    if maximum is not None and value > maximum:
        raise ValidationError(
            f"Поле «{field}» не может быть больше {maximum:g}")
    return value


def parse_amount(text, field, allow_zero=False):
    """Денежная сумма: больше нуля (или не меньше нуля) и не огромная."""
    return parse_number(text, field, minimum=0, maximum=MAX_AMOUNT,
                        allow_zero=allow_zero)


def parse_rate(text, field="Годовая ставка"):
    """Годовая процентная ставка от 0 до 100 %."""
    return parse_number(text, field, minimum=0, maximum=MAX_RATE)


def parse_term_months(text, unit, field="Срок"):
    """Срок в месяцах. Единица измерения: «мес.» или «лет».

    >>> parse_term_months("2", "лет")
    24
    >>> parse_term_months("18", "мес.")
    18
    """
    value = parse_number(text, field, minimum=1, allow_zero=False)
    if value != int(value):
        raise ValidationError(f"Поле «{field}» должно быть целым числом")
    months = int(value) * (12 if unit == UNIT_YEARS else 1)
    if months > MAX_TERM_MONTHS:
        raise ValidationError(
            f"Срок не может превышать {MAX_TERM_MONTHS // 12} лет")
    return months


def parse_window_size(text, min_size, max_size):
    """Разбирает размер окна вида «1000x700» и проверяет границы.

    >>> parse_window_size("1000 x 700", (700, 520), (1920, 1080))
    (1000, 700)
    """
    match = _SIZE_RE.match(str(text))
    if not match:
        raise ValidationError(
            "Размер окна нужно указать в формате ШИРИНАxВЫСОТА, "
            "например 1000x700")
    width, height = int(match.group(1)), int(match.group(2))
    if width < min_size[0] or height < min_size[1]:
        raise ValidationError(
            f"Минимальный размер окна — {min_size[0]}x{min_size[1]}")
    if width > max_size[0] or height > max_size[1]:
        raise ValidationError(
            f"Размер окна не должен превышать размер экрана "
            f"({max_size[0]}x{max_size[1]})")
    return width, height
