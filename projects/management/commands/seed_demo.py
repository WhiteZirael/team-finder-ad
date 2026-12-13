from secrets import token_urlsafe

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.db import transaction

from projects.models import Project
from users.models import User

DEMO_PASSWORD_BYTES = 24


class Command(BaseCommand):
    help = "Заполняет базу демонстрационными пользователями и проектами TeamFinder."

    @transaction.atomic
    def handle(self, *args, **options):
        admin_email = User.objects.normalize_email(settings.DEMO_ADMIN_EMAIL)
        try:
            validate_email(admin_email)
        except ValidationError as error:
            raise CommandError(
                "Укажите действительный DEMO_ADMIN_EMAIL в .env."
            ) from error
        admin = self.create_admin(admin_email)

        maria = self.demo_user(
            "maria@yandex.ru", "Мария", "Петрова", "UX/UI-дизайнер", password="password"
        )
        aidan = self.demo_user(
            "aidan.pryde@jadefalcon.org",
            "Aidan",
            "Pryde",
            "Координирую команды разработчиков.",
            github_url="https://github.com",
        )
        marthe = self.demo_user(
            "marthe.pryde@jadefalcon.org",
            "Marthe",
            "Pryde",
            "Разрабатываю инструменты для инженерных команд.",
        )

        maria_project = self.demo_project(
            maria,
            "Карты команд",
            "Каталог команд и инициатив для волонтёрских проектов.",
        )
        aidan_project = self.demo_project(
            aidan,
            "Jade Falcon Tactical Hub",
            "Платформа координации команд и распределения задач.",
        )
        marthe_project = self.demo_project(
            marthe,
            "Ironhold MechLab",
            "Инженерный трекер сборки и тестирования модулей.",
        )
        self.demo_project(
            admin,
            "TeamFinder Demo",
            "Демонстрационный проект платформы TeamFinder.",
            status=Project.Status.CLOSED,
        )

        maria.favorites.add(aidan_project)
        marthe.favorites.add(maria_project)
        marthe_project.participants.add(maria)
        maria_project.participants.add(aidan)

        self.stdout.write(self.style.SUCCESS("Демонстрационные данные готовы."))

    def create_admin(self, email):
        first_name, surname = settings.PROJECT_AUTHOR.split(maxsplit=1)
        admin = User.objects.filter(email=email).first()
        if admin:
            if not (admin.is_superuser and admin.is_staff and admin.is_active):
                raise CommandError(
                    "DEMO_ADMIN_EMAIL уже занят непривилегированным аккаунтом."
                )
            return admin
        if not settings.DEMO_ADMIN_PASSWORD:
            raise CommandError(
                "Укажите DEMO_ADMIN_PASSWORD в .env для создания суперпользователя."
            )
        return User.objects.create_superuser(
            email,
            settings.DEMO_ADMIN_PASSWORD,
            name=first_name,
            surname=surname,
            github_url=f"https://github.com/{settings.PROJECT_AUTHOR_GITHUB}",
        )

    def demo_user(self, email, name, surname, about, password=None, **details):
        user = User.objects.filter(email=email).first()
        if user:
            if user.is_staff or user.is_superuser:
                raise CommandError(
                    f"Демонстрационный email {email} занят администратором."
                )
            return user
        return User.objects.create_user(
            email,
            password or token_urlsafe(DEMO_PASSWORD_BYTES),
            name=name,
            surname=surname,
            about=about,
            **details,
        )

    def demo_project(self, owner, name, description, status=Project.Status.OPEN):
        User.objects.select_for_update().get(pk=owner.pk)
        project, _ = Project.objects.get_or_create(
            owner=owner,
            name=name,
            defaults={"description": description, "status": status},
        )
        project.participants.add(owner)
        return project
