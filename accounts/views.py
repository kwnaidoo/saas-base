import re
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from accounts.models import Team, UserProfile
from billing.models import Subscription, SubscriptionPlan

from .decorators import admin_required
from .forms import CustomPasswordChangeForm, ProfileUpdateForm, TeamBillingForm


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None and user.user_profile.is_active is False:
            messages.error(
                request, "Sorry, but your administrator has disabled your account."
            )
        elif user is not None:
            login(request, user)
            if user.user_profile.needs_password_change:
                return redirect("change_password")
            return redirect("dashboard")
        else:
            messages.error(request, "Invalid username or password.")

    return render(request, "auth/login.html")


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    context = {}
    # Get affid from query parameter if present
    affid = request.GET.get("affid")
    if affid:
        context["affid"] = affid
        # For debugging
        print(f"Affiliate code found in URL: {affid}", flush=True)

    if request.method == "POST":
        email = request.POST.get("email")
        password1 = request.POST.get("password1")
        password2 = request.POST.get("password2")
        full_name = request.POST.get("name")
        team_name = request.POST.get("team_name")
        username = email
        # Get affiliate code from form or cookies
        affiliate_code = request.POST.get("affiliate_code")

        # Debug form submission
        print(f"Form affiliate_code value: {affiliate_code}", flush=True)

        # If no code in form, check cookies
        if not affiliate_code and request.COOKIES.get("affiliate_code"):
            affiliate_code = request.COOKIES.get("affiliate_code")
            print(f"Found affiliate_code in cookie: {affiliate_code}", flush=True)

        # Preserve form data in context
        context = {
            "email": email,
            "name": full_name,
            "team_name": team_name,
            "affid": affiliate_code,
        }

        # Password validation
        if password1 != password2:
            messages.error(request, "Passwords do not match.")
            return render(request, "auth/register.html", context)

        # Check password length
        if len(password1) < 8:
            messages.error(request, "Password must be at least 8 characters long.")
            return render(request, "auth/register.html", context)

        # Check for at least one digit
        if not re.search(r"\d", password1):
            messages.error(request, "Password must include at least one number.")
            return render(request, "auth/register.html", context)

        # Check for at least one uppercase letter
        if not re.search(r"[A-Z]", password1):
            messages.error(
                request, "Password must include at least one uppercase letter."
            )
            return render(request, "auth/register.html", context)

        # Other validations
        if not team_name:
            messages.error(
                request,
                "Oops! Please tell us the name of your company or team. This can be anything of your choosing. We use this when inviting additional users into your account.",
            )
            return render(request, "auth/register.html", context)

        if not full_name:
            messages.error(request, "Oops! Please tell us your name?")
            return render(request, "auth/register.html", context)

        if User.objects.filter(username=username).exists():
            messages.error(request, "Email already exists.")
            return render(request, "auth/register.html", context)

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already in use.")
            return render(request, "auth/register.html", context)

        try:
            # Validate affiliate code if present
            if affiliate_code:
                # Log for debugging
                print(f"Received affiliate code: {affiliate_code}", flush=True)

                # Check if a profile with this affiliate code exists
                affiliate_profile = UserProfile.objects.filter(
                    affiliate_code=affiliate_code
                ).first()
                if affiliate_profile:
                    print(
                        f"Valid affiliate code for user: {affiliate_profile.user.email}",
                        flush=True,
                    )
                else:
                    print(
                        f"Invalid affiliate code: {affiliate_code} - no matching profile found",
                        flush=True,
                    )
                    affiliate_code = None  # Invalid affiliate code, don't use it

            user = User.objects.create_user(
                username=username, email=email, password=password1
            )
            full_name = full_name.split(" ")
            if len(full_name) > 1:
                user.first_name = full_name[0]
                user.last_name = " ".join(full_name[1:])
            else:
                user.first_name = full_name[0]
                user.last_name = ""

            user.save()
            messages.success(
                request, "Account created successfully. You can now log in."
            )

            t = Team()
            t.team_name = team_name
            t.is_active = True
            # Set the affiliate code if valid
            if affiliate_code:
                t.referred_by_affiliate_code = affiliate_code
            t.save()

            cf = UserProfile()
            cf.is_confirmed = False
            cf.user = user
            cf.team = t
            cf.is_active = True
            cf.needs_password_change = False
            cf.can_manage_team = True
            cf.confirmation_token = str(uuid.uuid4())
            cf.signup_timestamp = timezone.now()
            cf.save()

            if "trendingtopics.co.za" in email:
                sub = Subscription()
                sub.team = t
                sub.subscription_plan = SubscriptionPlan.objects.filter(
                    plan_code="staff-plan"
                ).first()
                sub.is_active = True
                sub.subscription_token = "staff-plan"
                sub.cancelled_on_api = False
                sub.subscription_cancel_date = None
                sub.subscription_start_date = timezone.now()
                sub.save()
            else:
                sub = Subscription()
                sub.team = t
                sub.subscription_plan = SubscriptionPlan.objects.filter(
                    plan_code="trial-001"
                ).first()
                sub.is_active = True
                sub.subscription_token = "trial"
                sub.cancelled_on_api = False
                sub.subscription_cancel_date = None
                sub.subscription_start_date = timezone.now()
                sub.subscription_cancel_date = timezone.now() + timedelta(days=15)
                sub.save()

            return redirect("login")
        except Exception as e:
            messages.error(request, f"Error creating account: {e}")
            return render(request, "auth/register.html", context)

    return render(request, "auth/register.html", context)


