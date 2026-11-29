"""Финансовые расчёты: кредит, вклад, накопление до цели.

Модуль не зависит от интерфейса, поэтому его можно тестировать отдельно.
Денежные значения округляются до копеек.
"""

import math
from dataclasses import dataclass
from enum import Enum

from finance_calc.exceptions import CalculationError, ValidationError
from finance_calc.validation import MAX_AMOUNT, MAX_RATE, MAX_TERM_MONTHS


class LoanType(Enum):
    """Тип платежей по кредиту (значение — подпись в интерфейсе)."""

    ANNUITY = "Аннуитетные"
    DIFFERENTIATED = "Дифференцированные"


class Capitalization(Enum):
    """Порядок капитализации процентов по вкладу."""

    NONE = "Без капитализации"
    MONTHLY = "Ежемесячно"
    QUARTERLY = "Ежеквартально"
    YEARLY = "Ежегодно"

    @property
    def period_months(self):
        """Через сколько месяцев проценты добавляются к сумме вклада.

        Для «без капитализации» возвращает None: проценты выплачиваются
        один раз, в конце срока.
        """
        return {
            Capitalization.NONE: None,
            Capitalization.MONTHLY: 1,
            Capitalization.QUARTERLY: 3,
            Capitalization.YEARLY: 12,
        }[self]


@dataclass(frozen=True)
class LoanRow:
    """Строка графика платежей по кредиту."""

    month: int
    payment: float
    principal: float
    interest: float
    balance: float


@dataclass(frozen=True)
class LoanResult:
    """Итог расчёта кредита."""

    loan_type: LoanType
    amount: float
    annual_rate: float
    months: int
    first_payment: float
    last_payment: float
    total_paid: float
    overpayment: float
    schedule: list


@dataclass(frozen=True)
class DepositRow:
    """Строка графика роста вклада."""

    month: int
    interest: float
    contribution: float
    balance: float


@dataclass(frozen=True)
class DepositResult:
    """Итог расчёта вклада."""

    amount: float
    annual_rate: float
    months: int
    capitalization: Capitalization
    monthly_contribution: float
    final_amount: float
    total_invested: float
    income: float
    schedule: list


@dataclass(frozen=True)
class GoalResult:
    """Итог расчёта накоплений до цели."""

    goal: float
    start_amount: float
    annual_rate: float
    months: int
    monthly_contribution: float
    total_invested: float
    final_amount: float
    income: float
    schedule: list


def _check_common(amount, annual_rate, months, allow_zero_amount=False):
    """Общая проверка параметров, чтобы расчёты были безопасны."""
    if amount < 0 or (amount == 0 and not allow_zero_amount):
        raise ValidationError("Сумма должна быть больше нуля")
    if amount > MAX_AMOUNT:
        raise ValidationError("Сумма слишком велика")
    if not 0 <= annual_rate <= MAX_RATE:
        raise ValidationError("Ставка должна быть от 0 до 100 %")
    if not isinstance(months, int) or not 1 <= months <= MAX_TERM_MONTHS:
        raise ValidationError(
            f"Срок должен быть целым числом месяцев от 1 до "
            f"{MAX_TERM_MONTHS}")


def annuity_payment(amount, annual_rate, months):
    """Размер аннуитетного (равного) ежемесячного платежа.

    >>> annuity_payment(120000, 0, 12)
    10000.0
    >>> annuity_payment(1000000, 12, 12)
    88848.79
    """
    _check_common(amount, annual_rate, months)
    monthly_rate = annual_rate / 12 / 100
    if monthly_rate == 0:
        return round(amount / months, 2)
    factor = (1 + monthly_rate) ** -months
    return round(amount * monthly_rate / (1 - factor), 2)


