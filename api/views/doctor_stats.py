# api/views/doctor_stats.py

from datetime import datetime
from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from drf_spectacular.utils import extend_schema, OpenApiResponse

from api.models import Doctor, Consultation, Invoice
from api.serializers.stats import DoctorStatsSerializer
from api.utils.authz import is_superadmin, is_doctor  # tu devrais déjà avoir is_doctor

class DoctorStatsAPIView(APIView):
    """
    Stats pour un médecin :
    - nombre total de consultations
    - nombre de consultations terminées
    - total des revenus du mois courant (factures 'paid')
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Doctors"],
        summary="Statistiques du médecin connecté",
        description=(
            "Retourne :\n"
            "- total_consultations : nb total de consultations du médecin\n"
            "- finished_consultations : nb de consultations avec statusConsultation='termine'\n"
            "- total_revenue_month : somme des factures payées ce mois-ci pour ses consultations\n"
        ),
        responses={200: OpenApiResponse(response=DoctorStatsSerializer)},
    )
    def get(self, request, *args, **kwargs):
        user = request.user

        # 1) Vérifier le rôle
        if not is_doctor(user) and not is_superadmin(user):
            return Response(
                {"detail": "Réservé aux médecins ou super administrateur."},
                status=status.HTTP_403_FORBIDDEN,
            )

        # 2) Récupérer le UserAccount sous-jacent
        user_doc = getattr(user, "_doc", None)
        if user_doc is None:
            return Response(
                {"detail": "Utilisateur interne invalide (UserAccount manquant)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 3) Récupérer le docteur
        if is_superadmin(user) and request.query_params.get("doctor_id"):
            # Super admin peut cibler un médecin avec ?doctor_id=...
            doctor_id = request.query_params.get("doctor_id")
            try:
                doctor = Doctor.objects.get(id=doctor_id)
            except Doctor.DoesNotExist:
                return Response({"detail": "Médecin introuvable."}, status=status.HTTP_404_NOT_FOUND)
        else:
            doctor = Doctor.objects(user=user_doc).first()
            if not doctor:
                return Response({"detail": "Aucun profil médecin lié à cet utilisateur."},
                                status=status.HTTP_400_BAD_REQUEST)

        # 4) Consultations de ce médecin
        consultations_qs = Consultation.objects(doctor=doctor)

        total_consultations = consultations_qs.count()
        finished_consultations = consultations_qs(statusConsultation="termine").count()

        # 5) Revenu du mois courant
        now = timezone.now()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if month_start.month == 12:
            next_month_start = month_start.replace(year=month_start.year + 1, month=1)
        else:
            next_month_start = month_start.replace(month=month_start.month + 1)

        # On prend les IDs des consultations de ce médecin
        consultation_ids = [c.id for c in consultations_qs]

        # Factures payées pour ces consultations, dans le mois courant
        invoices_qs = Invoice.objects(
            consultation__in=consultation_ids,
            status="paid",              # ⚠️ on utilise bien le champ 'status' du modèle Invoice
            paid_at__gte=month_start,
            paid_at__lt=next_month_start,
        )

        total_cents = sum(inv.amount_cents or 0 for inv in invoices_qs)
        total_revenue_month = total_cents / 100.0

        from django.conf import settings
        currency = getattr(settings, "STRIPE_CURRENCY", "eur")

        data = {
            "total_consultations": total_consultations,
            "finished_consultations": finished_consultations,
            "total_revenue_month": total_revenue_month,
            "currency": currency,
        }

        serializer = DoctorStatsSerializer(data)
        return Response(serializer.data, status=status.HTTP_200_OK)
