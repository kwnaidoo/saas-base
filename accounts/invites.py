import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render

from accounts.forms import InviteUserForm
from accounts.models import Team, UserProfile


@login_required
def manage_team(request):
    team = Team.getUserTeam(request.user)
    team_users = User.objects.filter(teams=team)

    context = {
        "team": team,
        "team_users": team_users,
    }

    return render(request, "auth/manage_users.html", context)


@login_required
def invite_user(request):
    """View for inviting new users to a team"""
    if request.method == "POST":
        form = InviteUserForm(request.POST)
        if form.is_valid():
            first_name = form.cleaned_data["first_name"]
            last_name = form.cleaned_data["last_name"]
            email = form.cleaned_data["email"]

            if User.objects.filter(email=email).exists():
                messages.error(request, f"A user with email {email} already exists.")
                return redirect("manage_team")

            team = Team.getUserTeam(request.user)
            temp_password = uuid.uuid4().hex[:12]
            user = User.objects.create_user(
                username=email,
                email=email,
                password=temp_password,
                first_name=first_name,
                last_name=last_name,
                team=team,
            )

            cf = UserProfile()
            cf.is_confirmed = False
            cf.user = user
            cf.confirmation_token = str(uuid.uuid4())
            cf.save()

            cf.send_invite_email(request)

            messages.success(request, f"Invitation sent to {email} successfully.")
            return redirect("manage_team")
    else:
        form = InviteUserForm()

    return redirect("manage_team")


@login_required
def resend_invite(request, profile_id):
    profile = get_object_or_404(UserProfile, id=profile_id)
    profile.confirmation_token = str(uuid.uuid4())
    profile.save()

    profile.send_invite_email(request)

    messages.success(
        request, f"Invitation resent to {profile.user.email} successfully."
    )
    return redirect("manage_team")


@login_required
def remove_user(request, profile_id):
    profile = get_object_or_404(UserProfile, id=profile_id)
    user = profile.user

    profile.delete()
    user.delete()

    messages.success(request, f"User {user.email} has been removed.")
    return redirect("manage_team")


def accept_invite(request, token):
    """View for confirming user account from invitation link"""
    try:
        profile = UserProfile.objects.get(confirmation_token=token, is_confirmed=False)
    except UserProfile.DoesNotExist:
        messages.error(request, "Invalid or expired invitation link.")
        return redirect("login")

    if request.method == "POST":
        # Process form submission for setting password
        password1 = request.POST.get("password1")
        password2 = request.POST.get("password2")

        if password1 != password2:
            messages.error(request, "Passwords do not match.")
            return render(request, "auth/accept_invite.html", {"token": token})

        if (
            len(password1) < 8
            or not any(c.isdigit() for c in password1)
            or not any(c.isupper() for c in password1)
        ):
            messages.error(
                request,
                "Password must be at least 8 characters, include a number and an uppercase letter.",
            )
            return render(request, "auth/accept_invite.html", {"token": token})

        user = profile.user
        user.set_password(password1)
        user.save()

        profile.is_confirmed = True
        profile.confirmation_token = None
        profile.save()

        messages.success(
            request, "Your account has been successfully activated. You can now log in."
        )
        return redirect("login")

    return render(
        request, "auth/accept_invite.html", {"token": token, "user": profile.user}
    )
