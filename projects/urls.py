from django.urls import path

from . import views

app_name = "projects"

urlpatterns = [
    path("list/", views.project_list, name="list"),
    path("favorites/", views.favorites, name="favorites"),
    path("create-project/", views.project_form, name="create"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/edit/", views.project_form, name="edit"),
    path("<int:pk>/toggle-favorite/", views.toggle_favorite, name="toggle_favorite"),
    path(
        "<int:pk>/toggle-participate/",
        views.toggle_participate,
        name="toggle_participate",
    ),
    path("<int:pk>/complete/", views.complete, name="complete"),
]
