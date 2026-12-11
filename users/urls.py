from django.urls import path

from . import views

app_name = "users"

urlpatterns = [
    path("list/", views.user_list, name="list"),
    path("register/", views.register, name="register"),
    path("login/", views.EmailLoginView.as_view(), name="login"),
    path("logout/", views.sign_out, name="logout"),
    path("edit-profile/", views.edit_profile, name="edit_profile"),
    path(
        "change-password/",
        views.ProfilePasswordChangeView.as_view(),
        name="change_password",
    ),
    path("<int:pk>/", views.user_detail, name="detail"),
]
