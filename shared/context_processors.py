from django.conf import settings


def global_settings(request):
    return {
        "APPLICATION_NAME": settings.APPLICATION_NAME,
        "SUPPORT_EMAIL": settings.SUPPORT_EMAIL,
        "SUPPORT_TEAM_NAME": settings.SUPPORT_TEAM_NAME,
        "APPLICATION_LOGO": settings.APPLICATION_LOGO,
        "APLICATION_DOMAIN_NAME": settings.APLICATION_DOMAIN_NAME,
    }