def logout_view(request):
    logout(request)
    return redirect("login")


def confirm_account(request, token):
    show_resend_btn = False
    message = ""
    profile = UserProfile.objects.filter(confirmation_token=token)
    if not profile.exists():
        show_resend_btn = True
        if request.user:
            message = "Oops! sorry, seems like your verification token has expired. Please re-request one below."
        else:
            message = "Oops! sorry, seems like your verification token has expired. Please re-login and click on the 'resend email' button when asked to verify your account."

    else:
        profile = profile.first()
        profile.confirmation_date = timezone.now()
        profile.is_confirmed = True
        profile.save()
        message = "Thank you! Your account has been successfully confirmed, you now have full access to all features available on your account."

    return render(
        request,
        "auth/verify_landing.html",
        {"request": request, "show_resend_btn": show_resend_btn, "message": message},
    )


def resend_confirm_account(request):
    request.user.user_profile.send_verify_email(request, True)
    return JsonResponse(
        {"success": True, "message": "Success! Please check your email."}, status=200
    )


@login_required
def change_password(request):
    if request.method == "POST":
        form = CustomPasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)

            messages.success(request, "Your password was successfully updated!")

            return redirect("dashboard")
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, error)
    else:
        form = CustomPasswordChangeForm(request.user)

    return render(
        request, "auth/change_password.html", {"form": form, "request": request}
    )


@login_required
def profile_view(request):
    user = request.user
    profile = user.user_profile
    team = Team.getUserTeam(user)
    can_manage_team = profile.can_manage_team

    if request.method == "POST":
        form = ProfileUpdateForm(request.POST, instance=profile, user=user)

        # Only process team billing form if user has permission
        if can_manage_team:
            team_form = TeamBillingForm(request.POST, instance=team)
            team_valid = team_form.is_valid()
        else:
            team_valid = True  # No team form to validate if user can't manage team

        if form.is_valid() and team_valid:
            form.save()

            # Save team billing info if user has permission
            if can_manage_team:
                team_form.save()

            # Update session if password was changed
            if form.cleaned_data.get("current_password") and form.cleaned_data.get(
                "new_password1"
            ):
                update_session_auth_hash(request, user)
                messages.success(
                    request, "Your profile has been updated, including your password."
                )
            else:
                messages.success(
                    request, "Your profile information has been updated successfully."
                )

            return redirect("profile")
    else:
        form = ProfileUpdateForm(instance=profile, user=user)
        if can_manage_team:
            team_form = TeamBillingForm(instance=team)
        else:
            team_form = None

    # Check if user is admin
    is_admin = user.email in settings.ADMIN_EMAILS

    context = {
        "form": form,
        "team_form": team_form,
        "request": request,
        "team": team,
        "can_manage_team": can_manage_team,
        "is_admin": is_admin,
    }

    return render(request, "auth/profile.html", context)


@login_required
@admin_required
def users_report(request):
    """
    Admin view that shows a report of all users in the system, their teams, and subscription plans.
    Only accessible by users with email in settings.ADMIN_EMAILS.
    """
    from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator

    # Get all users with their profiles, teams, and subscriptions
    users = User.objects.all().order_by("date_joined")

    user_data = []
    for user in users:
        try:
            profile = user.user_profile
            team = profile.team

            # Get subscription information
            subscription = None
            subscription_plan = "None"
            if team:
                subscription = Subscription.objects.filter(
                    team=team, is_active=True
                ).first()
                if subscription and subscription.subscription_plan:
                    subscription_plan = subscription.subscription_plan.plan_name

            user_data.append(
                {
                    "user": user,
                    "profile": profile,
                    "team": team,
                    "subscription_plan": subscription_plan,
                    "subscription": subscription,
                }
            )
        except Exception as e:
            # Handle cases where user might not have a profile
            user_data.append(
                {
                    "user": user,
                    "profile": None,
                    "team": None,
                    "subscription_plan": "Error: " + str(e),
                    "subscription": None,
                }
            )

    # Pagination
    paginator = Paginator(user_data, 25)  # Show 25 users per page
    page = request.GET.get("page")

    try:
        paginated_users = paginator.page(page)
    except PageNotAnInteger:
        # If page is not an integer, deliver first page
        paginated_users = paginator.page(1)
    except EmptyPage:
        # If page is out of range, deliver last page
        paginated_users = paginator.page(paginator.num_pages)

    context = {
        "user_data": paginated_users,
        "request": request,
    }

    return render(request, "auth/admin/users_report.html", context)


@login_required
@admin_required
def forms_report(request):
    """
    Admin view that shows a report of contact forms submitted in the system.
    Only accessible by users with email in settings.ADMIN_EMAILS.
    """
    from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator

    from websites.models import ContactForm

    # Get all contact form submissions, ordered by newest first
    contact_forms = ContactForm.objects.all().order_by("-date_submitted")

    # Pagination
    paginator = Paginator(contact_forms, 25)  # Show 25 entries per page
    page = request.GET.get("page")

    try:
        paginated_forms = paginator.page(page)
    except PageNotAnInteger:
        # If page is not an integer, deliver first page
        paginated_forms = paginator.page(1)
    except EmptyPage:
        # If page is out of range, deliver last page
        paginated_forms = paginator.page(paginator.num_pages)

    context = {
        "request": request,
        "contact_forms": paginated_forms,
    }

    return render(request, "auth/admin/forms_report.html", context)
