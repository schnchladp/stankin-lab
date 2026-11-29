"""Тесты расчётов: кредит, вклад, накопление до цели."""

import pytest

from finance_calc.calculations import (
    Capitalization,
    LoanType,
    annuity_payment,
    calculate_deposit,
    calculate_goal,
    calculate_loan,
    required_contribution,
)
from finance_calc.exceptions import ValidationError


# ---------------------------------------------------------------- кредит
def test_annuity_payment_known_value():
    # Эталон по формуле аннуитета: 1 000 000 ₽, 12 % годовых, 12 месяцев.
    assert annuity_payment(1_000_000, 12, 12) == 88848.79


def test_annuity_payment_zero_rate_is_equal_split():
    assert annuity_payment(120_000, 0, 12) == 10_000.0


def test_annuity_loan_summary():
    result = calculate_loan(1_000_000, 12, 12, LoanType.ANNUITY)
    assert result.first_payment == 88848.79
    assert len(result.schedule) == 12
    assert result.schedule[-1].balance == 0
    assert result.total_paid == pytest.approx(1_066_185.45, abs=0.01)
    assert result.overpayment == pytest.approx(66_185.45, abs=0.01)


def test_annuity_last_payment_differs_only_by_kopecks():
    result = calculate_loan(1_000_000, 12, 12)
    assert abs(result.last_payment - result.first_payment) < 0.1


def test_differentiated_loan_known_values():
    result = calculate_loan(120_000, 12, 12, LoanType.DIFFERENTIATED)
    # основной долг 10 000 в месяц, проценты за 1-й месяц 1 200
    assert result.first_payment == 11_200.0
    assert result.schedule[0].principal == 10_000.0
    assert result.schedule[0].interest == 1_200.0
    # последний платёж: 10 000 + 1 % от остатка 10 000
    assert result.last_payment == 10_100.0
    assert result.overpayment == 7_800.0


def test_differentiated_payments_decrease():
    result = calculate_loan(500_000, 10, 24, LoanType.DIFFERENTIATED)
    payments = [row.payment for row in result.schedule]
    assert payments == sorted(payments, reverse=True)


@pytest.mark.parametrize("loan_type", list(LoanType))
@pytest.mark.parametrize("amount, rate, months", [
    (1_000_000, 12, 12),
    (333_333.33, 7.5, 37),
    (50_000, 0, 7),
    (10_000_000, 25, 360),
    (1000, 1, 1),
])
def test_loan_schedule_is_consistent(loan_type, amount, rate, months):
    result = calculate_loan(amount, rate, months, loan_type)
    schedule = result.schedule
    assert len(schedule) == months
    assert schedule[-1].balance == 0
    # сумма основного долга равна сумме кредита
    assert sum(row.principal for row in schedule) == pytest.approx(
        amount, abs=0.01)
    # платёж = основной долг + проценты, остаток не растёт
    previous = amount
    for row in schedule:
        assert row.payment == pytest.approx(row.principal + row.interest,
                                            abs=0.01)
        assert row.balance <= previous
        previous = row.balance
    assert result.overpayment >= 0


def test_loan_with_zero_rate_has_no_overpayment():
    result = calculate_loan(60_000, 0, 6)
    assert result.overpayment == 0
    assert result.first_payment == 10_000.0


def test_one_month_loan():
    result = calculate_loan(10_000, 12, 1)
    assert result.first_payment == 10_100.0
    assert len(result.schedule) == 1


@pytest.mark.parametrize("amount, rate, months", [
    (0, 12, 12),
    (-1, 12, 12),
    (1000, -1, 12),
    (1000, 101, 12),
    (1000, 12, 0),
    (1000, 12, 601),
    (1000, 12, 1.5),
    (10 ** 13, 12, 12),
])
def test_loan_rejects_invalid_input(amount, rate, months):
    with pytest.raises(ValidationError):
        calculate_loan(amount, rate, months)


# ----------------------------------------------------------------- вклад
def test_deposit_monthly_capitalization_known_value():
    # 100 000 ₽ под 10 % годовых на год с ежемесячной капитализацией:
    # 100000 * (1 + 0.10 / 12) ** 12 = 110471.31
    result = calculate_deposit(100_000, 10, 12, Capitalization.MONTHLY)
    assert result.final_amount == pytest.approx(110_471.31, abs=0.01)
    assert result.income == pytest.approx(10_471.31, abs=0.01)


def test_deposit_without_capitalization_is_simple_interest():
    result = calculate_deposit(100_000, 10, 12, Capitalization.NONE)
    assert result.final_amount == pytest.approx(110_000.0, abs=0.01)


