# api/views/invoice.py

from datetime import datetime

from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from drf_spectacular.utils import (
    extend_schema,
    OpenApiResponse,
    OpenApiParameter,
    OpenApiTypes,
)

from api.models.invoice import Invoice
from api.models.payment import Payment
from api.models.patient import Patient
from api.models.consultation import Consultation
from api.serializers.invoice import InvoiceMiniSerializer, InvoiceDetailSerializer, ManualInvoiceCreateSerializer
from api.utils.authz import (
    is_receptionist,
    is_clinic_admin,
    is_superadmin,
    is_patient,
    resolve_user_clinic,
)

class ManualInvoiceCreateAPIView(APIView):
    """
    Créer une facture manuelle pour un patient
    (réceptionniste / admin de clinique / super admin).
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Facturation"],
        summary="Créer une facture manuelle",
        description=(
            "Permet à la réception ou à l'admin de clinique de créer une facture "
            "manuelle pour un patient (avec éventuellement une consultation liée). "
            "La clinique est déduite de l'utilisateur connecté."
        ),
        request=ManualInvoiceCreateSerializer,
        responses={
            201: OpenApiResponse(response=InvoiceDetailSerializer),
            400: OpenApiResponse(description="Données invalides ou patient/consultation introuvable"),
            403: OpenApiResponse(description="Accès refusé"),
        },
    )
    def post(self, request, *args, **kwargs):
        user = request.user

        # 1) Vérifier les rôles
        if not (is_receptionist(user) or is_clinic_admin(user) or is_superadmin(user)):
            return Response({"detail": "Accès refusé."}, status=status.HTTP_403_FORBIDDEN)

        # 2) Résoudre la clinique de l'utilisateur
        clinic = resolve_user_clinic(user)
        if not clinic and not is_superadmin(user):
            return Response({"detail": "Clinique introuvable."}, status=status.HTTP_400_BAD_REQUEST)

        serializer = ManualInvoiceCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        patient_id = data["patient_id"]
        consultation_id = data.get("consultation_id") or None
        amount = data["amount"]
        currency = data.get("currency") or "eur"
        description = data.get("description") or ""
        status_value = data.get("statusInvoice") or "pending"
        due_date = data.get("due_date")

        # 3) Récupérer le patient
        try:
            patient = Patient.objects.get(id=patient_id)
        except Patient.DoesNotExist:
            return Response({"detail": "Patient introuvable."}, status=status.HTTP_400_BAD_REQUEST)

        # 4) Récupérer éventuellement la consultation
        consultation = None
        if consultation_id:
            try:
                consultation = Consultation.objects.get(id=consultation_id)
            except Consultation.DoesNotExist:
                return Response({"detail": "Consultation introuvable."}, status=status.HTTP_400_BAD_REQUEST)

            # Vérifier la cohérence patient/clinique
            if consultation.patient != patient:
                return Response({"detail": "La consultation n'appartient pas à ce patient."}, status=status.HTTP_400_BAD_REQUEST)
            if not is_superadmin(user) and consultation.doctor.clinic != clinic:
                return Response({"detail": "La consultation n'appartient pas à votre clinique."}, status=status.HTTP_403_FORBIDDEN)

        # 5) Choisir la clinique finale (si superadmin sans clinic, on prend celle de la consultation)
        if is_superadmin(user) and not clinic:
            if consultation:
                clinic = consultation.doctor.clinic
            else:
                return Response(
                    {"detail": "Super admin : vous devez être rattaché à une clinique ou fournir une consultation."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # 6) Créer la facture
        amount_cents = int(amount * 100)

        invoice = Invoice(
            clinic=clinic,
            patient=patient,
            consultation=consultation,
            number=f"FAC-MAN-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
            description=description,
            amount_cents=amount_cents,
            currency=currency.lower(),
            statusInvoice=status_value,
            is_online_payment=False,  # facture manuelle → paiement hors ligne par défaut
            due_date=due_date,
            paid_at= datetime.utcnow() if status_value == "paid" else None,
        )
        invoice.save()

        data = InvoiceDetailSerializer(invoice).data
        return Response(data, status=status.HTTP_201_CREATED)
class ClinicInvoicesAPIView(APIView):
    """
    Liste des factures de la clinique de l'utilisateur connecté
    (réceptionniste, admin de clinique, super admin).
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Facturation"],
        summary="Lister les factures de la clinique courante (avec filtres)",
        description=(
            "Retourne toutes les factures (Invoice) rattachées à la clinique "
            "de l'utilisateur connecté (réceptionniste / admin de clinique / super admin), "
            "triées par date de création décroissante.\n\n"
            "Filtres disponibles via query params :\n"
            "- status_invoice: pending / paid / failed / ...\n"
            "- date_from: YYYY-MM-DD\n"
            "- date_to: YYYY-MM-DD\n"
            "- number: filtre par numéro de facture (contient, insensible à la casse).\n"
        ),
        parameters=[
            OpenApiParameter(
                name="status_invoice",
                type=OpenApiTypes.STR,
                required=False,
                description="Filtrer par statut de facture (pending, paid, failed, ...).",
            ),
            OpenApiParameter(
                name="date_from",
                type=OpenApiTypes.DATE,
                required=False,
                description="Filtrer à partir de cette date de création (YYYY-MM-DD).",
            ),
            OpenApiParameter(
                name="date_to",
                type=OpenApiTypes.DATE,
                required=False,
                description="Filtrer jusqu'à cette date de création (YYYY-MM-DD).",
            ),
            OpenApiParameter(
                name="number",
                type=OpenApiTypes.STR,
                required=False,
                description="Filtrer par numéro de facture (contient).",
            )
       
        ],
        responses={
            200: OpenApiResponse(response=InvoiceMiniSerializer(many=True)),
            400: OpenApiResponse(description="Clinique introuvable"),
            403: OpenApiResponse(description="Accès refusé"),
        },
    )
    def get(self, request, *args, **kwargs):
        user = request.user

        # Vérifier le rôle
        if not (is_receptionist(user) or is_clinic_admin(user) or is_superadmin(user)):
            return Response({"detail": "Accès refusé."}, status=status.HTTP_403_FORBIDDEN)

        # Résoudre la clinique de l'utilisateur
        clinic = resolve_user_clinic(user)
        if not clinic and not is_superadmin(user):
            return Response({"detail": "Clinique introuvable."}, status=status.HTTP_400_BAD_REQUEST)

        # Super admin peut éventuellement voir toutes les factures (optionnel)
        if is_superadmin(user) and not clinic:
            qs = Invoice.objects.order_by("-created_at")
        else:
            qs = Invoice.objects(clinic=clinic).order_by("-created_at")
  # ----- Filtres -----
        params = request.query_params

        status_filter = params.get("status_invoice")
        if status_filter:
            qs = qs(statusInvoice=status_filter)

        date_from = params.get("date_from")
        if date_from:
            try:
                dt_from = datetime.fromisoformat(date_from)
                qs = qs(created_at__gte=dt_from)
            except ValueError:
                pass

        date_to = params.get("date_to")
        if date_to:
            try:
                # on ajoute 23:59:59 pour inclure toute la journée
                dt_to = datetime.fromisoformat(date_to)
                qs = qs(created_at__lte=dt_to)
            except ValueError:
                pass
        number = params.get("number")
        if number:
            qs = qs(number__icontains=number)
            
        qs = qs.order_by("-created_at")
        data = InvoiceMiniSerializer(qs, many=True).data
        return Response(data, status=status.HTTP_200_OK)


