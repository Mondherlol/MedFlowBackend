# api/views/specialite.py

from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from drf_spectacular.utils import extend_schema_view, extend_schema, OpenApiResponse

from api.models import Specialite
from api.serializers.specialite import SpecialiteSerializer
from api.utils.authz import is_superadmin, is_clinic_admin  # tu les as déjà


class IsSpecialiteManager(IsAuthenticated):
    """
    - Lecture (GET) : tout utilisateur authentifié
    - Création / modification / suppression : seulement SUPER_ADMIN ou CLINIC_ADMIN
    """
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False

        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True

        user = request.user
        return is_superadmin(user) or is_clinic_admin(user)


@extend_schema_view(
    list=extend_schema(
        tags=["Spécialités"],
        summary="Lister les spécialités",
        description="Retourne la liste des spécialités médicales.",
        responses={200: SpecialiteSerializer(many=True)},
    ),
    retrieve=extend_schema(
        tags=["Spécialités"],
        summary="Détail d'une spécialité",
        responses={200: SpecialiteSerializer},
    ),
    create=extend_schema(
        tags=["Spécialités"],
        summary="Créer une spécialité",
        request=SpecialiteSerializer,
        responses={201: SpecialiteSerializer},
    ),
    update=extend_schema(
        tags=["Spécialités"],
        summary="Mettre à jour une spécialité (PUT)",
        request=SpecialiteSerializer,
        responses={200: SpecialiteSerializer},
    ),
    partial_update=extend_schema(
        tags=["Spécialités"],
        summary="Modifier partiellement une spécialité (PATCH)",
        request=SpecialiteSerializer,
        responses={200: SpecialiteSerializer},
    ),
    destroy=extend_schema(
        tags=["Spécialités"],
        summary="Supprimer une spécialité",
        responses={204: OpenApiResponse(description="Supprimée avec succès")},
    ),
)
class SpecialiteViewSet(viewsets.ModelViewSet):
    """
    CRUD complet sur les spécialités médicales.
    """
    permission_classes = [IsSpecialiteManager]
    serializer_class = SpecialiteSerializer
    lookup_field = "id"
    lookup_value_regex = r"[0-9a-f]{24}"

    def get_queryset(self):
        # MongoEngine QuerySet
        return Specialite.objects

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

    def retrieve(self, request, id=None, *args, **kwargs):
        try:
            specialite = self.get_queryset().get(id=id)
        except Specialite.DoesNotExist:
            return Response({"detail": "Spécialité introuvable."}, status=status.HTTP_404_NOT_FOUND)

        serializer = self.get_serializer(specialite)
        return Response(serializer.data)

    def destroy(self, request, id=None, *args, **kwargs):
        try:
            specialite = self.get_queryset().get(id=id)
        except Specialite.DoesNotExist:
            return Response({"detail": "Spécialité introuvable."}, status=status.HTTP_404_NOT_FOUND)

        specialite.delete()
        return Response({"detail": "Spécialité supprimée avec succès."}, status=status.HTTP_204_NO_CONTENT)
