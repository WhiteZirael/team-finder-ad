from http import HTTPStatus
from io import BytesIO, StringIO
from tempfile import TemporaryDirectory

from django.contrib.auth import SESSION_KEY
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from projects.models import Project
from team_finder.utils import ITEMS_PER_PAGE
from users.avatars import DEFAULT_AVATAR_SIZE, TimberWolfAvatarGenerator
from users.models import User

PASSWORD = "Harbor-studio-573"
MISSING_PK = 99999
UPLOAD_IMAGE_SIZE = (16, 16)


class TeamFinderTests(TestCase):
    @classmethod
    def setUpClass(cls):
        media = TemporaryDirectory()
        cls.addClassCleanup(media.cleanup)
        settings = override_settings(
            MEDIA_ROOT=media.name,
            PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
        )
        settings.enable()
        cls.addClassCleanup(settings.disable)
        super().setUpClass()

    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            "owner@example.test",
            PASSWORD,
            name="Илья",
            surname="Орлов",
            phone="89991234567",
        )
        cls.member = User.objects.create_user(
            "member@example.test", PASSWORD, name="Лида", surname="Попова"
        )
        cls.third_user = User.objects.create_user(
            "third@example.test", PASSWORD, name="Олег", surname="Иванов"
        )
        cls.admin = User.objects.create_superuser(
            "admin@example.test", PASSWORD, name="Тимур", surname="Ашрапов"
        )
        cls.project = Project.objects.create(name="Система расписаний", owner=cls.owner)
        cls.project.participants.add(cls.owner)
        cls.second_project = Project.objects.create(
            name="Инструменты дизайнера", owner=cls.owner
        )
        cls.second_project.participants.add(cls.owner)
        cls.member_project = Project.objects.create(
            name="Карты команд", owner=cls.member
        )
        cls.member_project.participants.add(cls.member)

    def test_public_pages_and_missing_details(self):
        self.assertRedirects(self.client.get("/"), reverse("projects:list"))
        for name, args, template in (
            ("projects:list", [], "projects/project_list.html"),
            ("projects:detail", [self.project.pk], "projects/project-details.html"),
            ("users:list", [], "users/participants.html"),
            ("users:detail", [self.owner.pk], "users/user-details.html"),
            ("users:register", [], "users/register.html"),
            ("users:login", [], "users/login.html"),
        ):
            with self.subTest(name=name):
                response = self.client.get(reverse(name, args=args))
                self.assertEqual(response.status_code, HTTPStatus.OK)
                self.assertTemplateUsed(response, template)
        self.assertEqual(
            self.client.get(reverse("users:detail", args=[MISSING_PK])).status_code,
            HTTPStatus.NOT_FOUND,
        )
        self.assertEqual(
            self.client.get(reverse("projects:detail", args=[MISSING_PK])).status_code,
            HTTPStatus.NOT_FOUND,
        )
        self.assertRedirects(
            self.client.get("/projects/list?page=1"),
            "/projects/list/?page=1",
            status_code=HTTPStatus.MOVED_PERMANENTLY,
        )

    def test_lists_order_newest_first_and_paginate(self):
        User.objects.bulk_create(
            User(email=f"test{index}@example.test", name="Тест", surname="Пользователь")
            for index in range(ITEMS_PER_PAGE + 1)
        )
        Project.objects.bulk_create(
            Project(owner=self.owner, name=f"Проект {index}")
            for index in range(ITEMS_PER_PAGE + 1)
        )
        for route, model in (("projects:list", Project), ("users:list", User)):
            with self.subTest(route=route):
                page_1 = self.client.get(reverse(route)).context["page_obj"]
                page_2 = self.client.get(reverse(route), {"page": 2}).context[
                    "page_obj"
                ]
                expected = list(model.objects.values_list("pk", flat=True))
                self.assertEqual(len(page_1.object_list), ITEMS_PER_PAGE)
                self.assertEqual(
                    [item.pk for item in page_1], expected[:ITEMS_PER_PAGE]
                )
                self.assertEqual(
                    [item.pk for item in page_2], expected[ITEMS_PER_PAGE:]
                )
                self.assertEqual(expected, sorted(expected, reverse=True))

    def test_registration_generates_avatar_and_redirects_to_login(self):
        data = {
            "name": "Мария",
            "surname": "Петрова",
            "email": "New.User@EXAMPLE.TEST",
            "password": PASSWORD,
        }
        response = self.client.post(reverse("users:register"), data)
        self.assertRedirects(response, reverse("users:login"))
        user = User.objects.get(email="new.user@example.test")
        self.assertTrue(user.check_password(PASSWORD))
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertFalse(user.phone)
        self.assertTrue(user.avatar.name.startswith("avatars/avatar_"))
        with user.avatar.open() as avatar, Image.open(avatar) as image:
            self.assertEqual(image.format, "PNG")
            self.assertEqual(image.size, (DEFAULT_AVATAR_SIZE, DEFAULT_AVATAR_SIZE))
            self.assertGreater(len(image.getcolors()), 1)

        duplicate = self.client.post(reverse("users:register"), data)
        self.assertIn("email", duplicate.context["form"].errors)

    def test_generated_avatars_render_distinct_cyrillic_initials(self):
        first = TimberWolfAvatarGenerator.generate("Мария")
        second = TimberWolfAvatarGenerator.generate("Тимур")
        with Image.open(first) as maria, Image.open(second) as timur:
            self.assertNotEqual(maria.tobytes(), timur.tobytes())

    def test_login_invalid_valid_and_logout(self):
        route = reverse("users:login")
        response = self.client.post(
            route, {"email": self.owner.email, "password": "wrong"}
        )
        self.assertContains(response, "Неверный email или пароль")
        response = self.client.post(
            route,
            {
                "email": self.owner.email.upper(),
                "password": PASSWORD,
            },
        )
        self.assertRedirects(response, reverse("projects:list"))
        self.assertEqual(self.client.session[SESSION_KEY], str(self.owner.pk))
        self.assertRedirects(
            self.client.get(reverse("users:logout")), reverse("projects:list")
        )
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_blocked_account_cannot_log_in(self):
        self.owner.is_active = False
        self.owner.save(update_fields=["is_active"])
        response = self.client.post(
            reverse("users:login"),
            {
                "email": self.owner.email,
                "password": PASSWORD,
            },
        )
        self.assertContains(response, "Неверный email или пароль")
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_protected_pages_require_authentication(self):
        for route, args in (
            ("projects:favorites", []),
            ("projects:create", []),
            ("projects:edit", [self.project.pk]),
            ("users:edit_profile", []),
            ("users:change_password", []),
        ):
            with self.subTest(route=route):
                url = reverse(route, args=args)
                login_url = reverse("users:login")
                for method in (self.client.get, self.client.post):
                    self.assertRedirects(method(url), f"{login_url}?next={url}")

    def test_profile_is_public_and_shows_contacts_and_owned_projects(self):
        url = reverse("users:detail", args=[self.owner.pk])
        guest = self.client.get(url)
        self.assertContains(guest, self.owner.email)
        self.assertContains(guest, self.project.name)
        self.assertContains(guest, f'data-url="{url}"')
        self.assertNotContains(guest, reverse("users:edit_profile"))
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(url), reverse("users:edit_profile"))

    def test_edit_profile_upload_and_phone_normalization(self):
        self.client.force_login(self.owner)
        edit_url = reverse("users:edit_profile")
        detail_url = reverse("users:detail", args=[self.owner.pk])
        self.assertTemplateUsed(self.client.get(edit_url), "users/edit_profile.html")

        buffer = BytesIO()
        Image.new("RGB", UPLOAD_IMAGE_SIZE, "red").save(buffer, format="PNG")
        avatar = SimpleUploadedFile(
            "profile.png", buffer.getvalue(), content_type="image/png"
        )
        data = {
            "name": "Илья",
            "surname": "Петров",
            "phone": "89991112233",
            "avatar": avatar,
            "github_url": "https://github.com/WhiteZirael",
        }
        self.assertRedirects(self.client.post(edit_url, data), detail_url)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.phone, "+79991112233")
        self.assertEqual(self.owner.surname, "Петров")
        self.assertTrue(self.owner.avatar.name.endswith("profile.png"))

        previous_avatar = self.owner.avatar.name
        del data["avatar"]
        self.assertRedirects(self.client.post(edit_url, data), detail_url)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.avatar.name, previous_avatar)

    def test_profile_rejects_invalid_phone_duplicate_and_github(self):
        self.client.force_login(self.member)
        route = reverse("users:edit_profile")
        for field, invalid_values in (
            ("phone", ("", "123", "+7-999-123-45-67", "+79991234567")),
            (
                "github_url",
                (
                    "not-a-url",
                    "https://github.com.example.test/",
                    "https://github.com@example.test/",
                    "ftp://github.com/owner",
                ),
            ),
        ):
            for value in invalid_values:
                with self.subTest(field=field, value=value):
                    data = {
                        "name": "Лида",
                        "surname": "Попова",
                        "phone": "+79998887766",
                    }
                    data[field] = value
                    response = self.client.post(route, data)
                    self.assertIn(field, response.context["form"].errors)
        self.member.refresh_from_db()
        self.assertEqual(self.member.phone, "")

    def test_change_password_checks_old_and_keeps_session(self):
        self.client.force_login(self.owner)
        route = reverse("users:change_password")
        self.assertTemplateUsed(self.client.get(route), "users/change_password.html")
        data = {
            "old_password": "wrong",
            "new_password1": "New-harbor-672",
            "new_password2": "New-harbor-672",
        }
        response = self.client.post(route, data)
        self.assertIn("old_password", response.context["form"].errors)
        data["old_password"] = PASSWORD
        data["new_password2"] = "Mismatch-352"
        response = self.client.post(route, data)
        self.assertIn("new_password2", response.context["form"].errors)
        data["new_password2"] = data["new_password1"]
        self.assertRedirects(
            self.client.post(route, data), reverse("users:detail", args=[self.owner.pk])
        )
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.check_password(data["new_password1"]))
        self.assertEqual(self.client.session[SESSION_KEY], str(self.owner.pk))

    def test_project_forms_create_edit_and_validate(self):
        self.client.force_login(self.owner)
        create_url = reverse("projects:create")
        self.assertFalse(self.client.get(create_url).context["is_edit"])
        data = {"name": "", "description": "Описание", "status": "open"}
        self.assertIn("name", self.client.post(create_url, data).context["form"].errors)
        data["name"] = "Новый проект"
        data["github_url"] = "https://example.test/repo"
        self.assertIn(
            "github_url", self.client.post(create_url, data).context["form"].errors
        )
        data["github_url"] = "https://github.com/WhiteZirael"
        self.assertEqual(
            self.client.post(create_url, data).status_code, HTTPStatus.FOUND
        )
        project = Project.objects.get(name=data["name"])
        self.assertEqual(project.owner, self.owner)
        self.assertEqual(list(project.participants.all()), [self.owner])

        edit_url = reverse("projects:edit", args=[project.pk])
        edit = self.client.get(edit_url)
        self.assertTrue(edit.context["is_edit"])
        self.assertEqual(edit.context["form"].initial["name"], data["name"])
        data["status"] = "unexpected"
        self.assertIn("status", self.client.post(edit_url, data).context["form"].errors)
        data.update(name="Обновлённый проект", status="closed")
        self.assertRedirects(
            self.client.post(edit_url, data), project.get_absolute_url()
        )
        project.refresh_from_db()
        self.assertEqual(project.name, data["name"])
        self.assertEqual(project.status, Project.Status.CLOSED)

    def test_project_cannot_be_edited_by_member(self):
        self.client.force_login(self.member)
        url = reverse("projects:edit", args=[self.project.pk])
        for method in (self.client.get, self.client.post):
            self.assertEqual(method(url).status_code, HTTPStatus.FORBIDDEN)

    def test_project_detail_controls_follow_the_current_role(self):
        url = self.project.get_absolute_url()
        favorite_url = reverse("projects:toggle_favorite", args=[self.project.pk])
        favorite_action = f'data-action-url="{favorite_url}"'
        guest = self.client.get(url)
        self.assertNotContains(guest, favorite_action)
        self.assertNotContains(guest, 'id="participate-btn"')
        self.assertNotContains(guest, 'id="complete-project-btn"')
        self.client.force_login(self.member)
        member = self.client.get(url)
        self.assertContains(member, favorite_action)
        self.assertContains(member, 'id="participate-btn"')
        self.assertNotContains(member, 'id="complete-project-btn"')
        self.client.force_login(self.owner)
        owner = self.client.get(url)
        self.assertContains(owner, 'id="complete-project-btn"')
        self.assertNotContains(owner, 'id="participate-btn"')

    def test_favorites_page_shows_only_current_users_projects(self):
        self.owner.favorites.add(self.member_project)
        self.member.favorites.add(self.second_project)
        self.client.force_login(self.owner)
        response = self.client.get(reverse("projects:favorites"))
        self.assertTemplateUsed(response, "projects/favorite_projects.html")
        self.assertEqual(list(response.context["projects"]), [self.member_project])
        self.assertContains(response, 'id="empty-favorite-template" hidden')
        self.assertContains(response, 'aria-pressed="true"')
        self.assertNotContains(response, self.second_project.name)

    def test_four_user_filters_use_relationships_and_deduplicate(self):
        self.owner.favorites.add(self.member_project)
        self.member.favorites.add(self.project, self.second_project)
        self.member_project.participants.add(self.owner)
        self.project.participants.add(self.third_user)
        self.second_project.participants.add(self.third_user)
        self.client.force_login(self.owner)
        for key, expected in (
            ("owners-of-favorite-projects", [self.member]),
            ("owners-of-participating-projects", [self.member, self.owner]),
            ("interested-in-my-projects", [self.member]),
            ("participants-of-my-projects", [self.third_user, self.owner]),
        ):
            with self.subTest(filter=key):
                response = self.client.get(reverse("users:list"), {"filter": key})
                self.assertEqual(response.context["active_filter"], key)
                self.assertEqual(list(response.context["page_obj"]), expected)

    def test_filter_pagination_and_unknown_or_guest_filter(self):
        filter_key = "interested-in-my-projects"
        url = reverse("users:list")
        response = self.client.get(url, {"filter": filter_key})
        self.assertIsNone(response.context["active_filter"])
        self.assertEqual(len(response.context["page_obj"]), 4)
        self.client.force_login(self.owner)
        self.assertIsNone(
            self.client.get(url, {"filter": "unknown"}).context["active_filter"]
        )
        for index in range(ITEMS_PER_PAGE + 1):
            user = User.objects.create_user(
                f"fan{index}@example.test", PASSWORD, name="Участник", surname="Команды"
            )
            user.favorites.add(self.project)
        first = self.client.get(url, {"filter": filter_key})
        self.assertContains(first, f"?filter={filter_key}&amp;page=2")
        second = self.client.get(url, {"filter": filter_key, "page": 2})
        self.assertEqual(len(second.context["page_obj"]), 1)
        self.assertEqual(second.context["page_obj"].number, 2)

    def ajax(self, action, project=None, client=None, **headers):
        url = reverse(f"projects:{action}", args=[(project or self.project).pk])
        return (client or self.client).post(
            url, {}, content_type="application/json", **headers
        )

    def test_ajax_favorite_add_remove_and_isolation(self):
        self.client.force_login(self.member)
        for state in (True, False):
            response = self.ajax("toggle_favorite")
            self.assertEqual(response.status_code, HTTPStatus.OK)
            self.assertEqual(response.json(), {"status": "ok", "favorited": state})
            self.assertEqual(
                self.member.favorites.filter(pk=self.project.pk).exists(), state
            )
            self.assertFalse(self.owner.favorites.exists())

    def test_ajax_participation_add_remove_even_when_closed(self):
        self.project.status = Project.Status.CLOSED
        self.project.save(update_fields=["status"])
        self.client.force_login(self.member)
        for state in (True, False):
            response = self.ajax("toggle_participate")
            self.assertEqual(response.status_code, HTTPStatus.OK)
            self.assertEqual(response.json(), {"status": "ok", "participant": state})
            self.assertEqual(
                self.project.participants.filter(pk=self.member.pk).exists(), state
            )
        self.client.force_login(self.owner)
        self.assertEqual(
            self.ajax("toggle_participate").status_code, HTTPStatus.FORBIDDEN
        )
        self.assertIn(self.owner, self.project.participants.all())

    def test_ajax_complete_requires_owner_and_open_project(self):
        self.client.force_login(self.member)
        self.assertEqual(self.ajax("complete").status_code, HTTPStatus.FORBIDDEN)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, Project.Status.OPEN)

        self.client.force_login(self.owner)
        response = self.ajax("complete")
        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.assertEqual(response.json(), {"status": "ok", "project_status": "closed"})
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, Project.Status.CLOSED)
        self.assertNotContains(
            self.client.get(self.project.get_absolute_url()),
            'id="complete-project-btn"',
        )
        self.assertEqual(self.ajax("complete").status_code, HTTPStatus.CONFLICT)

    def test_ajax_requires_post_authentication_and_existing_project(self):
        for action in ("toggle_favorite", "toggle_participate", "complete"):
            with self.subTest(action=action):
                response = self.ajax(action)
                self.assertEqual(response.status_code, HTTPStatus.UNAUTHORIZED)
                self.assertEqual(response.json()["login_url"], reverse("users:login"))
                url = reverse(f"projects:{action}", args=[self.project.pk])
                self.assertEqual(
                    self.client.get(url).status_code, HTTPStatus.METHOD_NOT_ALLOWED
                )
        self.client.force_login(self.member)
        response = self.ajax("toggle_favorite", project=Project(pk=MISSING_PK))
        self.assertEqual(response.status_code, HTTPStatus.NOT_FOUND)

    def test_ajax_csrf_cookie_and_header(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.member)
        response = client.get(self.project.get_absolute_url())
        token = response.cookies["csrftoken"].value
        self.assertEqual(
            self.ajax("toggle_favorite", client=client).status_code,
            HTTPStatus.FORBIDDEN,
        )
        response = self.ajax("toggle_favorite", client=client, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, HTTPStatus.OK)

    def test_admin_access_and_user_creation(self):
        self.client.force_login(self.member)
        self.assertRedirects(self.client.get("/admin/"), "/admin/login/?next=/admin/")
        self.client.force_login(self.admin)
        for name, args in (
            ("admin:index", []),
            ("admin:projects_project_changelist", []),
            ("admin:projects_project_change", [self.project.pk]),
            ("admin:users_user_changelist", []),
            ("admin:users_user_change", [self.owner.pk]),
            ("admin:auth_user_password_change", [self.owner.pk]),
            ("admin:users_user_add", []),
        ):
            with self.subTest(name=name):
                self.assertEqual(
                    self.client.get(reverse(name, args=args)).status_code, HTTPStatus.OK
                )
        response = self.client.post(
            reverse("admin:users_user_add"),
            {
                "name": "Алексей",
                "surname": "Петров",
                "email": "admin-created@example.test",
                "usable_password": "true",
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
        )
        self.assertEqual(response.status_code, HTTPStatus.FOUND)
        self.assertTrue(User.objects.get(email="admin-created@example.test").avatar)

    @override_settings(
        DEMO_ADMIN_EMAIL="demo-admin@example.test", DEMO_ADMIN_PASSWORD=PASSWORD
    )
    def test_seed_demo_is_repeatable_and_populates_filters(self):
        for _ in range(2):
            call_command("seed_demo", stdout=StringIO())
        maria = User.objects.get(email="maria@yandex.ru")
        self.assertTrue(maria.check_password("password"))
        self.assertEqual(
            list(maria.favorites.values_list("name", flat=True)),
            ["Jade Falcon Tactical Hub"],
        )
        self.assertEqual(Project.objects.filter(owner=maria).count(), 1)
        self.assertEqual(Project.objects.filter(name="Ironhold MechLab").count(), 1)
        admin = User.objects.get(email="demo-admin@example.test")
        self.assertTrue(admin.is_superuser and admin.is_staff)
        self.assertEqual(admin.github_url, "https://github.com/WhiteZirael")
