from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.contrib.auth.models import User

from billing.models import Subscription, SubscriptionPlan, EventTypes, SubscriptionLog
from accounts.models import UserProfile, Team


class Command(BaseCommand):
    help = "Moves a user to staff plan by canceling active subscriptions and adding a new staff plan subscription"

    def add_arguments(self, parser):
        parser.add_argument(
            "email", type=str, help="Email address of the user to move to staff plan"
        )

    def handle(self, *args, **options):
        email = options["email"]

        # Find the user by email
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise CommandError(f"User with email {email} does not exist")

        # Get the user profile and team
        try:
            user_profile = UserProfile.objects.get(user=user)
            team = user_profile.team
        except UserProfile.DoesNotExist:
            raise CommandError(f"User profile for {email} does not exist")

        if not team:
            raise CommandError(f"User {email} does not have an associated team")

        self.stdout.write(
            self.style.SUCCESS(
                f"Found user: {user.first_name} {user.last_name} ({email})"
            )
        )
        self.stdout.write(self.style.SUCCESS(f"Team: {team.team_name}"))

        # Find active subscriptions for the team
        active_subscriptions = Subscription.objects.filter(team=team, is_active=True)

        # Cancel all active subscriptions
        for subscription in active_subscriptions:
            self.stdout.write(
                f"Canceling subscription: {subscription.subscription_token} (Plan: {subscription.subscription_plan.plan_name})"
            )

            # Mark subscription as cancelled
            subscription.is_active = False
            subscription.subscription_cancel_date = timezone.now()
            subscription.save()

            # Create subscription log entry for cancellation
            SubscriptionLog.objects.create(
                subscription=subscription,
                event_type=EventTypes.CANCELLED,
                amount=subscription.subscription_plan.plan_price,
                notes=f"Cancelled as part of move to staff plan for {email}",
                event_date_time=timezone.now(),
            )

        # Find the staff plan
        try:
            staff_plan = SubscriptionPlan.objects.get(plan_code="staff-plan")
        except SubscriptionPlan.DoesNotExist:
            raise CommandError("Staff plan does not exist in the system")

        # Create new staff subscription
        new_subscription = Subscription.objects.create(
            team=team,
            subscription_token=f"staff-{team.id}-{timezone.now().timestamp()}",
            subscription_start_date=timezone.now(),
            is_active=True,
            subscription_plan=staff_plan,
        )

        # Create subscription log entry for new subscription
        SubscriptionLog.objects.create(
            subscription=new_subscription,
            event_type=EventTypes.ACTIVATED,
            amount=staff_plan.plan_price,
            notes=f"Staff plan activated for {email}",
            event_date_time=timezone.now(),
        )

        self.stdout.write(
            self.style.SUCCESS(f"Successfully moved {email} to staff plan")
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"New subscription token: {new_subscription.subscription_token}"
            )
        )
