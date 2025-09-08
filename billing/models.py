from typing import Tuple

from django.contrib.auth.models import User
from django.db import models
from django.db.models import Sum
from django.utils import timezone

from accounts.models import Team, UserProfile


class AppFeatures(models.TextChoices):
    IMAGE_GEN = "IMAGE_GEN", "Image Generator"
    TEAM_MATES = "TEAM_MATES", "Team Mates"


def get_feature_rate_limits():
    return {
        "trial": {
            AppFeatures.TEAM_MATES: 0,
            AppFeatures.IMAGE_GEN: 5,
        },
        "starter": {
            AppFeatures.TEAM_MATES: 0,
            AppFeatures.IMAGE_GEN: 0,
        },
        "pro": {
            AppFeatures.TEAM_MATES: 5,
            AppFeatures.IMAGE_GEN: 100,
        },
        "enterprise": {
            AppFeatures.TEAM_MATES: 5,
            AppFeatures.IMAGE_GEN: 500,
        },
        "staff": {
            AppFeatures.TEAM_MATES: 50,
            AppFeatures.IMAGE_GEN: 1000,
        },
    }


def get_features_plan_can_use():
    all_allowed = [AppFeatures.IMAGE_GEN]
    return {
        "trial": all_allowed,
        "starter": [],
        "pro": all_allowed
        + [
            AppFeatures.TEAM_MATES,
        ],
        "enterprise": all_allowed
        + [
            AppFeatures.TEAM_MATES,
        ],
        "staff": all_allowed
        + [
            AppFeatures.TEAM_MATES,
        ],
    }


class PlanBillingFrequencyTypes(models.TextChoices):
    MONTHLY = "MONTHLY", "MONTHLY"
    YEARLY = "YEARLY", "YEARLY"
    ONCE_OFF = "ONCE_OFF", "ONCE_OFF"
    WEEKLY = "WEEKLY", "WEEKLY"


class EventTypes(models.TextChoices):
    CANCELLED = "CANCELLED", "CANCELLED"
    UPDATED = "UPDATED", "UPDATED"
    PAUSED = "PAUSED", "PAUSED"
    ACTIVATED = "ACTIVATED", "ACTIVATED"
    CHARGED = "CHARGED", "CHARGED"


class CreditType(models.TextChoices):
    AI_IMAGE_CREDIT = "AI_IMAGE_CREDIT", "AI_IMAGE_CREDIT"
    AI_TEXT_CREDIT = "AI_TEXT_CREDIT", "AI_TEXT_CREDIT"
    PAGE_AUDIT = "PAGE_AUDIT", "PAGE_AUDIT"


