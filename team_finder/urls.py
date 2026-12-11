from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

admin.site.site_header = "Администрирование TeamFinder"
admin.site.site_title = "TeamFinder"

urlpatterns = [
    path(
        "",
        RedirectView.as_view(pattern_name="projects:list", query_string=True),
        name="home",
    ),
    path("admin/", admin.site.urls),
    path("users/", include("users.urls")),
    path("projects/", include("projects.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
