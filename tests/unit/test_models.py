from datetime import date

import pytest
from pydantic import ValidationError

from app.incidents import DecisionIn, IncidentIn
from app.participations import ParticipationIn
from app.persons import PersonIn

INCIDENT = {"reg_date": "2026-01-15", "type": "кража", "summary": "Кража велосипеда"}
PERSON = {"last_name": "Иванов", "first_name": "Пётр", "address": "г. Москва, ул. Лесная, д. 1"}


def test_incident_valid_data():
    incident = IncidentIn(**INCIDENT | {"summary": "  Кража велосипеда  "})
    assert incident.reg_date == date(2026, 1, 15)
    assert incident.summary == "Кража велосипеда"


def test_incident_blank_summary_rejected():
    with pytest.raises(ValidationError):
        IncidentIn(**INCIDENT | {"summary": "   "})


def test_incident_summary_length_limit():
    assert IncidentIn(**INCIDENT | {"summary": "а" * 1000})
    with pytest.raises(ValidationError):
        IncidentIn(**INCIDENT | {"summary": "а" * 1001})


def test_incident_unknown_type_rejected():
    with pytest.raises(ValidationError):
        IncidentIn(**INCIDENT | {"type": "пожар"})


def test_case_number_only_digits():
    with pytest.raises(ValidationError):
        DecisionIn(kind="возбуждено уголовное дело", decision_date="2026-01-20", case_number="12А")


def test_person_defaults():
    person = PersonIn(**PERSON)
    assert person.convictions == 0
    assert person.middle_name is None


def test_person_negative_convictions_rejected():
    with pytest.raises(ValidationError):
        PersonIn(**PERSON | {"convictions": -1})


def test_unknown_role_rejected():
    with pytest.raises(ValidationError):
        ParticipationIn(person_id=1, role="прохожий")
