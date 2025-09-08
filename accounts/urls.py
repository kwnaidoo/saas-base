from django.contrib.auth import views as auth_views
from django.urls import path
from django.views.generic import TemplateView

from . import users
from .views import (
    change_password,
    confirm_account,
    forms_report,
    login_view,
    logout_view,
    profile_view,
    register_view,
    resend_confirm_account,
    users_report,
)

urlpatterns = [
    path("login/", login_view, name="login"),
    path("register/", register_view, name="register"),
    path("logout/", logout_view, name="logout"),
    path(
        "password_reset/",
        auth_views.PasswordResetView.as_view(
            template_name="auth/password_reset_form.html",
            html_email_template_name="auth/emails/password_reset_email.html",
            subject_template_name="auth/emails/password_reset_subject.txt",
        ),
        name="password_reset",
    ),
    path(
        "password_reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="auth/password_reset_done.html"
        ),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="auth/password_reset_confirm.html"
        ),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="auth/password_reset_complete.html"
        ),
        name="password_reset_complete",
    ),
    path(
        "account/must-verify",
        TemplateView.as_view(template_name="auth/must_verify.html"),
        name="must-verify",
    ),
    path("account/verify/<token>/", confirm_account, name="verify-account"),
    path("account/password/change", change_password, name="change_password"),
    path("account/profile/", profile_view, name="profile"),
    path("api/account/resend-welcome", resend_confirm_account),
    path("team/members/", users.team_members, name="team_members"),
    path("team/add-member/", users.add_team_member, name="add_team_member"),
    path("team/edit-member/", users.edit_team_member, name="edit_team_member"),
    path("team/resend-invite/<user_id>/", users.resend_invite, name="resend_invite"),
    # Admin report routes
    path("admin/reports/users/", users_report, name="users_report"),
    path("admin/reports/forms/", forms_report, name="forms_report"),
]