class MarkInvoicePaidOfflineAPIView(APIView):
    """
    Marquer une facture comme payée hors ligne (paiement manuel au comptoir).
    Crée aussi un enregistrement Payment associé.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Facturation"],
        summary="Marquer une facture comme payée hors ligne (réceptionniste / admin / super admin)",
        description=(
            "Change le statut de la facture en `paid`, renseigne `paid_at`, "
            "marque `is_online_payment=False` et crée un enregistrement `Payment` "
            "avec provider='offline'.\n\n"
            "Accessible aux rôles : réceptionniste, admin de clinique, super admin."
        ),
        parameters=[
            OpenApiParameter(
                name="invoice_id",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="ID de la facture à marquer comme payée",
            )
        ],
        request=None,
        responses={
            200: OpenApiResponse(response=InvoiceDetailSerializer),
            400: OpenApiResponse(description="Facture déjà payée ou clinique invalide"),
            403: OpenApiResponse(description="Accès refusé"),
            404: OpenApiResponse(description="Facture introuvable"),
        },
    )
    def patch(self, request, invoice_id: str, *args, **kwargs):
        user = request.user

        # Vérifier les rôles
        if not (is_receptionist(user) or is_clinic_admin(user) or is_superadmin(user)):
            return Response({"detail": "Accès refusé."}, status=status.HTTP_403_FORBIDDEN)

        # Chercher la facture
        try:
            invoice = Invoice.objects.get(id=invoice_id)
        except Invoice.DoesNotExist:
            return Response({"detail": "Facture introuvable."}, status=status.HTTP_404_NOT_FOUND)

        # Vérifier que la facture appartient à la clinique de l'utilisateur (sauf super admin)
        clinic = resolve_user_clinic(user)
        if not is_superadmin(user):
            if not clinic or invoice.clinic != clinic:
                return Response({"detail": "Hors de votre clinique."}, status=status.HTTP_403_FORBIDDEN)

        # Vérifier qu'elle n'est pas déjà payée
        if invoice.statusInvoice == "paid":
            return Response({"detail": "Facture déjà payée."}, status=status.HTTP_400_BAD_REQUEST)

        # Mettre à jour la facture
        invoice.statusInvoice = "paid"
        invoice.paid_at = datetime.utcnow()
        invoice.is_online_payment = False
        invoice.save()
        
        invoice.consultation.payee = True
        invoice.consultation.save()

        # Créer le Payment associé (paiement offline)
        Payment(
            invoice=invoice,
            amount_cents=invoice.amount_cents,
            currency=invoice.currency,
            provider="offline",
            statusPayment="succeeded",
        ).save()

        data = InvoiceDetailSerializer(invoice).data
        return Response(data, status=status.HTTP_200_OK)

class InvoiceByConsultationAPIView(APIView):
    """
    Retourner les factures liées à une consultation donnée.

    - Réceptionniste / Admin de clinique : doivent appartenir à la même clinique
      que le médecin de la consultation.
    - Super admin : peut tout voir.
    - Patient : ne peut voir que ses propres factures.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Facturation"],
        summary="Lister les factures d'une consultation",
        description=(
            "Retourne la liste des factures (Invoice) associées à une consultation donnée.\n\n"
            "Sécurité :\n"
            "- Réceptionniste / Admin clinique : même clinique que la consultation.\n"
            "- Super admin : accès global.\n"
            "- Patient : uniquement si la consultation lui appartient."
        ),
        responses={
            200: OpenApiResponse(response=InvoiceDetailSerializer(many=True)),
            400: OpenApiResponse(description="Consultation invalide"),
            403: OpenApiResponse(description="Accès refusé"),
            404: OpenApiResponse(description="Consultation introuvable"),
        },
    )
    def get(self, request, consultation_id: str, *args, **kwargs):
        user = request.user

        # 1) Récupérer la consultation
        try:
            consultation = Consultation.objects.get(id=consultation_id)
        except Consultation.DoesNotExist:
            return Response(
                {"detail": "Consultation introuvable."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # 2) Contrôles d'accès
        # 2.a Patient → doit être le patient de la consultation
        if is_patient(user):
            patient = consultation.patient
            user_account = getattr(user, "_doc", None)
            if not user_account or not patient or patient.user != user_account:
                return Response(
                    {"detail": "Interdit. Vous ne pouvez voir que vos propres factures."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        # 2.b Réceptionniste / Admin clinique → même clinique
        elif is_receptionist(user) or is_clinic_admin(user):
            clinic = resolve_user_clinic(user)
            if not clinic or not consultation.doctor or consultation.doctor.clinic != clinic:
                return Response(
                    {"detail": "Interdit. Hors de votre clinique."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        # 2.c Super admin → OK
        elif is_superadmin(user):
            pass
        else:
            return Response(
                {"detail": "Accès refusé."},
                status=status.HTTP_403_FORBIDDEN,
            )

        # 3) Récupérer les factures liées à cette consultation
        invoices = Invoice.objects(consultation=consultation).order_by("-created_at")

        data = InvoiceDetailSerializer(invoices, many=True).data
        return Response(data, status=status.HTTP_200_OK)
