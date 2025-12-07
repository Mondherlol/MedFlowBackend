# api/serializers/clinic_stripe.py

from rest_framework import serializers
from api.models.clinic import Clinic, ClinicazStripeConfig


class ClinicStripeConfigSerializer(serializers.Serializer):
    publishable_key = serializers.CharField(read_only=True)
    has_secret_key = serializers.BooleanField(read_only=True)
    has_webhook_secret = serializers.BooleanField(read_only=True)
    enabled = serializers.BooleanField(read_only=True)

    def to_representation(self, clinic: Clinic):
        cfg: ClinicazStripeConfig | None = clinic.stripe

        if not cfg:
            return {
                "publishable_key": "",
                "has_secret_key": False,
                "has_webhook_secret": False,
                "enabled": False,
            }

        return {
            "publishable_key": cfg.publishable_key or "",
            "has_secret_key": bool(cfg.secret_key),
            "has_webhook_secret": bool(cfg.webhook_secret),
            "enabled": bool(cfg.enabled),
        }


class ClinicStripeConfigUpdateSerializer(serializers.Serializer):
    """
    Serializer utilisé pour créer / mettre à jour la config Stripe
    d’une clinique (par l’admin de la clinique ou le superadmin).
    """
    publishable_key = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Clé publique Stripe (pk_test_... ou pk_live_...)",
    )
    secret_key = serializers.CharField(
        required=False,
        allow_blank=True,
        write_only=True,
        help_text="Clé secrète Stripe (sk_test_... ou sk_live_...)",
    )
    webhook_secret = serializers.CharField(
        required=False,
        allow_blank=True,
        write_only=True,
        help_text="Secret du webhook Stripe (whsec_...)",
    )
    enabled = serializers.BooleanField(
        required=False,
        help_text="Activer / désactiver le paiement en ligne pour cette clinique.",
    )
