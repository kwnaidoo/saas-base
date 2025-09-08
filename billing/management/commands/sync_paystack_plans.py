from django.core.management.base import BaseCommand

from billing.gateways.paystack import get_plans
from billing.models import SubscriptionPlan


class Command(BaseCommand):
    help = "Will import plans from Paystack"

    def handle(self, *args, **options):
        if not SubscriptionPlan.objects.filter(plan_code="trial-001").exists():
            splan = SubscriptionPlan()
            splan.frequency = "monthly"
            splan.is_active = True
            splan.plan_name = "Trial Plan"
            splan.plan_code = "trial-001"
            splan.plan_price = 0
            splan.save()

        if not SubscriptionPlan.objects.filter(plan_code="staff-plan").exists():
            splan = SubscriptionPlan()
            splan.frequency = "monthly"
            splan.is_active = True
            splan.plan_name = "Staff Plan"
            splan.plan_code = "staff-plan"
            splan.plan_price = 0
            splan.save()

        plans = get_plans()

        for plan in plans:
            if 'trending' not in plan['name'].lower():
                continue

            splan = SubscriptionPlan()
            if SubscriptionPlan.objects.filter(plan_code=plan["plan_code"]).exists():
                splan = SubscriptionPlan.objects.filter(
                    plan_code=plan["plan_code"]
                ).first()

            splan.frequency = plan["interval"]
            splan.is_active = True
            splan.plan_name = plan["name"]
            splan.plan_price = (
                plan["amount"] / 100 if plan["amount"] > 0 else plan["amount"]
            )
            splan.plan_code = plan["plan_code"]
            splan.feature_description = plan["description"]
            splan.save()
