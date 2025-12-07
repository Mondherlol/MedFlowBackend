# api/serializers/payment.py

from rest_framework import serializers
from api.models.payment import Payment
from api.serializers.invoice import InvoiceMiniSerializer
from rest_framework import serializers

class StripeWebhookSerializer(serializers.Serializer):
    payload = serializers.CharField(required=False)


class PaymentMiniSerializer(serializers.Serializer):
    def to_representation(self, obj: Payment):
        return {
            "id": str(obj.id),
            "statusPayment": obj.statusPayment,                 # created / succeeded / failed / refunded
            "amount": obj.amount_cents / 100,     # en unité (ex: 300.00)
            "currency": obj.currency,
            "provider": obj.provider,             # stripe / offline ...
            "created_at": obj.created_at,
        }


class PaymentWithInvoiceSerializer(serializers.Serializer):
    """
    Utilisée pour GET /api/payments/my/
    (paiement + facture associée).
    """
    def to_representation(self, obj: Payment):
        return {
            "payment": PaymentMiniSerializer(obj).data,
            "invoice": InvoiceMiniSerializer(obj.invoice).data if obj.invoice else None,
        }


class ManualPaymentCreateSerializer(serializers.Serializer):
    """
    Body du POST /api/payments/manual/
    """
    invoice_id = serializers.CharField(
        help_text="ID de la facture à marquer comme payée en cash."
    )
    amount_cents = serializers.IntegerField(
        required=False,
        min_value=0,
        help_text="Montant payé en centimes (par défaut : montant de la facture).",
    )
    note = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Commentaire interne sur ce paiement (optionnel).",
    )
class StripeConfirmPaymentSerializer(serializers.Serializer):
    invoice_id = serializers.CharField()
    session_id = serializers.CharField(required=False, allow_blank=True)
