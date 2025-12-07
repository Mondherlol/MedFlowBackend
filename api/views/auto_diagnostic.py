# api/views/auto_diagnostic.py

import re

from rest_framework_mongoengine.viewsets import ModelViewSet
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
    OpenApiParameter,
    OpenApiTypes,
    OpenApiResponse,
)

from api.models.auto_diagnostic import AutoDiagnostic
from api.serializers.auto_diagnostic import (
    AutoDiagnosticCreateUpdateSerializer,
    AutoDiagnosticReadSerializer,
)

OBJECT_ID_REGEX = r"[0-9a-f]{24}"


@extend_schema_view(
    list=extend_schema(
        tags=["AutoDiagnostic"],
        summary="Lister les auto-diagnostics IA",
        description="Retourne la liste paginée des auto-diagnostics enregistrés.",
        parameters=[
            OpenApiParameter(
                name="page",
                type=OpenApiTypes.INT,
                required=False,
                description="Numéro de page (pour la pagination classique DRF si activée)",
            ),
        ],
        responses={200: AutoDiagnosticReadSerializer(many=True)},
    ),
    retrieve=extend_schema(
        tags=["AutoDiagnostic"],
        summary="Détail d’un auto-diagnostic",
        responses={200: AutoDiagnosticReadSerializer},
    ),
    create=extend_schema(
        tags=["AutoDiagnostic"],
        summary="Créer un auto-diagnostic",
        request=AutoDiagnosticCreateUpdateSerializer,
        responses={201: AutoDiagnosticReadSerializer},
        examples=[],
    ),
    update=extend_schema(
        tags=["AutoDiagnostic"],
        summary="Mettre à jour un auto-diagnostic",
        request=AutoDiagnosticCreateUpdateSerializer,
        responses={200: AutoDiagnosticReadSerializer},
    ),
    partial_update=extend_schema(
        tags=["AutoDiagnostic"],
        summary="Mettre à jour partiellement un auto-diagnostic",
        request=AutoDiagnosticCreateUpdateSerializer,
        responses={200: AutoDiagnosticReadSerializer},
    ),
    destroy=extend_schema(
        tags=["AutoDiagnostic"],
        summary="Supprimer un auto-diagnostic",
    ),
)
class AutoDiagnosticViewSet(ModelViewSet):
    """
    CRUD simple sur AutoDiagnostic.
    AUCUN lien direct vers patient / doctor / clinic / consultation.
    """

    lookup_field = "id"
    lookup_value_regex = OBJECT_ID_REGEX
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Pour l'instant : tous les auto-diagnostics
        # (tu pourras filtrer plus tard, ex: par date, par model_version, etc.)
        return AutoDiagnostic.objects

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return AutoDiagnosticCreateUpdateSerializer
        return AutoDiagnosticReadSerializer

    # Si tu veux une pagination custom avec meta, tu peux override list() comme tu l’as fait ailleurs,
    # sinon tu laisses DRF gérer la pagination par défaut (PageNumberPagination, etc.).