def calculate_loan(amount, annual_rate, months,
                   loan_type=LoanType.ANNUITY):
    """Рассчитывает кредит и строит график платежей.

    Последний платёж корректируется так, чтобы остаток долга стал
    ровно нулём (копейки от округления не теряются).
    """
    _check_common(amount, annual_rate, months)
    monthly_rate = annual_rate / 12 / 100
    regular = annuity_payment(amount, annual_rate, months)
    equal_principal = round(amount / months, 2)

    balance = round(amount, 2)
    schedule = []
    for month in range(1, months + 1):
        interest = round(balance * monthly_rate, 2)
        if loan_type is LoanType.ANNUITY:
            principal = round(regular - interest, 2)
        else:
            principal = equal_principal
        if month == months or principal > balance:
            principal = balance
        payment = round(principal + interest, 2)
        balance = round(balance - principal, 2)
        schedule.append(LoanRow(month, payment, principal, interest,
                                balance))

    total_paid = round(sum(row.payment for row in schedule), 2)
    if total_paid < amount:
        raise CalculationError("Ошибка расчёта: выплаты меньше суммы долга")
    return LoanResult(
        loan_type=loan_type,
        amount=amount,
        annual_rate=annual_rate,
        months=months,
        first_payment=schedule[0].payment,
        last_payment=schedule[-1].payment,
        total_paid=total_paid,
        overpayment=round(total_paid - amount, 2),
        schedule=schedule,
    )


def calculate_deposit(amount, annual_rate, months,
                      capitalization=Capitalization.MONTHLY,
                      monthly_contribution=0.0):
    """Рассчитывает вклад с капитализацией и ежемесячным пополнением.

    Правила модели:
    * проценты за месяц начисляются на текущую сумму вклада;
    * при капитализации начисленные проценты добавляются к сумме
      в конце соответствующего периода, иначе выплачиваются в конце срока;
    * пополнение вносится в конце каждого месяца.
    """
    if monthly_contribution < 0:
        raise ValidationError("Пополнение не может быть отрицательным")
    if monthly_contribution > MAX_AMOUNT:
        raise ValidationError("Сумма пополнения слишком велика")
    # Нулевая начальная сумма допустима, только если есть пополнения.
    _check_common(amount, annual_rate, months,
                  allow_zero_amount=monthly_contribution > 0)

    monthly_rate = annual_rate / 12 / 100
    period = capitalization.period_months
    body = float(amount)    # сумма, на которую начисляются проценты
    pending = 0.0           # начисленные, но ещё не капитализированные
    schedule = []
    for month in range(1, months + 1):
        interest = body * monthly_rate
        pending += interest
        if period is not None and month % period == 0:
            body += pending
            pending = 0.0
        body += monthly_contribution
        schedule.append(DepositRow(
            month=month,
            interest=round(interest, 2),
            contribution=round(monthly_contribution, 2),
            balance=round(body + pending, 2),
        ))

    final_amount = schedule[-1].balance
    total_invested = round(float(amount) + monthly_contribution * months,
                           2)
    return DepositResult(
        amount=amount,
        annual_rate=annual_rate,
        months=months,
        capitalization=capitalization,
        monthly_contribution=monthly_contribution,
        final_amount=final_amount,
        total_invested=total_invested,
        income=round(final_amount - total_invested, 2),
        schedule=schedule,
    )


def required_contribution(goal, start_amount, annual_rate, months):
    """Ежемесячный взнос, чтобы за срок накопить цель.

    Проценты капитализируются ежемесячно, взнос вносится в конце месяца.
    Результат округляется вверх до копеек, чтобы цель была достигнута.
    Если цель достигается и без взносов, возвращает 0.

    >>> required_contribution(120000, 0, 0, 12)
    10000.0
    """
    _check_common(goal, annual_rate, months)
    _check_common(start_amount, annual_rate, months,
                  allow_zero_amount=True)
    monthly_rate = annual_rate / 12 / 100
    if monthly_rate == 0:
        needed = (goal - start_amount) / months
    else:
        growth = (1 + monthly_rate) ** months
        needed = (goal - start_amount * growth) * monthly_rate / (growth - 1)
    if needed <= 0:
        return 0.0
    return math.ceil(round(needed * 100, 6)) / 100


def calculate_goal(goal, start_amount, annual_rate, months):
    """Сколько откладывать каждый месяц, чтобы накопить нужную сумму."""
    contribution = required_contribution(goal, start_amount, annual_rate,
                                         months)
    if start_amount == 0 and contribution == 0:
        raise CalculationError("Цель и срок заданы так, что взносы не нужны")
    deposit = calculate_deposit(start_amount, annual_rate, months,
                                Capitalization.MONTHLY, contribution)
    return GoalResult(
        goal=goal,
        start_amount=start_amount,
        annual_rate=annual_rate,
        months=months,
        monthly_contribution=contribution,
        total_invested=deposit.total_invested,
        final_amount=deposit.final_amount,
        income=deposit.income,
        schedule=deposit.schedule,
    )
