# api/views/clinic_stripe.py

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from drf_spectacular.utils import extend_schema, OpenApiResponse

from api.models.clinic import Clinic, ClinicazStripeConfig
from api.serializers.clinic_stripe import (
    ClinicStripeConfigSerializer,
    ClinicStripeConfigUpdateSerializer,
)
from api.utils.authz import (
    is_clinic_admin,
    is_superadmin,
    resolve_user_clinic,
)


class ClinicStripeConfigAPIView(APIView):
    """
    Permet à l'admin de la clinique (ou superadmin) de :
    - Voir la config Stripe de SA clinique (GET)
    - Mettre à jour la config Stripe (PUT/PATCH)
    - Supprimer toute la config Stripe (DELETE)
    """
    permission_classes = [IsAuthenticated]
    serializer_class = ClinicStripeConfigSerializer

    # ---------- GET ----------
    @extend_schema(
        tags=["Stripe"],
        summary="Voir la configuration Stripe de la clinique courante",
        description=(
            "Retourne la configuration Stripe de la clinique associée à "
            "l'utilisateur connecté (admin de clinique / superadmin). "
            "Les champs sensibles (secret_key, webhook_secret) ne sont PAS renvoyés."
        ),
        responses={200: OpenApiResponse(response=ClinicStripeConfigSerializer)},
    )
    def get(self, request, *args, **kwargs):
        user = request.user

        if not (is_clinic_admin(user) or is_superadmin(user)):
            return Response(
                {"detail": "Accès réservé aux admins de clinique."},
                status=status.HTTP_403_FORBIDDEN,
            )

        clinic = resolve_user_clinic(user)
        if not clinic:
            return Response(
                {"detail": "Clinique introuvable pour cet utilisateur."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = ClinicStripeConfigSerializer(clinic)
        return Response(serializer.data, status=status.HTTP_200_OK)

    # ---------- PUT / PATCH ----------
    @extend_schema(
        tags=["Stripe"],
        summary="Mettre à jour la configuration Stripe de la clinique courante",
        description=(
            "Permet à l'admin de la clinique (ou superadmin) de renseigner ou "
            "modifier les clés Stripe (publishable_key, secret_key, webhook_secret) "
            "et le flag enabled.\n\n"
            "⚠ Les champs 'secret_key' et 'webhook_secret' ne sont jamais renvoyés "
            "dans les réponses, uniquement utilisés en écriture."
        ),
        request=ClinicStripeConfigUpdateSerializer,
        responses={200: OpenApiResponse(response=ClinicStripeConfigSerializer)},
    )
    def put(self, request, *args, **kwargs):
        """
        PUT = remplacement / création de la config Stripe de la clinique.
        (On accepte aussi l'utilisation partielle, comme un PATCH.)
        """
        return self._update(request, partial=False)

    def patch(self, request, *args, **kwargs):
        """
        PATCH = mise à jour partielle de la config Stripe.
        """
        return self._update(request, partial=True)

    def _update(self, request, partial: bool):
        user = request.user

        if not (is_clinic_admin(user) or is_superadmin(user)):
            return Response(
                {"detail": "Accès réservé aux admins de clinique."},
                status=status.HTTP_403_FORBIDDEN,
            )

        clinic = resolve_user_clinic(user)
        if not clinic:
            return Response(
                {"detail": "Clinique introuvable pour cet utilisateur."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = ClinicStripeConfigUpdateSerializer(
            data=request.data,
            partial=partial,
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # Récupérer ou créer la config Stripe embed
        cfg: ClinicazStripeConfig | None = clinic.stripe
        if not cfg:
            cfg = ClinicazStripeConfig()

        # Mettre à jour seulement les champs fournis
        if "publishable_key" in data:
            cfg.publishable_key = data["publishable_key"]

        if "secret_key" in data:
            cfg.secret_key = data["secret_key"]

        if "webhook_secret" in data:
            cfg.webhook_secret = data["webhook_secret"]

        if "enabled" in data:
            cfg.enabled = data["enabled"]

        # Ré-attacher au clinic et sauvegarder
        clinic.stripe = cfg
        clinic.isStripeConfigured = bool(cfg.publishable_key and cfg.secret_key and cfg.webhook_secret and cfg.enabled)
        clinic.save()

        # On renvoie la vue "safe" (sans secret)
        out = ClinicStripeConfigSerializer(clinic)
        return Response(out.data, status=status.HTTP_200_OK)

    # ---------- DELETE ----------
    @extend_schema(
        tags=["Stripe"],
        summary="Supprimer toute la configuration Stripe de la clinique courante",
        description=(
            "Supprime les clés Stripe (publishable, secret, webhook) et "
            "désactive le paiement en ligne pour cette clinique."
        ),
        responses={
            204: OpenApiResponse(description="Configuration Stripe supprimée"),
            400: OpenApiResponse(description="Clinique introuvable"),
            403: OpenApiResponse(description="Accès refusé"),
        },
    )
    def delete(self, request, *args, **kwargs):
        user = request.user

        if not (is_clinic_admin(user) or is_superadmin(user)):
            return Response(
                {"detail": "Accès réservé aux admins de clinique."},
                status=status.HTTP_403_FORBIDDEN,
            )

        clinic = resolve_user_clinic(user)
        if not clinic:
            return Response(
                {"detail": "Clinique introuvable pour cet utilisateur."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # On supprime complètement la config Stripe
        clinic.stripe = None
        clinic.save()

        return Response(status=status.HTTP_204_NO_CONTENT)