class SubscriptionPlan(models.Model):
    plan_name = models.CharField(max_length=100)
    plan_price = models.DecimalField(decimal_places=2, max_digits=18)
    plan_code = models.CharField(max_length=155, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    frequency = models.CharField(
        max_length=30, choices=PlanBillingFrequencyTypes.choices
    )
    feature_description = models.CharField(max_length=255, null=True, blank=True)

    def is_trial_plan(self):
        return self.plan_code == "trial-001"

    def is_staff_plan(self):
        return self.plan_code == "staff-plan"

    def must_hide_pan(self):
        return self.is_trial_plan() or self.is_staff_plan()

    def get_price_in_rands(self):
        return self.plan_price

    def get_friendly_frequency(self):
        if self.frequency.lower() == PlanBillingFrequencyTypes.MONTHLY.lower():
            return "/ month"
        elif self.frequency.lower() == PlanBillingFrequencyTypes.YEARLY.lower():
            return "/ year"
        elif self.frequency.lower() == PlanBillingFrequencyTypes.WEEKLY.lower():
            return "/ week"
        elif self.frequency.lower() == PlanBillingFrequencyTypes.ONCE_OFF.lower():
            return "/ once-off"


class Subscription(models.Model):
    team = models.ForeignKey(Team, on_delete=models.PROTECT)
    subscription_token = models.CharField(max_length=155, blank=False, null=False)
    subscription_start_date = models.DateTimeField(blank=False, null=False)
    subscription_cancel_date = models.DateTimeField(blank=True, null=True)
    cancelled_on_api = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    subscription_plan = models.ForeignKey(
        SubscriptionPlan, on_delete=models.PROTECT, null=True, blank=True
    )
    remote_customer_ref = models.CharField(max_length=255, blank=True, null=True)

    def can_access_feature(self, feature) -> Tuple[bool, str]:
        error_message = "Sorry, seems like this feature is not available on your current plan. Please upgrade to a higher plan."
        plan_name = self.subscription_plan.plan_name.lower()
        features = get_features_plan_can_use()
        allowed = False

        for plan, feature_list in features.items():
            if plan in plan_name and feature in feature_list:
                allowed = True
                error_message = None
                break

        if allowed:
            rates = get_feature_rate_limits()
            feature_rates = {}

            for name, lm in rates.items():
                if name in plan_name:
                    feature_rates = lm
                    break

            if feature in feature_rates.keys():
                allowed, error_message = self.has_enough_credits(feature_rates, feature)

        return allowed, error_message

    def has_enough_credits(self, feature_rates, feature):
        max = feature_rates[feature]
        suffix = ""
        team_total = 0

        if feature == AppFeatures.TEAM_MATES:
            team_total = UserProfile.objects.filter(team=self.team).count()
            suffix = " team mates. Please upgrade your plan or contact us for further assistance."
        elif feature == AppFeatures.IMAGE_GEN:
            team_total = CreditLog.get_total_credits_used(
                self.team, CreditType.AI_IMAGE_CREDIT
            )
            suffix = " image generations for the month."

        if team_total < max:
            return True, None
        else:
            return False, f"Sorry, you reached your account limit of {max} {suffix}"

    def get_credit_usage_stats(self):
        plan_name = self.subscription_plan.plan_name.lower()

        rates = get_feature_rate_limits()
        feature_rates = {}

        for name, lm in rates.items():
            if name in plan_name:
                feature_rates = lm
                break

        usage_stats = []
        for feature, limit in feature_rates.items():
            if limit > 0 and limit < 999999:
                usage_stats.append(
                    self.get_credit_usage_stats_for_feature(feature, limit)
                )

        return usage_stats

    def get_credit_usage_stats_for_feature(self, feature, max):
        team_total = 0

        if feature == AppFeatures.TEAM_MATES:
            team_total = UserProfile.objects.filter(team=self.team).count()
        elif feature == AppFeatures.IMAGE_GEN:
            team_total = CreditLog.get_total_credits_used(
                self.team, CreditType.AI_IMAGE_CREDIT
            )

        return {
            "feature": feature.label,
            "maximum": max,
            "current_usage": team_total,
            "percentage": 100 - round((max - team_total / max), 2),
        }


class SubscriptionLog(models.Model):
    subscription = models.ForeignKey(Subscription, on_delete=models.PROTECT)
    event_type = models.CharField(
        max_length=50, choices=EventTypes.choices, blank=False, null=False
    )
    amount = models.DecimalField(decimal_places=2, max_digits=18)
    notes = models.CharField(max_length=255)
    event_date_time = models.DateTimeField(blank=False, null=False)


class PayStackCustomer(models.Model):
    team = models.ForeignKey(Team, on_delete=models.PROTECT)
    user = models.ForeignKey(User, on_delete=models.PROTECT)
    customer_token = models.CharField(max_length=155)


class PayAuthorization(models.Model):
    team = models.ForeignKey(Team, on_delete=models.PROTECT)
    plan = models.ForeignKey(
        SubscriptionPlan, on_delete=models.PROTECT, blank=True, null=True
    )
    local_reference = models.CharField(max_length=155)
    remote_reference = models.CharField(max_length=155)
    access_code = models.CharField(max_length=155)
    status = models.CharField(max_length=20, default="PENDING")


class CreditLog(models.Model):
    team = models.ForeignKey(Team, on_delete=models.PROTECT)
    number_of_credits_used = models.IntegerField(default=0)
    number_of_credits_loaded = models.IntegerField(default=0)
    date_dt = models.DateTimeField(blank=False, null=False)
    date_no_time = models.DateField(blank=False, null=False)
    credit_type = models.CharField(max_length=20, choices=CreditType.choices)

    class Meta:
        indexes = [
            models.Index(
                "team", "credit_type", "date_no_time", name="team_credit_type_date_idx"
            ),
        ]

    @classmethod
    def get_total_credits_used(
        cls, team, credit_type=None, start_date=None, end_date=None
    ):
        end_date = timezone.now().date() if end_date is None else end_date
        start_date = (
            timezone.now().replace(day=1).date() if start_date is None else start_date
        )

        return (
            CreditLog.objects.filter(
                team=team,
                credit_type=credit_type,
                date_no_time__gte=start_date,
                date_no_time__lte=end_date,
            ).aggregate(total=Sum("number_of_credits_used"))["total"]
            or 0
        )
