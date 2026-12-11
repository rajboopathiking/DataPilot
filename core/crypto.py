import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from core.config import get_config, logger


def _fernet() -> Fernet:
    settings = get_config()
    secret = settings.secrets_encryption_key or settings.jwt_secret_key
    if not secret:
        raise RuntimeError(
            "SECRETS_ENCRYPTION_KEY or JWT_SECRET_KEY must be set to store API keys."
        )
    key = base64.urlsafe_b64encode(hashlib.sha256(secret.encode("utf-8")).digest())
    return Fernet(key)


def encrypt_secret(value: str) -> str:
    return _fernet().encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_secret(value: str) -> str | None:
    try:
        return _fernet().decrypt(value.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        logger.error(
            "Unable to decrypt stored secret; the encryption key may have changed"
        )
        return None
