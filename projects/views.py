from functools import wraps
from http import HTTPStatus

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import (
    require_POST,
    require_http_methods,
    require_safe,
)

from team_finder.utils import paginate

from .forms import ProjectForm
from .models import Project


def projects_with_cards():
    return Project.objects.select_related("owner").prefetch_related("participants")


def favorite_ids(user, projects):
    if user.is_authenticated:
        return set(user.favorites.filter(pk__in=projects).values_list("pk", flat=True))
    return set()


@require_safe
@ensure_csrf_cookie
def project_list(request):
    projects = projects_with_cards()
    page_obj = paginate(request, projects)
    project_ids = [project.pk for project in page_obj]
    return render(
        request,
        "projects/project_list.html",
        {
            "projects": projects,
            "page_obj": page_obj,
            "query_prefix": "",
            "favorite_project_ids": favorite_ids(request.user, project_ids),
        },
    )


@login_required
@require_safe
@ensure_csrf_cookie
def favorites(request):
    projects = list(projects_with_cards().filter(interested_users=request.user))
    return render(
        request,
        "projects/favorite_projects.html",
        {
            "projects": projects,
            "favorite_project_ids": {project.pk for project in projects},
        },
    )


@require_safe
@ensure_csrf_cookie
def detail(request, pk):
    project = get_object_or_404(projects_with_cards(), pk=pk)
    return render(
        request,
        "projects/project-details.html",
        {
            "project": project,
            "favorite_project_ids": favorite_ids(request.user, [pk]),
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def project_form(request, pk=None):
    project = get_object_or_404(Project, pk=pk) if pk is not None else None
    if project and project.owner_id != request.user.pk:
        return HttpResponseForbidden("Редактировать проект может только автор.")

    form = ProjectForm(
        request.POST if request.method == "POST" else None, instance=project
    )
    if form.is_valid():
        with transaction.atomic():
            saved_project = form.save(commit=False)
            if project is None:
                saved_project.owner = request.user
            saved_project.save()
            if project is None:
                saved_project.participants.add(request.user)
        return redirect(saved_project)

    return render(
        request,
        "projects/create-project.html",
        {
            "form": form,
            "is_edit": project is not None,
        },
    )


def project_action(view):
    @require_POST
    @wraps(view)
    def wrapped(request, pk):
        if not request.user.is_authenticated:
            return JsonResponse(
                {
                    "status": "error",
                    "message": "Войдите в аккаунт, чтобы продолжить.",
                    "login_url": reverse("users:login"),
                },
                status=HTTPStatus.UNAUTHORIZED,
            )
        with transaction.atomic():
            project = Project.objects.select_for_update().filter(pk=pk).first()
            if project is None:
                return JsonResponse(
                    {"status": "error", "message": "Проект не найден."},
                    status=HTTPStatus.NOT_FOUND,
                )
            return view(request, project)

    return wrapped


@project_action
def toggle_favorite(request, project):
    favorites = request.user.favorites
    already_favorited = favorites.filter(pk=project.pk).exists()
    if already_favorited:
        favorites.remove(project)
    else:
        favorites.add(project)
    return JsonResponse({"status": "ok", "favorited": not already_favorited})


@project_action
def toggle_participate(request, project):
    if project.owner_id == request.user.pk:
        return JsonResponse(
            {"status": "error", "message": "Автор всегда входит в состав проекта."},
            status=HTTPStatus.FORBIDDEN,
        )
    already_participating = project.participants.filter(pk=request.user.pk).exists()
    if already_participating:
        project.participants.remove(request.user)
    else:
        project.participants.add(request.user)
    return JsonResponse({"status": "ok", "participant": not already_participating})


@project_action
def complete(request, project):
    if project.owner_id != request.user.pk:
        return JsonResponse(
            {"status": "error", "message": "Завершить проект может только автор."},
            status=HTTPStatus.FORBIDDEN,
        )
    if project.status != Project.Status.OPEN:
        return JsonResponse(
            {"status": "error", "message": "Проект уже завершён."},
            status=HTTPStatus.CONFLICT,
        )
    project.status = Project.Status.CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": project.status})
