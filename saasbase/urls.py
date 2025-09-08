from django.urls import include, path

urlpatterns = [
    # Include core app URLs
    path("", include("accounts.urls")),
    path("", include("billing.urls")),
    path("", include("websites.urls")),
]
