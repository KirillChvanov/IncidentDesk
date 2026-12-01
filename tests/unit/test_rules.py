from datetime import date, timedelta

import pytest

from app.errors import AppError
from app.incidents import DecisionIn, check_reg_date, set_decision, to_incident, today
from app.stats import count_incidents

# Строка в том виде, в каком её возвращает запрос к БД
ROW = {
    "id": 1,
    "reg_number": "2026-000001",
    "reg_date": date(2026, 1, 15),
    "type": "кража",
    "summary": "Кража велосипеда",
    "kind": None,
    "decision_date": None,
    "case_number": None,
    "authority": None,
}


def assert_rejected(function, *args):
    with pytest.raises(AppError) as error:
        function(*args)
    assert error.value.status == 422


def test_reg_date_today_allowed():
    check_reg_date(today())


def test_reg_date_tomorrow_rejected():
    assert_rejected(check_reg_date, today() + timedelta(days=1))


def test_status_without_decision():
    incident = to_incident(ROW)
    assert incident.status == "на рассмотрении"
    assert incident.decision is None


def test_status_with_decision():
    row = ROW | {"kind": "отказано в возбуждении дела", "decision_date": date(2026, 1, 20)}
    incident = to_incident(row)
    assert incident.status == "отказано в возбуждении дела"
    assert incident.decision.decision_date == date(2026, 1, 20)


# Следующие проверки срабатывают до обращения к БД, поэтому она не нужна
def test_criminal_case_requires_number():
    data = DecisionIn(kind="возбуждено уголовное дело", decision_date=date(2026, 1, 20))
    assert_rejected(set_decision, 1, data)


def test_refusal_does_not_accept_case_number():
    data = DecisionIn(kind="отказано в возбуждении дела", decision_date=date(2026, 1, 20), case_number="1")
    assert_rejected(set_decision, 1, data)


def test_transfer_requires_authority():
    data = DecisionIn(kind="передано по территориальному признаку", decision_date=date(2026, 1, 20))
    assert_rejected(set_decision, 1, data)


def test_period_start_after_end_rejected():
    assert_rejected(count_incidents, date(2026, 2, 1), date(2026, 1, 1))
