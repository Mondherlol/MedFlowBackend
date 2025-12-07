# api/views/stats.py

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from drf_spectacular.utils import extend_schema, OpenApiResponse

from api.models.patient import Patient
from api.models.consultation import Consultation
from api.models.invoice import Invoice
from api.serializers.stats import PatientStatsSerializer
from api.utils.authz import is_patient, is_superadmin


class PatientStatsAPIView(APIView):
    """
    Stats du patient connecté :
    - nombre total de consultations
    - nombre de consultations annulées/refusées
    - nombre de factures
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Patients"],
        summary="Statistiques du patient connecté",
        description=(
            "Retourne :\n"
            "- total_consultations : nombre total de consultations/demandes du patient\n"
            "- total_cancelled : nombre de consultations annulées/refusées\n"
            "- total_invoices : nombre de factures liées à ce patient"
        ),
        responses={200: OpenApiResponse(response=PatientStatsSerializer)},
    )
    def get(self, request, *args, **kwargs):
        user = request.user

        # Seuls les patients (ou super admin si tu veux lui permettre) peuvent appeler
        if not is_patient(user) and not is_superadmin(user):
            return Response(
                {"detail": "Réservé aux patients (ou super admin)."},
                status=status.HTTP_403_FORBIDDEN,
            )

        # ⚠ user est un AuthUser qui wrappe le UserAccount dans _doc
        user_doc = getattr(user, "_doc", None)
        if user_doc is None:
            return Response(
                {"detail": "Utilisateur interne invalide (UserAccount manquant)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Récupérer le Patient lié au UserAccount
        patient = Patient.objects(user=user_doc).first()
        if not patient and not is_superadmin(user):
            return Response(
                {"detail": "Patient introuvable."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 1) Nombre total de consultations
        consultations_qs = Consultation.objects(patient=patient)
        total_consultations = consultations_qs.count()

        # 2) Nombre de demandes refusées / annulées
        # ⚠️ Adapte le ou les statuts en fonction de ton modèle :
        #   - si tu as 'annule' ou 'refuse', mets le bon
        total_cancelled = consultations_qs(
            statusConsultation__in=["annule", "refuse"]
        ).count()

        # 3) Nombre de factures du patient
        total_invoices = Invoice.objects(patient=patient).count()

        stats = {
            "total_consultations": total_consultations,
            "total_cancelled": total_cancelled,
            "total_invoices": total_invoices,
        }

        serializer = PatientStatsSerializer(stats)
        return Response(serializer.data, status=status.HTTP_200_OK)
