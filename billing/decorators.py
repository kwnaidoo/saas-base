from functools import wraps

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect

from accounts.models import Team
from billing.models import Subscription


def build_error_message(request, error=None, json_response=False):
    if error is None:
        error = "I'm so sorry, but seems like your subscription has expired. Please reactive or upgrade to continue using this service."

    if json_response:
        message = {"error": error, "message": message, "status": "failed"}
        return JsonResponse(message, safe=True, status=403)

    messages.error(request, error)
    return redirect("/account/billing")


def check_team_permissions(feature=None, json_response=False):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            sub = Subscription.objects.filter(
                team=Team.getUserTeam(request.user), is_active=True
            )
            if not sub.exists():
                return build_error_message(request, json_response=json_response)

            if feature is not None:
                sub = sub.first()
                isOk, error = sub.can_access_feature(feature)
                if isOk is False:
                    return build_error_message(request, error, json_response)

            response = view_func(request, *args, **kwargs)
            return response

        return _wrapped_view

    return decorator
