"""Форматирование чисел для отображения и записи в файл."""


def format_money(value):
    """Денежная сумма с пробелами между разрядами и запятой.

    >>> format_money(1234567.8)
    '1 234 567,80'
    """
    return f"{value:,.2f}".replace(",", " ").replace(".", ",")


def format_percent(value):
    """Процент с двумя знаками после запятой.

    >>> format_percent(12.5)
    '12,50 %'
    """
    return f"{value:.2f}".replace(".", ",") + " %"


def format_plain(value):
    """Число без разделителей разрядов (для CSV): 1234,50."""
    return f"{value:.2f}".replace(".", ",")
