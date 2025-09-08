from django.conf import settings
from django.core.mail import EmailMessage

from background_jobs.models import QueueTask


def send_email(task: QueueTask):
    json_data = task.job_data
    json_data["to_emails"]
    for to_email in json_data["to_emails"]:
        email = EmailMessage(
            json_data["subject"],
            json_data["message"],
            (
                json_data["from"]
                if "from" in json_data.keys()
                else settings.DEFAULT_FROM_EMAIL
            ),
            [to_email],
        )
        email.content_subtype = json_data["format"] if "format" in json_data else "html"
        email.send()


# Removed uptime monitor specific email helper as part of template cleanup
