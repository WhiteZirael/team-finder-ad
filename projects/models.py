from django.conf import settings
from django.db import models
from django.urls import reverse

from users.validators import MAX_GITHUB_URL_LENGTH, peregrine_github_validator

MAX_PROJECT_TITLE_LENGTH = 200
MAX_STATUS_LENGTH = 6


class Project(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Открыт"
        CLOSED = "closed", "Закрыт"

    name = models.CharField("Название проекта", max_length=MAX_PROJECT_TITLE_LENGTH)
    description = models.TextField("Описание проекта", blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="owned_projects",
    )
    created_at = models.DateTimeField("Дата публикации", auto_now_add=True)
    github_url = models.URLField(
        "Ссылка на репозиторий GitHub",
        max_length=MAX_GITHUB_URL_LENGTH,
        blank=True,
        validators=[peregrine_github_validator],
    )
    status = models.CharField(
        "Статус", max_length=MAX_STATUS_LENGTH, choices=Status, default=Status.OPEN
    )
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="participated_projects",
        blank=True,
        verbose_name="Участники",
    )

    class Meta:
        verbose_name = "проект"
        verbose_name_plural = "проекты"
        ordering = ("-created_at", "-pk")

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("projects:detail", args=[self.pk])
