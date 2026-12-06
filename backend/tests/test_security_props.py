"""Property test for password hashing (Requirements 2.6, 7.1, 15.5)."""

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from app.services.security import hash_password, verify_password

# Fictional strings only. Surrogates are excluded because they cannot be UTF-8 encoded.
passwords = st.text(
    alphabet=st.characters(blacklist_categories=("Cs",)), min_size=1, max_size=64
)


# Feature: login-and-registration, Property 3: Password hashing
# **Validates: Requirements 2.6, 7.1, 15.5**
@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(password=passwords, other=passwords)
def test_password_hashing(password: str, other: str) -> None:
    hashed = hash_password(password)

    assert hashed != password
    assert hashed.startswith("$argon2")
    assert verify_password(password, hashed) is True

    if other != password:
        assert verify_password(other, hashed) is False