def test_deposit_yearly_capitalization_for_two_years():
    result = calculate_deposit(100_000, 10, 24, Capitalization.YEARLY)
    assert result.final_amount == pytest.approx(121_000.0, abs=0.01)


def test_deposit_quarterly_capitalization_for_year():
    result = calculate_deposit(100_000, 8, 12, Capitalization.QUARTERLY)
    expected = 100_000 * (1 + 0.08 / 4) ** 4
    assert result.final_amount == pytest.approx(expected, abs=0.02)


def test_more_frequent_capitalization_gives_more_money():
    amounts = [
        calculate_deposit(100_000, 10, 24, cap).final_amount
        for cap in (Capitalization.NONE, Capitalization.YEARLY,
                    Capitalization.QUARTERLY, Capitalization.MONTHLY)
    ]
    assert amounts == sorted(amounts)


def test_deposit_with_contributions_zero_rate():
    result = calculate_deposit(1000, 0, 10, Capitalization.MONTHLY, 500)
    assert result.final_amount == 6000
    assert result.total_invested == 6000
    assert result.income == 0


def test_deposit_with_contributions_matches_formula():
    # будущая стоимость: P(1+r)^n + C((1+r)^n - 1)/r, взнос в конце месяца
    rate, months = 0.12 / 12, 24
    expected = (50_000 * (1 + rate) ** months
                + 3_000 * ((1 + rate) ** months - 1) / rate)
    result = calculate_deposit(50_000, 12, months, Capitalization.MONTHLY,
                               3_000)
    assert result.final_amount == pytest.approx(expected, abs=0.05)
    assert result.total_invested == 50_000 + 3_000 * months


def test_deposit_schedule_grows_and_has_all_months():
    result = calculate_deposit(10_000, 5, 36, Capitalization.MONTHLY, 100)
    balances = [row.balance for row in result.schedule]
    assert [row.month for row in result.schedule] == list(range(1, 37))
    assert balances == sorted(balances)


def test_deposit_zero_start_requires_contribution():
    with pytest.raises(ValidationError):
        calculate_deposit(0, 5, 12)
    result = calculate_deposit(0, 5, 12, Capitalization.MONTHLY, 1000)
    assert result.final_amount > 12_000


@pytest.mark.parametrize("amount, rate, months, contribution", [
    (-1, 5, 12, 0),
    (1000, -5, 12, 0),
    (1000, 5, 0, 0),
    (1000, 5, 12, -10),
    (1000, 500, 12, 0),
])
def test_deposit_rejects_invalid_input(amount, rate, months, contribution):
    with pytest.raises(ValidationError):
        calculate_deposit(amount, rate, months,
                          monthly_contribution=contribution)


def test_capitalization_periods():
    assert Capitalization.NONE.period_months is None
    assert Capitalization.MONTHLY.period_months == 1
    assert Capitalization.QUARTERLY.period_months == 3
    assert Capitalization.YEARLY.period_months == 12


# ------------------------------------------------------------------ цель
def test_required_contribution_zero_rate():
    assert required_contribution(120_000, 0, 0, 12) == 10_000.0
    assert required_contribution(120_000, 20_000, 0, 10) == 10_000.0


def test_required_contribution_reaches_goal():
    result = calculate_goal(1_000_000, 100_000, 8, 60)
    assert result.final_amount >= 1_000_000
    # взнос округляется вверх лишь до копейки: перебор незначителен
    assert result.final_amount - 1_000_000 < 1
    assert result.monthly_contribution == pytest.approx(11_582.09, abs=0.02)


def test_goal_without_start_capital():
    result = calculate_goal(500_000, 0, 6, 36)
    assert result.final_amount >= 500_000
    assert result.total_invested == pytest.approx(
        result.monthly_contribution * 36, abs=0.01)
    assert result.income > 0


def test_goal_already_reached_needs_no_contribution():
    result = calculate_goal(100, 1_000, 8, 60)
    assert result.monthly_contribution == 0
    assert result.final_amount >= 100


def test_higher_rate_means_smaller_contribution():
    low = required_contribution(1_000_000, 0, 2, 60)
    high = required_contribution(1_000_000, 0, 12, 60)
    assert high < low


@pytest.mark.parametrize("goal, start, rate, months", [
    (0, 0, 5, 12),
    (1000, -1, 5, 12),
    (1000, 0, -5, 12),
    (1000, 0, 5, 0),
])
def test_goal_rejects_invalid_input(goal, start, rate, months):
    with pytest.raises(ValidationError):
        calculate_goal(goal, start, rate, months)
