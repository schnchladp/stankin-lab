"""Запись таблиц и истории расчётов в CSV-файлы."""

import csv

from finance_calc.exceptions import ExportError
from finance_calc.formatting import format_plain


def loan_rows(result):
    """Заголовок и строки графика платежей для CSV."""
    header = ["Месяц", "Платёж", "Основной долг", "Проценты", "Остаток"]
    rows = [
        [row.month, format_plain(row.payment), format_plain(row.principal),
         format_plain(row.interest), format_plain(row.balance)]
        for row in result.schedule
    ]
    return header, rows


def deposit_rows(result):
    """Заголовок и строки графика вклада (или накопления) для CSV."""
    header = ["Месяц", "Проценты за месяц", "Пополнение", "Баланс"]
    rows = [
        [row.month, format_plain(row.interest),
         format_plain(row.contribution), format_plain(row.balance)]
        for row in result.schedule
    ]
    return header, rows


def write_csv(path, header, rows):
    """Сохраняет таблицу в CSV (разделитель «;», кодировка для Excel).

    Любая ошибка файловой системы превращается в ExportError.
    """
    try:
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file, delimiter=";")
            writer.writerow(header)
            writer.writerows(rows)
    except OSError as error:
        raise ExportError(
            f"Не удалось сохранить файл «{path}»: {error.strerror}"
        ) from error
