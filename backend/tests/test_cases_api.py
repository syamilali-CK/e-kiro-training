"""Unit tests for case registration and the officer work queue (task 6.11).

Fictional data only. Requirements: 18.2, 18.3, 12.2, 12.3, 13.3, 14.5.
"""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.deps import get_db
from app.main import app
from app.models import User
from app.schemas.case import CaseCreate
from app.services import case_service
from app.services.security import hash_password

PASSWORD = "Correct-Horse-1!"


def _add_user(db, email, role) -> User:
    user = User(
        email=email,
        name="Fiktif Test",
        password_hash=hash_password(PASSWORD),
        role=role,
    )
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def make_client(db_session):
    """Return a factory for signed-in clients (one cookie jar per user)."""
    app.dependency_overrides[get_db] = lambda: db_session

    def factory(email: str, role: str) -> TestClient:
        _add_user(db_session, email, role)
        client = TestClient(app)
        response = client.post(
            "/api/auth/login", json={"email": email, "password": PASSWORD}
        )
        assert response.status_code == 200
        return client

    try:
        yield factory
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def applicant(make_client):
    return make_client("applicant1@example.test", "applicant")


@pytest.fixture
def other_applicant(make_client):
    return make_client("applicant2@example.test", "applicant")


@pytest.fixture
def officer(make_client):
    return make_client("officer1@example.test", "officer")


@pytest.fixture
def administrator(make_client):
    return make_client("admin1@example.test", "administrator")


def _payload(submit=True, **overrides) -> dict:
    body = {
        "submit": submit,
        "deceased": {
            "full_name": "Ahmad Bin Contoh",
            "ic_number": "500101-01-1234",
            "date_of_death": "2024-01-15",
            "state": "selangor",
        },
        "applicant_relationship": "son",
        "heirs": [{"name": "Siti Binti Contoh", "relationship": "spouse"}],
    }
    body.update(overrides)
    return body


def _fields(response) -> set[str]:
    return {e["field"] for e in response.json()["errors"]}


# --- Validation (Req 18.2, 18.3, 12.2, 12.3) ---


@pytest.mark.parametrize(
    "ic", ["5001011234", "500101-01-123", "500101-011-1234", "abcdef-01-1234", ""]
)
def test_malformed_ic_is_rejected(applicant, ic):
    body = _payload()
    body["deceased"]["ic_number"] = ic
    response = applicant.post("/api/cases", json=body)
    assert response.status_code == 422
    assert "deceased.ic_number" in _fields(response)


def test_future_date_of_death_is_rejected(applicant):
    future = (datetime.now(timezone.utc) + timedelta(days=3)).date().isoformat()
    body = _payload()
    body["deceased"]["date_of_death"] = future
    response = applicant.post("/api/cases", json=body)
    assert response.status_code == 422
    assert "deceased.date_of_death" in _fields(response)


@pytest.mark.parametrize("heirs", [[], None])
def test_empty_heirs_is_rejected(applicant, heirs):
    response = applicant.post("/api/cases", json=_payload(heirs=heirs))
    assert response.status_code == 422
    assert "heirs" in _fields(response)


def test_heir_without_relationship_is_rejected(applicant):
    response = applicant.post(
        "/api/cases", json=_payload(heirs=[{"name": "Siti Binti Contoh"}])
    )
    assert response.status_code == 422
    assert "heirs[0].relationship" in _fields(response)


def test_invalid_submission_stores_nothing(applicant):
    body = _payload()
    body["deceased"]["ic_number"] = "bad"
    assert applicant.post("/api/cases", json=body).status_code == 422
    assert applicant.get("/api/cases").json() == []


# --- Ownership (Req 13.3) ---


def test_applicant_cannot_read_or_list_another_applicants_case(
    applicant, other_applicant
):
    created = applicant.post("/api/cases", json=_payload())
    assert created.status_code == 201
    case_id = created.json()["id"]

    assert applicant.get(f"/api/cases/{case_id}").status_code == 200
    assert other_applicant.get(f"/api/cases/{case_id}").status_code == 404
    assert other_applicant.get("/api/cases").json() == []
    assert len(applicant.get("/api/cases").json()) == 1


# --- Work queue (Req 14.5) ---


def test_officer_sees_submitted_but_not_drafts(applicant, officer):
    draft = applicant.post("/api/cases", json=_payload(submit=False)).json()
    submitted = applicant.post("/api/cases", json=_payload(submit=True)).json()
    assert draft["reference_number"] is None

    response = officer.get("/api/work-queue")
    assert response.status_code == 200
    ids = [c["id"] for c in response.json()]
    assert ids == [submitted["id"]]


def test_work_queue_forbidden_for_applicant(applicant):
    assert applicant.get("/api/work-queue").status_code == 403


def test_work_queue_forbidden_for_administrator(administrator):
    assert administrator.get("/api/work-queue").status_code == 403


# --- Reference numbers (Req 12.2, 12.3) ---


def test_twenty_sequential_submissions_get_0001_to_0020(applicant):
    year = datetime.now(timezone.utc).year
    references = [
        applicant.post("/api/cases", json=_payload()).json()["reference_number"]
        for _ in range(20)
    ]
    assert references == [f"EF-{year}-{n:04d}" for n in range(1, 21)]


def test_new_year_restarts_at_0001(db_session, make_client):
    user = _add_user(db_session, "applicant3@example.test", "applicant")
    body = CaseCreate.model_validate(_payload())

    def submit(year: int):
        moment = datetime(year, 6, 1, 12, 0, tzinfo=timezone.utc)
        return case_service.create_case(db_session, user, body, now=moment)

    first = submit(2024)
    second = submit(2024)
    new_year = submit(2025)
    assert first.reference_number == "EF-2024-0001"
    assert second.reference_number == "EF-2024-0002"
    assert new_year.reference_number == "EF-2025-0001"
