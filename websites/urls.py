from django.urls import path
from django.views.generic import TemplateView

from . import views, website_forms

urlpatterns = [
    path("contact_us/", website_forms.contact_view, name="contact_us"),
    path("contact/", website_forms.contact_view, name="contact_us"),
    path("api/contact", website_forms.contact_submit, name="contact_submit"),
    # Simple dashboard route
    path("dashboard/", views.dashboard, name="dashboard"),
    # Static pages
    path("", TemplateView.as_view(template_name="main.html"), name="home"),
    path("legal/terms", TemplateView.as_view(template_name="terms.html"), name="terms"),
    path(
        "legal/privacy",
        TemplateView.as_view(template_name="privacy.html"),
        name="terms",
    ),
]
