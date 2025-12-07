# api/serializers/invoice.py

from rest_framework import serializers
from api.models.invoice import Invoice
from api.serializers.patient import PatientMiniSerializer
from api.serializers.consultation import ConsultationReadSerializer
from api.serializers.clinic import ClinicMiniSerializer

class ManualInvoiceCreateSerializer(serializers.Serializer):
    """
    Création d'une facture manuelle (réceptionniste / admin / super admin).
    """
    patient_id = serializers.CharField(
        help_text="ID du patient concerné par la facture."
    )
    consultation_id = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
        help_text="ID de la consultation liée (optionnel).",
    )
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Montant TTC en devise (ex: 300.00).",
    )
    currency = serializers.CharField(
        required=False,
        default="eur",
        help_text="Devise (ex: eur, usd...)."
    )
    description = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Description de la facture (ex: Consultation, analyses...)."
    )
    statusInvoice = serializers.ChoiceField(
        choices=Invoice.STATUS_CHOICES,
        default="pending",
        help_text="Statut initial de la facture (pending / paid / draft / ...)."
    )
    due_date = serializers.DateTimeField(
        required=False,
        allow_null=True,
        help_text="Date d'échéance (optionnelle)."
    )
class InvoiceMiniSerializer(serializers.Serializer):
    def to_representation(self, obj: Invoice):
        return {
            "id": str(obj.id),
            "number": obj.number,
            "statusInvoice": obj.statusInvoice,
            "amount": obj.amount_cents / 100,
            "currency": obj.currency,
            "description": obj.description,
            "created_at": obj.created_at,
            "paid_at": obj.paid_at,
            "patient": PatientMiniSerializer(obj.patient).data if obj.patient else None,
        }


class InvoiceDetailSerializer(serializers.Serializer):
    def to_representation(self, obj: Invoice):
        return {
            "id": str(obj.id),
            "number": obj.number,
            "statusInvoice": obj.statusInvoice,
            "amount": obj.amount_cents / 100,
            "currency": obj.currency,
            "description": obj.description,
            "created_at": obj.created_at,
            "paid_at": obj.paid_at,
            "clinic": ClinicMiniSerializer(obj.clinic).data if obj.clinic else None,
            "patient": PatientMiniSerializer(obj.patient).data if obj.patient else None,
            "consultation": (
                ConsultationReadSerializer(obj.consultation).data
                if obj.consultation else None
            ),
        }


class InvoiceCreateFromConsultationSerializer(serializers.Serializer):
    consultation_id = serializers.CharField()
    description = serializers.CharField(required=False, allow_blank=True)


class InvoiceCheckoutResponseSerializer(serializers.Serializer):
    invoice = InvoiceDetailSerializer()
    checkout_url = serializers.URLField()
