from django.urls import path

from . import views

urlpatterns = [
    path("account/billing/", views.billing, name="billing"),
    path("dashboard/account/billing/", views.billing),
    path("account/plan/switch/<plan_code>/", views.switch_plan, name="switch_plan"),
    path(
        "account/billing/verify/<authcode>/",
        views.verify_billing,
        name="verify-billing",
    ),
    path(
        "account/subscription/link", views.subscription_link, name="subscription-link"
    ),
    path(
        "account/affiliate-commission/",
        views.affiliate_commission_view,
        name="affiliate_commission",
    ),
    path(
        "account/affiliate-signup/",
        views.affiliate_signup_view,
        name="affiliate_signup",
    ),
]
