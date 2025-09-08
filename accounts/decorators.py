from functools import wraps

from django.conf import settings
from django.http import HttpResponseForbidden
from django.shortcuts import redirect


def is_account_verified(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.user.user_profile.is_confirmed is False:
            request.user.user_profile.send_verify_email(request)
            return redirect("must-verify")
        response = view_func(request, *args, **kwargs)
        return response

    return _wrapped_view


def admin_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("login")
        if request.user.email not in settings.ADMIN_EMAILS:
            return HttpResponseForbidden(
                "You do not have permission to access this page."
            )

        response = view_func(request, *args, **kwargs)
        return response

    return _wrapped_view
