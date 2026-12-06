"""Password hashing with argon2id (Requirements 2.6, 7.1)."""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

# Default PasswordHasher uses argon2id. Tests replace this with a low-cost instance.
_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Return an argon2id hash (with salt and parameters encoded) of the password."""
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Return True only when the password matches the hash. Never raises on mismatch."""
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


# Fixed hash of a throwaway value. Used to spend equal time when the email is unknown.
# Computed at import with the default (production) cost, so it matches real hashes.
DUMMY_HASH = _hasher.hash("not-a-real-password-dummy-value")
