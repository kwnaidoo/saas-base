import random
import string
import uuid

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse

from accounts.decorators import is_account_verified
from background_jobs.models import QueueTask
from billing.decorators import check_team_permissions
from billing.models import AppFeatures

from .models import Team, UserProfile


def generate_password(length=12):
    """Generate a secure random password"""
    characters = string.ascii_letters + string.digits + "!@#$%^&*()"
    return "".join(random.choice(characters) for i in range(length))


@login_required
@is_account_verified
def team_members(request):
    if request.user.user_profile.can_manage_team is False:
        return render(request, "exceptions/403.html")

    team = Team.getUserTeam(request.user)
    if not team:
        messages.error(request, "You don't have a team assigned.")
        return redirect("dashboard")

    team_members = User.objects.filter(user_profile__team=team).exclude(
        pk=request.user.pk
    )

    return render(
        request, "team_members.html", {"team_members": team_members, "team": team}
    )


@login_required
@is_account_verified
@check_team_permissions(feature=AppFeatures.TEAM_MATES)
def add_team_member(request):
    if request.user.user_profile.can_manage_team is False:
        return render(request, "exceptions/403.html")

    team = Team.getUserTeam(request.user)
    if not team:
        messages.error(request, "You don't have a team assigned.")
        return redirect("team_members")

    if request.method == "POST":
        first_name = request.POST.get("first_name")
        last_name = request.POST.get("last_name")
        email = request.POST.get("email")
        can_manage_team = request.POST.get("can_manage_team") == "on"

        if User.objects.filter(email=email).exists():
            messages.error(request, f"A user with email {email} already exists.")
            return render(request, "auth/add_team_member.html")

        password = generate_password()

        user = User()
        user.username = email
        user.email = email
        user.first_name = first_name
        user.last_name = last_name

        user.set_password(password)
        user.save()

        profile = UserProfile()
        profile.user = user
        profile.team = team
        profile.is_confirmed = True
        profile.is_active = True
        profile.needs_password_change = True
        profile.can_manage_team = can_manage_team
        profile.confirmation_token = str(uuid.uuid4())
        profile.save()

        send_invitation_email(user, password, team)

        messages.success(
            request,
            f"Team member {first_name} {last_name} has been added and an invitation email has been sent.",
        )
        return redirect("team_members")

    return render(request, "auth/add_team_member.html")


@login_required
@is_account_verified
def edit_team_member(request):
    if request.user.user_profile.can_manage_team is False:
        return render(request, "exceptions/403.html")

    team = Team.getUserTeam(request.user)
    if not team:
        messages.error(request, "You don't have a team assigned.")
        return redirect("team_members")

    if request.method == "POST":
        user_id = request.POST.get("user_id")
        first_name = request.POST.get("first_name")
        last_name = request.POST.get("last_name")
        email = request.POST.get("email")
        is_active = request.POST.get("is_active") == "on"
        can_manage_team = request.POST.get("can_manage_team") == "on"

        user = get_object_or_404(User, id=user_id)

        if user.user_profile.team != team:
            messages.error(request, "You don't have permission to edit this user.")
            return redirect("team_members")

        if user.email != email and User.objects.filter(email=email).exists():
            messages.error(request, f"A user with email {email} already exists.")
            return redirect("team_members")

        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.username = email
        user.save()

        profile = UserProfile.objects.get(user=user)
        profile.is_active = is_active
        profile.can_manage_team = can_manage_team
        profile.save()

        messages.success(
            request, f"Team member {first_name} {last_name} has been updated."
        )
        return redirect("team_members")

    return redirect("team_members")


@login_required
@is_account_verified
def resend_invite(request, user_id):
    if request.user.user_profile.can_manage_team is False:
        return render(request, "exceptions/403.html")

    """View to resend invitation email"""
    logged_in_team = Team.getUserTeam(request.user)
    if not logged_in_team:
        messages.error(request, "You don't have a team assigned.")
        return redirect("team_members")

    user = get_object_or_404(User, id=user_id)
    user_team = Team.getUserTeam(user)

    if user_team != logged_in_team:
        messages.error(
            request, "You don't have permission to resend invitation for this user."
        )
        return redirect("team_members")

    password = generate_password()
    user.set_password(password)
    user.save()

    profile = UserProfile.objects.get(user=user)
    profile.needs_password_change = True
    profile.confirmation_token = str(uuid.uuid4())
    profile.save()

    send_invitation_email(user, password, logged_in_team)

    messages.success(request, f"Invitation email has been resent to {user.email}.")
    return redirect("team_members")


def send_invitation_email(user, password, team):
    login_url = settings.BASE_URL + "login"

    subject = f"You've been invited to join {team.team_name}"

    context = {"team": team, "user": user, "password": password, "login_url": login_url}

    message = render_to_string("auth/emails/invite_user.html", context)

    QueueTask.queueTask(
        {"subject": subject, "message": message, "to_emails": [user.email]},
        "notifications.send_email",
    )
