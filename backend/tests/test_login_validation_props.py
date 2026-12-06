"""Property test for login input validation.

Feature: login-and-registration, Property 1: Login input validation

**Validates: Requirements 1.1, 1.2, 1.3, 1.4**

Posts arbitrary fictional email and password strings to a route that uses the
real ``LoginRequest`` schema and the real 422 handler. The error fields must
be ``email`` exactly when the email is empty or fails the shared pattern, and
``password`` exactly when the password is empty. No other field is reported.
"""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient
from hypothesis import given, settings, strategies as st

from app.main import validation_error_handler
from app.schemas.auth import EMAIL_PATTERN, LoginRequest

probe = FastAPI()
probe.add_exception_handler(RequestValidationError, validation_error_handler)


@probe.post("/probe")
def _probe(payload: LoginRequest) -> dict:
    return {"ok": True}


client = TestClient(probe)

# Mix of free text, near-valid addresses and empty or whitespace-only values.
emails = st.one_of(
    st.text(max_size=40),
    st.sampled_from(["", " ", "  \t", "a@b", "a@b.c", "a b@c.test", "@x.test", "a@@b.test"]),
    st.builds(
        lambda local, domain, tld: f"{local}@{domain}.{tld}",
        st.text(alphabet="abcdefgh.-_+", max_size=8),
        st.text(alphabet="abcdefgh-", max_size=8),
        st.text(alphabet="abcdefgh", max_size=4),
    ),
)
passwords = st.one_of(st.just(""), st.text(max_size=30))


def expected_fields(email: str, password: str) -> set[str]:
    fields = set()
    stripped = email.strip()
    if stripped == "" or not EMAIL_PATTERN.match(stripped):
        fields.add("email")
    if password == "":
        fields.add("password")
    return fields


@settings(max_examples=200, deadline=None)
@given(email=emails, password=passwords)
def test_login_input_validation(email: str, password: str) -> None:
    response = client.post("/probe", json={"email": email, "password": password})
    expected = expected_fields(email, password)
    if expected:
        assert response.status_code == 422
        reported = [e["field"] for e in response.json()["errors"]]
        assert set(reported) == expected
    else:
        assert response.status_code == 200
