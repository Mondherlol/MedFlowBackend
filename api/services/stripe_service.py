# api/services/stripe_service.py

import stripe
from django.conf import settings
from api.models.clinic import Clinic

class StripeService:
    """
    Service Stripe multi-clinique.
    - Choisit la bonne api_key selon la clinique
    - Expose des méthodes : create_checkout_session, verify_webhook, etc.
    """

    def __init__(self, clinic: Clinic | None = None):
        self.clinic = clinic

        # 🔹 Cas PFE simple: 1 seul compte global
        if clinic is None or not getattr(clinic, "stripe", None) or not clinic.stripe.enabled:
            self.api_key = settings.STRIPE_SECRET_KEY
            self.webhook_secret = settings.STRIPE_WEBHOOK_SECRET
        else:
            # 🔹 Cas multi-clinique: on lit la config stripe de la clinique
            self.api_key = clinic.stripe.secret_key
            self.webhook_secret = clinic.stripe.webhook_secret

        stripe.api_key = self.api_key

    def create_checkout_session_for_invoice(self, invoice, success_url: str, cancel_url: str):
        session = stripe.checkout.Session.create(
            mode="payment",
            payment_method_types=["card"],
            line_items=[
                {
                    "price_data": {
                        "currency": invoice.currency,
                        "unit_amount": invoice.amount_cents,
                        "product_data": {
                            "name": invoice.description or invoice.number,
                        },
                    },
                    "quantity": 1,
                }
            ],
            success_url=success_url + "?session_id={CHECKOUT_SESSION_ID}",
            cancel_url=cancel_url,
            metadata={
                "invoice_id": str(invoice.id),
                "clinic_id": str(invoice.clinic.id),
            },
        )

        invoice.stripe_checkout_session_id = session["id"]
        invoice.stripe_payment_intent_id = session.get("payment_intent")
        invoice.save()
        return invoice, session["url"]

    def verify_webhook(self, payload: bytes, sig_header: str):
        """
        Vérifie et retourne l'event Stripe.
        """
        return stripe.Webhook.construct_event(
            payload=payload,
            sig_header=sig_header,
            secret=self.webhook_secret,
        )
        
    def retrieve_session(self, session_id: str):
        """
        Récupère une session Checkout Stripe.
        """
        return stripe.checkout.Session.retrieve(session_id)
