from django.conf import settings
from django.db import models

from accounts.models import Team
from background_jobs.models import QueueTask


class ContactForm(models.Model):
    full_name = models.CharField(max_length=100, blank=False, null=False)
    message = models.CharField(max_length=500, blank=False, null=False)
    contact_number = models.CharField(max_length=15, blank=True, null=True)
    email_address = models.CharField(max_length=255, blank=False, null=False)
    date_submitted = models.DateTimeField(auto_now_add=True, null=True)

    @classmethod
    def sendEmailNotify(cls, form):
        subject = "Contact form submitted on trending topics"
        message = "The contact form was submitted on trending topics." + "<br /> <br />"
        message += "Customer: " + form.cleaned_data["full_name"] + "<br />"
        message += "Customer Email: " + form.cleaned_data["email_address"] + "<br />"
        if 'contact_number' in form.cleaned_data and form.cleaned_data['contact_number'] is not None:
            message += "Contact Number: " + form.cleaned_data["contact_number"] + "<br />"
        message += "Message: " + "<br />" + form.cleaned_data["message"]

        QueueTask.queueTask(
            {
                "subject": subject,
                "message": message,
                "to_emails": settings.ADMIN_EMAILS,
                "format": "html",
            },
            "notifications.send_email",
        )
