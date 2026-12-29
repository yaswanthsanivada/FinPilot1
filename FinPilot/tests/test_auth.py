import pytest

from modules.auth import hash_password, verify_password


def test_password_hash_verifies():
    password_hash, salt = hash_password("StrongPass123")
    assert verify_password("StrongPass123", password_hash, salt)
    assert not verify_password("WrongPass123", password_hash, salt)


def test_short_password_rejected():
    with pytest.raises(ValueError):
        hash_password("short")
