from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User
from .validators import normalize_phone


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    ordering = ("email",)
    list_display = ("email", "name", "surname", "is_active", "is_staff")
    search_fields = ("email", "name", "surname")
    readonly_fields = ("date_joined", "last_login")
    filter_horizontal = ("groups", "user_permissions", "favorites")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            "Профиль",
            {"fields": ("name", "surname", "avatar", "about", "phone", "github_url")},
        ),
        ("Избранное", {"fields": ("favorites",)}),
        (
            "Права",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Даты", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"fields": ("email", "name", "surname", "password1", "password2")}),
    )

    def get_form(self, request, obj=None, **kwargs):
        base_form = super().get_form(request, obj, **kwargs)

        class UserAdminForm(base_form):
            def clean_email(self):
                return User.objects.normalize_email(self.cleaned_data["email"])

            def clean_phone(self):
                return normalize_phone(self.cleaned_data["phone"])

        return UserAdminForm
