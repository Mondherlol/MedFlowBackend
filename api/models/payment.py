# api/models/payment.py

from mongoengine import (
    StringField,
    IntField,
    ReferenceField,
    DictField,
)
from .base import Timestamped
from .invoice import Invoice


class Payment(Timestamped):
    STATUS_CHOICES = (
        "created",
        "succeeded",
        "failed",
        "refunded",
    )

    invoice = ReferenceField(Invoice, required=True)

    amount_cents = IntField(required=True, min_value=0)
    currency = StringField(default="eur")

    provider = StringField(default="stripe")  # stripe / offline / autre
    statusPayment = StringField(choices=STATUS_CHOICES, default="created")

    stripe_event_id = StringField()
    stripe_payment_intent_id = StringField()
    stripe_charge_id = StringField()

    raw_payload = DictField()    # on peut stocker l’event Stripe pour audit
    error_message = StringField()

    meta = {
        "collection": "payments",
        "indexes": ["invoice", "statusPayment", "provider"],
    }
