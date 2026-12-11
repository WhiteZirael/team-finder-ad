import re
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator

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
    if not re.fullmatch(r"(?:8|\+7)[0-9]{10}", value):
        raise ValidationError("Введите номер в формате 8XXXXXXXXXX или +7XXXXXXXXXX.")
    return f"+7{value[-10:]}"
