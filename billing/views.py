import math
import os
from PIL import Image

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from accounts.models import Team, UserProfile
from billing.gateways.paystack import (
    get_subscription_link,
    subscribe,
    verify_transaction,
)
from billing.models import (
    CreditLog,
    CreditType,
    PayAuthorization,
    Subscription,
    SubscriptionPlan,
)


@login_required(login_url="login")
def billing(request):
    messageCode = int(request.GET.get("code", 0))

    team = Team.getUserTeam(request.user)
    plans = SubscriptionPlan.objects.filter(is_active=True).all()
    error = None
    success = None

    if messageCode == 102:
        success = "Thank you! Your subscription has been successfully setup."
    elif messageCode == 103:
        error = "Oops! Apologies for the inconvenience. Seems like it's taking a little longer to get your subscription status from the payment gateway provider. We'll keep checking in the background, and update your subscription as soon as soon as possible."

    context = {
        "request": request,
        "team": team,
        "user": request.user,
        "error": error,
        "success": success,
        "plans": plans,
    }

    subscription = Subscription.objects.filter(team=team, is_active=True).first()
    context["subscription"] = subscription
    if subscription is not None:
        context["credit_usages"] = subscription.get_credit_usage_stats()
    return render(request, "billing.html", context=context)


@login_required(login_url="login")
def switch_plan(request, plan_code):
    error = "Sorry, seems like something went wrong while redirecting to the payment gateway. Please try again!"
    team = Team.getUserTeam(request.user)
    subscription = Subscription.objects.filter(team=team, is_active=True).first()

    plan = SubscriptionPlan.objects.filter(plan_code=plan_code)
    if plan.exists():
        try:
            auth_url = subscribe(request.user, team, plan.first())
            if auth_url is not None and auth_url != "":
                return redirect(auth_url)
        except Exception as ex:
            print(ex)
            pass

    plans = SubscriptionPlan.objects.filter(is_active=True).all()
    context = {
        "request": request,
        "team": team,
        "user": request.user,
        "error": error,
        "success": None,
        "plans": plans,
    }
    context["subscription"] = subscription
    return render(request, "billing.html", context=context)


def verify_billing(request, authcode):
    success = False
    try:
        auth = PayAuthorization.objects.filter(local_reference=authcode)
        if auth.exists():
            auth = auth.first()
            success = verify_transaction(auth)
    except Exception as ex:
        print(ex)

    if success:
        return redirect("/account/billing?code=102")

    return redirect("/account/billing?code=103")


def subscription_link(request):
    sub = Subscription.objects.filter(
        team=Team.getUserTeam(request.user), is_active=True
    ).first()
    link = get_subscription_link(sub.subscription_token)
    return redirect(link)


@login_required(login_url="login")
def affiliate_commission_view(request):
    # Check if the user has an affiliate code, if not redirect to signup
    user_profile = request.user.user_profile
    if not user_profile.affiliate_code:
        return redirect("affiliate_signup")

    # Get all teams that were referred by this affiliate
    referred_teams = Team.objects.filter(
        referred_by_affiliate_code=user_profile.affiliate_code
    )

    commission_data = []
    for team in referred_teams:
        # Get the team's subscription
        subscription = Subscription.objects.filter(team=team, is_active=True).first()

        # Get user profile for the team to get the business name
        team_owner = UserProfile.objects.filter(team=team, can_manage_team=True).first()

        if team_owner:
            business_name = team.team_name
            signup_date = team_owner.user.date_joined

            # Calculate commission and account status
            plan_cost = 0
            account_status = "Inactive"
            estimated_commission = 0

            if subscription:
                plan_cost = subscription.subscription_plan.plan_price
                account_status = "Active" if subscription.is_active else "Inactive"
                estimated_commission = float(plan_cost) * settings.AFFILIATE_COMMISSION

            commission_data.append(
                {
                    "business_name": business_name,
                    "signup_date": signup_date,
                    "plan_cost": plan_cost,
                    "estimated_commission": estimated_commission,
                    "account_status": account_status,
                }
            )

    # Process media kit files
    media_kit_path = os.path.join(settings.BASE_DIR, "static", "media-kit")
    image_assets = []
    other_assets = []

    image_extensions = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}

    if os.path.exists(media_kit_path):
        for filename in os.listdir(media_kit_path):
            if filename.startswith("."):  # Skip hidden files
                continue

            file_path = os.path.join(media_kit_path, filename)
            if os.path.isfile(file_path):
                name, ext = os.path.splitext(filename)
                ext_lower = ext.lower()

                if ext_lower in image_extensions:
                    # Get image dimensions
                    try:
                        with Image.open(file_path) as img:
                            width, height = img.size
                            image_assets.append(
                                {
                                    "filename": filename,
                                    "name": name,
                                    "width": width,
                                    "height": height,
                                    "dimensions": f"{width} × {height}",
                                    "extension": ext_lower[1:],  # Remove the dot
                                }
                            )
                    except Exception as e:
                        # If we can't read the image, treat it as other file
                        other_assets.append(
                            {
                                "filename": filename,
                                "name": name,
                                "extension": ext_lower[1:] if ext_lower else "unknown",
                            }
                        )
                else:
                    # Non-image file
                    other_assets.append(
                        {
                            "filename": filename,
                            "name": name,
                            "extension": ext_lower[1:] if ext_lower else "unknown",
                        }
                    )

    context = {
        "commission_data": commission_data,
        "affiliate_code": user_profile.affiliate_code,
        "commission_rate": settings.AFFILIATE_COMMISSION * 100,
        "request": request,
        "user": request.user,
        "team": Team.getUserTeam(request.user),
        "image_assets": image_assets,
        "other_assets": other_assets,
    }

    return render(request, "affiliate_commission.html", context)


@login_required(login_url="login")
def affiliate_signup_view(request):
    user_profile = request.user.user_profile

    # If user already has an affiliate code, redirect to commission page
    if user_profile.affiliate_code:
        return redirect("affiliate_commission")

    if request.method == "POST":
        # User agreed to terms, generate affiliate code
        if request.POST.get("agree_terms") == "on":
            # Generate a unique affiliate code using the same logic as the command
            max_attempts = 999
            for i in range(1, max_attempts + 1):
                code = f"trp{i:03d}"

                # Check if code is unique
                if not UserProfile.objects.filter(affiliate_code=code).exists():
                    # Assign the affiliate code
                    user_profile.affiliate_code = code
                    user_profile.save(update_fields=["affiliate_code"])

                    # Redirect to commission page
                    return redirect("affiliate_commission")

            # If we couldn't generate a code, show error
            context = {
                "error": "Unable to generate affiliate code. Please contact support.",
                "request": request,
                "user": request.user,
                "team": Team.getUserTeam(request.user),
            }
        else:
            # User didn't agree to terms
            context = {
                "error": "You must agree to the terms and conditions to become an affiliate.",
                "request": request,
                "user": request.user,
                "team": Team.getUserTeam(request.user),
            }
    else:
        # GET request, show the signup form
        context = {
            "request": request,
            "user": request.user,
            "team": Team.getUserTeam(request.user),
        }

    return render(request, "affiliate_signup.html", context)
