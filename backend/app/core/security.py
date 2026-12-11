
import os
from pathlib import Path

from dotenv import load_dotenv
from cryptography.fernet import Fernet

# Load backend/.env regardless of the working directory
env_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(env_path)


def get_fernet() -> Fernet:
    key = os.getenv("ENCRYPTION_KEY")

    if not key:
        raise RuntimeError("ENCRYPTION_KEY is not configured.")

    return Fernet(key.encode())


def encrypt_password(password: str) -> str:
    fernet = get_fernet()
    return fernet.encrypt(password.encode()).decode()


def decrypt_password(encrypted_password: str) -> str:
    fernet = get_fernet()
    return fernet.decrypt(encrypted_password.encode()).decode()
