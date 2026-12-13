import re
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator

MAX_GITHUB_URL_LENGTH = 200
PHONE_DIGITS_LENGTH = 10
PHONE_PREFIX = "+7"
PHONE_PATTERN = re.compile(
    rf"(?:8|{re.escape(PHONE_PREFIX)})[0-9]{{{PHONE_DIGITS_LENGTH}}}"
)

validate_web_url = URLValidator(schemes=["http", "https"])


def peregrine_github_validator(value):
    validate_web_url(value)
    url = urlsplit(value)
    if url.hostname != "github.com" or url.username is not None:
        raise ValidationError(
            "Укажите ссылку на github.com.", code="invalid_github_url"
        )


def normalize_phone(value):
    if not value:
        return ""
    if not PHONE_PATTERN.fullmatch(value):
        raise ValidationError("Введите номер в формате 8XXXXXXXXXX или +7XXXXXXXXXX.")
    return f"{PHONE_PREFIX}{value[-PHONE_DIGITS_LENGTH:]}"
