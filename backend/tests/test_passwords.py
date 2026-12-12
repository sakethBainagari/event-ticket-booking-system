def test_password_hashing():
    from app.passwords import hash_password, verify_password

    password = "test-only passphrase"
    hashed = hash_password(password)
    assert hashed.startswith("$argon2id$")
    assert hashed != hash_password(password)
    assert verify_password(password, hashed)
    assert not verify_password("wrong", hashed)
