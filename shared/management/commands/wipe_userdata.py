import sys

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Team, UserProfile
from billing.models import (
    CreditLog,
    PayAuthorization,
    PayStackCustomer,
    Subscription,
    SubscriptionLog,
)
from websites.models import ContactForm, ShortLink, ShortLinkStat


class Command(BaseCommand):
    help = "Wipes all user data while preserving business ideas and subscription plans"

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Force deletion without confirmation",
        )

    def handle(self, *args, **options):
        if not options["force"]:
            self.stdout.write(
                self.style.WARNING(
                    "WARNING: This will permanently delete ALL user data, including users, profiles, "
                    "teams, subscriptions, and credit logs.\n"
                    "Business ideas and subscription plans will be preserved.\n"
                    "Are you sure you want to continue?"
                )
            )
            self.stdout.write(self.style.WARNING('Type "yes i am sure" to continue: '))

            confirmation = input()
            if confirmation.lower() != "yes i am sure":
                self.stdout.write(self.style.ERROR("Operation cancelled. Exiting..."))
                sys.exit(0)

        try:
            with transaction.atomic():
                # Display counts before deletion
                self.stdout.write(
                    self.style.NOTICE("Deleting contact forms records...")
                )
                ContactForm.objects.all().delete()

                self.stdout.write(
                    self.style.NOTICE("Deleting contact forms records...")
                )
                ContactForm.objects.all().delete()

                # Delete everything in correct dependency order
                self.stdout.write(
                    self.style.NOTICE("Deleting Shortlink stats records...")
                )
                ShortLinkStat.objects.all().delete()

                self.stdout.write(self.style.NOTICE("Deleting Shortlink records..."))
                ShortLink.objects.all().delete()

                # Uptime monitor data removed in SaaS template

                # Delete everything in correct dependency order
                self.stdout.write(
                    self.style.NOTICE("Deleting SubscriptionLog records...")
                )
                SubscriptionLog.objects.all().delete()

                self.stdout.write(self.style.NOTICE("Deleting CreditLog records..."))
                CreditLog.objects.all().delete()

                self.stdout.write(
                    self.style.NOTICE("Deleting PayAuthorization records...")
                )
                PayAuthorization.objects.all().delete()

                self.stdout.write(
                    self.style.NOTICE("Deleting PayStackCustomer records...")
                )
                PayStackCustomer.objects.all().delete()

                self.stdout.write(self.style.NOTICE("Deleting Subscription records..."))
                Subscription.objects.all().delete()

                # Delete user profiles before users
                self.stdout.write(self.style.NOTICE("Deleting UserProfile records..."))
                UserProfile.objects.all().delete()

                # Delete teams
                self.stdout.write(self.style.NOTICE("Deleting Team records..."))
                Team.objects.all().delete()

                # Delete users last
                self.stdout.write(self.style.NOTICE("Deleting User records..."))
                User.objects.all().delete()

                self.stdout.write(
                    self.style.SUCCESS(
                        "Successfully wiped all user data while preserving business ideas and subscription plans"
                    )
                )
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error during deletion: {str(e)}"))
            raise
