# api/services/payments.py

from datetime import datetime
from django.conf import settings

from api.models.invoice import Invoice
from api.models.payment import Payment
from api.services.stripe_service import StripeService


def generate_invoice_number() -> str:
    """
    Génère un numéro de facture (tu peux faire plus sophistiqué si tu veux).
    """
    from uuid import uuid4
    return f"FAC-{uuid4().hex[:8].upper()}"


def create_invoice_for_consultation(consultation, description: str = "") -> Invoice:
    """
    Crée une facture 'pending' pour une consultation si elle n'existe pas déjà.
    Montant basé sur le tarif du médecin (duree_consultation / tarif_consultation).
    """
    # Si une facture existe déjà pour cette consultation, on la réutilise
    existing = Invoice.objects(consultation=consultation).first()
    if existing:
        return existing

    # 💰 Montant = tarif du médecin (en euros) -> converti en centimes
    # (adapté à ton modèle: consultation.doctor.tarif_consultation)
    amount_cents = (consultation.doctor.tarif_consultation or 0) * 100

    invoice = Invoice(
        clinic=consultation.doctor.clinic,
        patient=consultation.patient,
        consultation=consultation,
        number=generate_invoice_number(),
        description=description or f"Consultation {consultation.id}",
        amount_cents=amount_cents,
        currency=getattr(settings, "STRIPE_CURRENCY", "eur"),
        statusInvoice="pending",            # ⚠️ champ 'status' (pas 'statusInvoice')
        is_online_payment=True,
    )
    invoice.save()
    return invoice


def create_checkout_session_for_invoice(
    invoice: Invoice,
    success_url: str,
    cancel_url: str,
) -> tuple[Invoice, str]:
    stripe_service = StripeService(clinic=invoice.clinic)

    invoice, checkout_url = stripe_service.create_checkout_session_for_invoice(
        invoice=invoice,
        success_url=success_url,
        cancel_url=cancel_url,
    )

    Payment(
        invoice=invoice,
        amount_cents=invoice.amount_cents,
        currency=invoice.currency,
        provider="stripe",
        statusPayment="created",
        stripe_payment_intent_id=invoice.stripe_payment_intent_id,
    ).save()

    return invoice, checkout_url
