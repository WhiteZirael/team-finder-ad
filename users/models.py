from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import PermissionsMixin
from django.db import models

from .avatars import TimberWolfAvatarGenerator
from .managers import UserManager
from .validators import (
    MAX_GITHUB_URL_LENGTH,
    PHONE_DIGITS_LENGTH,
    PHONE_PREFIX,
    normalize_phone,
    peregrine_github_validator,
)

MAX_EMAIL_LENGTH = 254
MAX_NAME_LENGTH = 124
MAX_AVATAR_PATH_LENGTH = 100
MAX_PHONE_LENGTH = len(PHONE_PREFIX) + PHONE_DIGITS_LENGTH
MAX_ABOUT_LENGTH = 256


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("Email", max_length=MAX_EMAIL_LENGTH, unique=True)
    name = models.CharField("Имя", max_length=MAX_NAME_LENGTH)
    surname = models.CharField("Фамилия", max_length=MAX_NAME_LENGTH)
    avatar = models.ImageField(
        "Аватар", upload_to="avatars/", max_length=MAX_AVATAR_PATH_LENGTH, blank=True
    )
    phone = models.CharField("Телефон", max_length=MAX_PHONE_LENGTH, blank=True)
    github_url = models.URLField(
        "GitHub",
        max_length=MAX_GITHUB_URL_LENGTH,
        blank=True,
        validators=[peregrine_github_validator],
    )
    about = models.TextField("О себе", max_length=MAX_ABOUT_LENGTH, blank=True)
    is_active = models.BooleanField("Активен", default=True)
    is_staff = models.BooleanField("Доступ в админку", default=False)
    date_joined = models.DateTimeField("Дата регистрации", auto_now_add=True)
    favorites = models.ManyToManyField(
        "projects.Project",
        related_name="interested_users",
        blank=True,
        verbose_name="Избранное",
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    class Meta:
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"
        ordering = ("-date_joined", "-pk")
        constraints = [
            models.UniqueConstraint(
                fields=["phone"],
                condition=~models.Q(phone=""),
                name="users_unique_nonempty_phone",
                violation_error_message="Этот номер телефона уже используется.",
            ),
        ]

    def __str__(self):
        return self.get_full_name()

    def get_full_name(self):
        return f"{self.name} {self.surname}".strip()

    def get_short_name(self):
        return self.name

    def save(self, *args, **kwargs):
        self.email = self.__class__.objects.normalize_email(self.email)
        self.phone = normalize_phone(self.phone)
        if self._state.adding and not self.avatar:
            avatar = TimberWolfAvatarGenerator.generate(self.name)
            self.avatar.save(avatar.name, avatar, save=False)
        super().save(*args, **kwargs)
