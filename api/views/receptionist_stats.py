# api/views/stats.py

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from drf_spectacular.utils import extend_schema, OpenApiResponse

from api.models.consultation_request import ConsultationRequest
from api.models.patient import Patient
from api.models.doctor import Doctor
from api.models.consultation import Consultation
from api.serializers.stats import ReceptionistStatsSerializer
from api.utils.authz import (
    is_receptionist,
    is_clinic_admin,
    is_superadmin,
    resolve_user_clinic,
)


class ReceptionistStatsAPIView(APIView):
    """
    Stats globales pour le tableau de bord d’un réceptionniste.
    - nbr patient (de la clinique)
    - nbr demandes pending (consultations en attente)
    - nbr demandes total (toutes les consultations)
    - nbr médecins (de la clinique)
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Receptionists"],
        summary="Stats tableau de bord réceptionniste",
        description=(
            "Retourne quelques indicateurs pour la clinique de l'utilisateur :\n"
            "- patients_count : nombre total de patients de la clinique\n"
            "- doctors_count : nombre de médecins de la clinique\n"
            "- demandes_total : nombre total de consultations de la clinique\n"
            "- demandes_pending : nombre de consultations avec statusConsultation='attente'\n"
        ),
        responses={200: OpenApiResponse(response=ReceptionistStatsSerializer)},
    )
    def get(self, request, *args, **kwargs):
        user = request.user

        # Autorisé : réceptionniste, admin de clinique, super admin
        if not (is_receptionist(user) or is_clinic_admin(user) or is_superadmin(user)):
            return Response(
                {"detail": "Accès refusé."},
                status=status.HTTP_403_FORBIDDEN,
            )

        clinic = resolve_user_clinic(user)
        if not clinic and not is_superadmin(user):
            return Response(
                {"detail": "Clinique introuvable."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Si superadmin sans clinique, tu peux soit :
        #  - retourner les stats globales
        #  - ou obliger à avoir une clinique => ici je choisis GLOBAL
        if is_superadmin(user) and not clinic:
            patients_qs = Patient.objects
            doctors_qs = Doctor.objects
            consultations_qs = ConsultationRequest.objects
        else:
            patients_qs = Patient.objects(clinic=clinic)
            doctors_qs = Doctor.objects(clinic=clinic).only("id")
            doctors_ids = [doc.id for doc in doctors_qs]

            # selon ton modèle, adapte le filtre :
            # soit Consultation a un champ clinic,
            # soit on passe par doctor.clinic
            consultations_qs = ConsultationRequest.objects(doctor__in=doctors_ids)

        patients_count = patients_qs.count()
        doctors_count = doctors_qs.count()
        demandes_total = consultations_qs.count()
        # pending = statusConsultation = "attente" (à adapter si ton code est différent)
        demandes_pending = consultations_qs(statusDemandeConsultation="pending").count()

        data = {
            "patients_count": patients_count,
            "doctors_count": doctors_count,
            "demandes_total": demandes_total,
            "demandes_pending": demandes_pending,
        }

        serializer = ReceptionistStatsSerializer(data)
        return Response(serializer.data, status=status.HTTP_200_OK)
