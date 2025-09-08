import re

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand

from accounts.models import UserProfile


class Command(BaseCommand):
    help = "Set up affiliate code for a user"

    def add_arguments(self, parser):
        parser.add_argument("--email", type=str, help="Email address of the user")

    def handle(self, *args, **options):
        # Get email from command line or prompt for it
        email = options.get("email")
        if not email:
            email = input("Enter email address of the user: ")

        # Check if the email is valid
        if not re.match(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", email):
            self.stdout.write(self.style.ERROR(f"Invalid email format: {email}"))
            return

        # Find the user
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f"User with email {email} does not exist")
            )
            return

        # Get user profile
        try:
            profile = UserProfile.objects.get(user=user)
        except UserProfile.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f"User profile for {email} does not exist")
            )
            return

        # Check if user already has an affiliate code
        if profile.affiliate_code:
            self.stdout.write(
                self.style.WARNING(
                    f"User already has an affiliate code: {profile.affiliate_code}. Do you want to replace it? (y/n)"
                )
            )
            response = input("> ")
            if response.lower() != "y":
                self.stdout.write(self.style.SUCCESS("Operation cancelled"))
                return

        # Generate a unique affiliate code
        max_attempts = 999  # Maximum 3-digit number
        for i in range(1, max_attempts + 1):
            # Format: trp + 3-digit number with leading zeros
            code = f"trp{i:03d}"

            # Check if code is unique
            if not UserProfile.objects.filter(affiliate_code=code).exists():
                # Assign the affiliate code
                profile.affiliate_code = code
                profile.save(update_fields=["affiliate_code"])

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Successfully set affiliate code {code} for user {email}"
                    )
                )
                return

        # If we reach here, we couldn't find a unique code
        self.stdout.write(
            self.style.ERROR(
                "Could not generate a unique affiliate code. All codes are in use."
            )
        )
