from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from accounts.models import UserProfile
from background_jobs.models import QueueTask
from billing.gateways.paystack import cancel_subscription, get_subscriptions
from billing.models import Subscription


class Command(BaseCommand):
    help = "Will cancel all subscriptions that are no longer active"

    def cancel_expired_plans(self):
        subs = Subscription.objects.filter(
            subscription_cancel_date__lte=timezone.now(), is_active=True
        )
        for sub in subs:
            sub.is_active = False
            sub.save()

            if sub.subscription_plan.is_trial_plan:
                try:
                    profiles = UserProfile.objects.filter(team=sub.team)

                    users = []
                    if len(profiles) == 1:
                        users.append(profiles[0].user)
                    else:
                        for p in profiles:
                            if p.can_manage_team:
                                users.append(p.user)

                    if len(users) > 0:
                        for user in users:
                            print(f"Sending expiry email to {user.first_name}...")
                            message = render_to_string(
                                "auth/emails/subscription_expired.html",
                                {
                                    "first_name": user.first_name,
                                    "last_name": user.last_name,
                                },
                            )
                            subject = f"Your {settings.APPLICATION_NAME} subscription as expired"

                            # Create queue task for sending email
                            QueueTask.queueTask(
                                {
                                    "to_emails": [user.email],
                                    "subject": subject,
                                    "message": message,
                                    "format": "html",
                                },
                                "notifications.send_email",
                            )
                except Exception as ex:
                    print(ex)

    def handle(self, *args, **options):
        page = 0
        hasSubs = True

        self.cancel_expired_plans()

        while hasSubs:
            hasSubs = False
            page += 1
            print(f"Syncing page: {page}")
            subscriptions = get_subscriptions(page)
            if len(subscriptions) > 0:
                hasSubs = True

            if hasSubs and subscriptions["meta"]["pageCount"] <= page:
                hasSubs = False

            for sub in subscriptions["data"]:
                try:
                    if sub["status"] == "active":
                        email_token = sub["email_token"]
                        subscription_code = sub["subscription_code"]

                        has_local = Subscription.objects.filter(
                            subscription_token=subscription_code, is_active=True
                        ).exists()

                        if has_local is False:
                            createdAt = parse_datetime(sub["createdAt"])
                            one_hour_ago = timezone.now() - timedelta(hours=24)
                            if createdAt > one_hour_ago:
                                has_local = True
                                print(
                                    f"{subscription_code} is a new subscriber. Not touching them for now."
                                )

                        if has_local is False:
                            print(
                                f"We need to cancel: {subscription_code} because there's no local subscription."
                            )
                            cancel_subscription(subscription_code, email_token)
                    elif sub["status"] in ("cancelled", "non-renewing"):

                        cancel_date = parse_datetime(
                            sub["most_recent_invoice"]["period_end"]
                        )
                        subscription_code = sub["subscription_code"]
                        local_sub = Subscription.objects.filter(
                            subscription_token=subscription_code
                        )
                        if local_sub.exists():
                            print(
                                f"Subscriber scheduled for cancellation {sub['subscription_code']} because cancelled in the API."
                            )
                            local_sub = local_sub.first()
                            local_sub.subscription_cancel_date = cancel_date
                            local_sub.cancelled_on_api = True
                            local_sub.save()
                    else:
                        print(sub)

                except Exception as ex:
                    print(ex)
