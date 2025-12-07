# api/models/invoice.py

import datetime
from mongoengine import (
    StringField,
    IntField,
    BooleanField,
    ReferenceField,
    DateTimeField,
)
from .base import Timestamped
from .clinic import Clinic
from .patient import Patient
from .consultation import Consultation


class Invoice(Timestamped):
    STATUS_CHOICES = (
        "draft",      # brouillon (optionnel)
        "pending",    # en attente de paiement
        "paid",       # payée
        "failed",     # paiement échoué
        "canceled",   # annulée
        "refunded",   # remboursée
    )

    clinic = ReferenceField(Clinic, required=True)
    patient = ReferenceField(Patient, required=True)
    consultation = ReferenceField(Consultation, required=False, null=True)

    number = StringField(required=True, unique=True, max_length=50)  # ex: FAC-2025-0001
    description = StringField(default="")

    amount_cents = IntField(required=True, min_value=0)  # ex: 30000 pour 300.00
    currency = StringField(default="eur")  # Stripe: EUR, USD, ...

    statusInvoice = StringField(choices=STATUS_CHOICES, default="pending")

    is_online_payment = BooleanField(default=True)

    stripe_payment_intent_id = StringField()
    stripe_checkout_session_id = StringField()

    paid_at = DateTimeField()
    due_date = DateTimeField()
    
    created_at = DateTimeField(default=datetime.datetime.utcnow)
    updated_at = DateTimeField(default=datetime.datetime.utcnow)



    meta = {
        "collection": "invoices",
        "indexes": [
            "clinic",
            "patient",
            "consultation",
            "statusInvoice",
            "number",
        ],
    }
