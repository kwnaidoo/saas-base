import uuid

from django.conf import settings
from django.contrib.auth.models import User
from django.db import models
from django.template.loader import render_to_string
from django.utils import timezone

from background_jobs.models import QueueTask


def get_protocol_and_domain(request):
    protocol = request.scheme
    domain = request.get_host()
    domain_name = domain.split(":")[0]

    return (protocol, domain_name)


class Team(models.Model):
    team_name = models.CharField(max_length=100, blank=False, null=False)
    is_active = models.BooleanField(default=True)

    # Billing address fields
    address_line1 = models.CharField(max_length=255, blank=True, null=True)
    address_line2 = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    state_province = models.CharField(max_length=100, blank=True, null=True)
    postal_code = models.CharField(max_length=20, blank=True, null=True)
    country = models.CharField(
        max_length=100, blank=True, null=True, default="South Africa"
    )

    referred_by_affiliate_code = models.CharField(max_length=100, blank=True, null=True)

    @classmethod
    def getUserTeam(cls, user):
        return user.user_profile.team


class UserProfile(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.DO_NOTHING, related_name="user_profile"
    )

    team = models.ForeignKey(Team, on_delete=models.DO_NOTHING, blank=True, null=True)
    is_confirmed = models.BooleanField(default=False)
    confirmation_token = models.CharField(max_length=155, blank=True, null=True)
    confirmation_date = models.DateTimeField(blank=True, null=True)
    confirmation_email_sent_on = models.DateTimeField(blank=True, null=True)
    is_twofactor_enabled = models.BooleanField(default=False)
    twofactor_token = models.CharField(max_length=100, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    needs_password_change = models.BooleanField(default=False)
    can_manage_team = models.BooleanField(default=False)
    affiliate_code = models.CharField(max_length=100, blank=True, null=True)
    signup_timestamp = models.DateTimeField(blank=True, null=True)

    # Contact information
    telephone = models.CharField(max_length=20, blank=True, null=True)

    def send_verify_email(self, request, force=False):
        token = str(uuid.uuid4())
        if force is False and self.confirmation_email_sent_on is not None:
            return

        try:
            protocol, domain = get_protocol_and_domain(request)
            context = {
                "name": self.user.first_name + " " + self.user.last_name,
                "token": token,
                "domain": domain,
                "protocol": protocol,
            }

            subject = "Please confirm your trending topics account"
            message = render_to_string("auth/emails/confirm_account.html", context)
            QueueTask.queueTask(
                {
                    "subject": subject,
                    "message": message,
                    "to_emails": [self.user.username],
                    "format": "html",
                },
                "notifications.send_email",
            )

            self.confirmation_token = token
            self.confirmation_email_sent_on = timezone.now()
            self.save()
        except Exception as ex:
            print(ex, flush=True)
