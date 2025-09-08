import logging
import time
import uuid

import requests
from django.conf import settings
from django.utils import timezone

from billing.models import PayAuthorization, PayStackCustomer, Subscription

logger = logging.getLogger("django")

API_ENDPOINT = "https://api.paystack.co"


def get_headers():
    return {
        "Authorization": "Bearer " + settings.PAYSTACK_API_KEY,
        "Content-Type": "application/json",
    }


def get_plans():
    result = requests.get(
        API_ENDPOINT + "/plan", params={"status": "active"}, headers=get_headers()
    )

    result = result.json()

    return result["data"]


def create_customer(user, team):
    i = 0
    customer_code = None
    while i < 3:
        try:
            i += 1
            if customer_code is None:
                payload = {
                    "email": user.username,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                }
                result = requests.post(API_ENDPOINT + f"/customer", json=payload)
                customer_code = result.json()["data"]["customer_code"]
            customer = PayStackCustomer()
            customer.user = user
            customer.team = team
            customer.customer_token = customer_code
            customer.save()
        except Exception as ex:
            logger.error(ex)


def subscribe(user, team, plan):
    i = 0
    local_ref = None
    while i < 3:
        try:
            i += 1
            if local_ref is None:
                local_ref = str(uuid.uuid4())
                payload = {
                    "amount": str(plan.plan_price * 100),
                    "currency": "ZAR",
                    "email": user.username,
                    "reference": local_ref,
                    "plan": plan.plan_code,
                    "bearer": "account",
                    "callback_url": settings.BASE_URL
                    + f"account/billing/verify/{local_ref}/",
                }
                result = requests.post(
                    API_ENDPOINT + "/transaction/initialize",
                    json=payload,
                    headers=get_headers(),
                )
                print(payload)
                data = result.json()["data"]
            auth = PayAuthorization()
            auth.team = team
            auth.plan = plan
            auth.local_reference = local_ref
            auth.remote_reference = data["reference"]
            auth.access_code = data["access_code"]
            auth.status = "PENDING"
            auth.save()
            return data["authorization_url"]
        except Exception as ex:
            logger.error(ex)

    return None


def verify_transaction(auth):
    token = auth.remote_reference
    result = requests.get(
        API_ENDPOINT + f"/transaction/verify/{token}", headers=get_headers()
    )
    data = result.json()["data"]
    success = False
    if data["status"] == "success":
        subscription_code = get_subscription_id(
            data["plan_object"]["id"], data["customer"]["id"]
        )
        if subscription_code:
            auth.status = "CONFIRMED"
            auth.save()
            Subscription.objects.filter(team=auth.team, is_active=True).update(
                is_active=False
            )
            sub = Subscription()
            sub.team = auth.team
            sub.subscription_plan = auth.plan
            sub.cancelled_on_api = False
            sub.subscription_start_date = timezone.now()
            sub.subscription_cancel_date = None
            sub.subscription_token = subscription_code
            sub.is_active = True
            sub.remote_customer_ref = data["customer"]["id"]
            sub.save()
            success = True

    return success


def get_subscription_id(plan_id, customer_id):
    i = 0
    while i < 3:
        i += 1
        try:
            params = {
                "perPage": 1,
                "plan": plan_id,
                "customer": customer_id,
            }
            result = requests.get(
                API_ENDPOINT + f"/subscription", params=params, headers=get_headers()
            )
            print(result.text)
            result = result.json()["data"]
            return result[0]["subscription_code"]
        except Exception as ex:
            time.sleep(1)
            print(ex)
    return None


def get_subscriptions(page=1):
    i = 0
    while i < 3:
        i += 1
        try:
            params = {"perPage": 50, "page": page}
            result = requests.get(
                API_ENDPOINT + f"/subscription", params=params, headers=get_headers()
            )
            result = result.json()
            return result
        except Exception as ex:
            time.sleep(1)
            print(ex)
    return []


def get_subscription_link(subscription_code):
    i = 0
    while i < 3:
        i += 1
        try:
            result = requests.get(
                API_ENDPOINT + f"/subscription/{subscription_code}/manage/link",
                headers=get_headers(),
            )
            result = result.json()["data"]
            return result["link"]
        except Exception as ex:
            time.sleep(1)
            print(ex)
    return None


def cancel_subscription(subscription_code, email_token):
    i = 0
    while i < 3:
        i += 1
        try:
            result = requests.post(
                API_ENDPOINT + f"/subscription/disable",
                json={
                    "code": subscription_code,
                    "token": email_token,
                },
                headers=get_headers(),
            )
            result = result.json()
            return result
        except Exception as ex:
            time.sleep(1)
            print(ex)
    return None
