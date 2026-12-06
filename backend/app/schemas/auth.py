"""Auth request and response models (Req 1.4, 7.2).

No response model declares a password or a hash.
"""

import re

from pydantic import BaseModel, field_validator

# Own simple pattern instead of EmailStr, which rejects example.test (Design: key decisions).
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def _check_email(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Email is required")
        if not EMAIL_PATTERN.match(value):
            raise ValueError("Enter a valid email address")
        return value.lower()

    @field_validator("password")
    @classmethod
    def _check_password(cls, value: str) -> str:
        if value == "":
            raise ValueError("Password is required")
        return value


class UserResponse(BaseModel):
    name: str
    role: str
