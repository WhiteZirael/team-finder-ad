from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_safe

from .forms import LoginForm, ProfileForm, RegistrationForm
from .models import User

PARTICIPANT_FILTERS = {
    "owners-of-favorite-projects": "owned_projects__interested_users",
    "owners-of-participating-projects": "owned_projects__participants",
    "interested-in-my-projects": "favorites__owner",
    "participants-of-my-projects": "participated_projects__owner",
}


class EmailLoginView(LoginView):
    template_name = "users/login.html"
    authentication_form = LoginForm


class ProfilePasswordChangeView(PasswordChangeView):
    template_name = "users/change_password.html"

    def get_success_url(self):
        return reverse("users:detail", args=[self.request.user.pk])


@require_http_methods(["GET", "POST"])
def register(request):
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            if not User.objects.filter(email=form.cleaned_data["email"]).exists():
                raise
            form.add_error("email", "Этот email уже используется.")
        else:
            return redirect("users:login")
    return render(request, "users/register.html", {"form": form})


@require_safe
def user_list(request):
    participants = User.objects.all()
    active_filter = request.GET.get("filter") if request.user.is_authenticated else None
    lookup = PARTICIPANT_FILTERS.get(active_filter)
    if lookup:
        participants = participants.filter(**{lookup: request.user}).distinct()
    else:
        active_filter = None

    page_obj = Paginator(participants, 12).get_page(request.GET.get("page"))
    return render(
        request,
        "users/participants.html",
        {
            "participants": participants,
            "active_filter": active_filter,
            "query_prefix": f"filter={active_filter}&" if active_filter else "",
            "page_obj": page_obj,
        },
    )


@require_safe
def user_detail(request, pk):
    users = User.objects.prefetch_related("owned_projects__participants")
    profile = get_object_or_404(users, pk=pk)
    return render(request, "users/user-details.html", {"user": profile})


@login_required
@require_http_methods(["GET", "POST"])
def edit_profile(request):
    is_post = request.method == "POST"
    profile = User.objects.get(pk=request.user.pk) if is_post else request.user
    form = ProfileForm(
        request.POST if is_post else None,
        request.FILES if is_post else None,
        instance=profile,
    )
    if form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            duplicates = User.objects.filter(phone=form.cleaned_data["phone"])
            if not duplicates.exclude(pk=request.user.pk).exists():
                raise
            form.add_error("phone", "Этот номер телефона уже используется.")
        else:
            return redirect("users:detail", pk=request.user.pk)
    return render(request, "users/edit_profile.html", {"form": form})


@require_safe
def sign_out(request):
    logout(request)
    return redirect("projects:list")
