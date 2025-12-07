# api/views/payment.py

import stripe
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from api.services.stripe_service import StripeService
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample, OpenApiParameter, OpenApiTypes

from api.models import (
    Consultation,
    Invoice,
    Payment,
    Patient
)
from api.serializers.invoice import (
    InvoiceCreateFromConsultationSerializer,
    InvoiceCheckoutResponseSerializer,
    InvoiceDetailSerializer,
)
from api.serializers.payment import (
    PaymentMiniSerializer,
    PaymentWithInvoiceSerializer,
    ManualPaymentCreateSerializer,
    StripeConfirmPaymentSerializer,
    StripeWebhookSerializer,
)
from api.services.payments import (
    create_invoice_for_consultation,
    create_checkout_session_for_invoice,
)
from api.utils.authz import is_superadmin, is_patient, resolve_user_clinic, is_clinic_admin, is_receptionist
from api.utils.mailer import send_invoice_email_to_patient

from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from api.models.invoice import Invoice
from api.models.payment import Payment
from datetime import datetime

@method_decorator(csrf_exempt, name="dispatch")
class StripeWebhookAPIView(APIView):
    permission_classes = []

    @extend_schema(
        request=StripeWebhookSerializer,
        responses={200: OpenApiResponse(description="Webhook reçu")},
    )
    def post(self, request, *args, **kwargs):
        payload = request.body # playload est de type bytes recuperé de 
        sig_header = request.META.get("HTTP_STRIPE_SIGNATURE", "")

        # Pour l’instant : on utilise le service SANS clinique → secret global
        stripe_service = StripeService(clinic=None)

        try:
            event = stripe_service.verify_webhook(payload, sig_header)
        except stripe.error.SignatureVerificationError:
            return Response({"detail": "Signature Stripe invalide."}, status=400)
        except Exception:
            return Response({"detail": "Erreur webhook."}, status=400)

        # ... le reste de ta logique checkout.session.completed / payment_intent.failed


class CheckoutFromConsultationAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Paiements"],
        summary="Créer une session Stripe Checkout pour une consultation",
        description="Crée (ou réutilise) une facture et retourne l'URL Stripe Checkout.",
        request=InvoiceCreateFromConsultationSerializer,
        responses={200: OpenApiResponse(response=InvoiceCheckoutResponseSerializer)},
        examples=[
            OpenApiExample(
                "Exemple",
                value={"consultation_id": "691379521e9d801c1d0b83ab"},
                request_only=True,
            )
        ],
    )
    def post(self, request, *args, **kwargs):
        serializer = InvoiceCreateFromConsultationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        consultation_id = serializer.validated_data["consultation_id"]

        # 1) récupérer la consultation
        try:
            consultation = Consultation.objects.get(id=consultation_id)
        except Consultation.DoesNotExist:
            return Response({"detail": "Consultation introuvable."}, status=404)

        # 2) vérifier que le user est le patient (ou superadmin)
        user = request.user
        # à adapter selon ton mapping Patient <-> UserAccount
        if not is_superadmin(user) and not is_patient(user) and consultation.patient.user.id != user.id:
            return Response({"detail": "Vous n'êtes pas autorisé à payer cette consultation."}, status=403)

        # 3) créer / récupérer la facture
        invoice = create_invoice_for_consultation(consultation)
        #send_invoice_email_to_patient(invoice)

        # 4) créer la session checkout
        clinic = getattr(invoice, "clinic", None)
        slug = getattr(clinic, "slug", None)
        if slug:
            base = f"http://{slug}.medflow.localhost:5173"
        else:
            base = "http://app.medflow.localhost:5173"
        success_url = f"{base}/patient/payment_success?invoice={invoice.id}&consultation={consultation.id}&session_id={{CHECKOUT_SESSION_ID}}"
        cancel_url = f"{base}/patient/payment_cancel?invoice={invoice.id}&consultation={consultation.id}"
        invoice, checkout_url = create_checkout_session_for_invoice(
            invoice=invoice,
            success_url=success_url,
            cancel_url=cancel_url,
        )

        response_data = {
            "invoice": invoice,
            "checkout_url": checkout_url,
        }
        resp_serializer = InvoiceCheckoutResponseSerializer(response_data)
        return Response(resp_serializer.data, status=200)


@method_decorator(csrf_exempt, name="dispatch")
class StripeWebhookAPIView(APIView):
    permission_classes = []  # Stripe, pas besoin d'auth JWT

    @extend_schema( 
        request=StripeWebhookSerializer,
        responses={200: OpenApiResponse(description="Webhook reçu")},
    )
    def post(self, request, *args, **kwargs):
        payload = request.body
        sig_header = request.META.get("HTTP_STRIPE_SIGNATURE", "")

        stripe_service = StripeService(clinic=None)  # pas de clinique spécifique
        try:
            event = stripe_service.verify_webhook(payload, sig_header)
        except stripe.error.SignatureVerificationError:
            return Response({"detail": "Signature Stripe invalide."}, status=400)
        except Exception:
            return Response({"detail": "Erreur webhook."}, status=400)

        event_type = event["type"]

        # 1) Paiement réussi
        if event_type == "checkout.session.completed":
            session = event["data"]["object"]
            session_id = session["id"]
            payment_intent = session.get("payment_intent")

            invoice = Invoice.objects(stripe_checkout_session_id=session_id).first()
            if invoice:
                invoice.statusInvoice = "paid"
                invoice.paid_at = datetime.utcnow()
                invoice.stripe_payment_intent_id = payment_intent
                invoice.save()

                payment = Payment.objects(
                    invoice=invoice,
                    stripe_payment_intent_id=payment_intent,
                ).first()
                if payment:
                    payment.statusPayment = "succeeded"
                    payment.stripe_event_id = event["id"]
                    payment.raw_payload = event
                    payment.save()
                else:
                    Payment(
                        invoice=invoice,
                        amount_cents=invoice.amount_cents,
                        currency=invoice.currency,
                        provider="stripe",
                        statusPayment="succeeded",
                        stripe_event_id=event["id"],
                        stripe_payment_intent_id=payment_intent,
                        raw_payload=event,
                    ).save()
                    #send_invoice_email_to_patient(invoice)

        # 2) Paiement échoué    
        # tu peux gérer d'autres events : payment_intent.payment_failed, charge.refunded, etc.

        return Response({"received": True}, status=200)

class MyPaymentsAPIView(APIView):
    """
    Liste des paiements du patient connecté
    (avec les factures associées).
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Paiements"],
        summary="Lister les paiements du patient connecté",
        description=(
            "Retourne tous les paiements (Payment) liés aux factures du patient connecté, "
            "avec pour chacun la facture associée."
        ),
        responses={200: OpenApiResponse(response=PaymentWithInvoiceSerializer(many=True))},
    )
    def get(self, request, *args, **kwargs):
        user = request.user

        # 1) Vérifier rôle patient ou superadmin
        if not is_patient(user) and not is_superadmin(user):
            return Response(
                {"detail": "Réservé aux patients (ou super admin)."},
                status=status.HTTP_403_FORBIDDEN,
            )

        # ⚠️ user = AuthUser qui wrappe UserAccount dans user._doc
        user_doc = getattr(user, "_doc", None)
        if user_doc is None and not is_superadmin(user):
            return Response(
                {"detail": "Utilisateur interne invalide (UserAccount manquant)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 2) Récupérer le patient lié au UserAccount
        patient = None
        if user_doc is not None:
            patient = Patient.objects(user=user_doc).first()

        if not patient and not is_superadmin(user):
            return Response({"detail": "Patient introuvable."}, status=status.HTTP_400_BAD_REQUEST)

        # 3) Construire le queryset des paiements
        if is_superadmin(user) and not patient:
            # Super admin sans profil patient → voir tous les paiements
            qs = Payment.objects.order_by("-created_at")
        else:
            # a) récupérer les factures de ce patient
            patient_invoices = Invoice.objects(patient=patient).only("id")
            invoice_ids = [inv.id for inv in patient_invoices]

            # b) récupérer les paiements liés à ces factures
            qs = Payment.objects(invoice__in=invoice_ids).order_by("-created_at")

        data = PaymentWithInvoiceSerializer(qs, many=True).data
        return Response(data, status=status.HTTP_200_OK)


class ManualPaymentAPIView(APIView):
    """
    Création d'un paiement manuel (cash) pour une facture.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Paiements"],
        summary="Enregistrer un paiement manuel (cash) pour une facture",
        description=(
            "Permet au réceptionniste / admin de clinique / super admin de marquer une facture "
            "comme payée hors ligne (cash, TPE, virement), et crée un Payment avec provider='offline'."
        ),
        request=ManualPaymentCreateSerializer,
        responses={200: OpenApiResponse(response=InvoiceDetailSerializer)},
        examples=[
            OpenApiExample(
                "Exemple de paiement manuel",
                value={
                    "invoice_id": "653bc0a7f0a1a3b6fad31234",
                    "amount_cents": 30000,
                    "note": "Règlement en espèces à l'accueil.",
                },
                request_only=True,
            )
        ],
    )
    def post(self, request, *args, **kwargs):
        user = request.user

        if not (is_receptionist(user) or is_clinic_admin(user) or is_superadmin(user)):
            return Response({"detail": "Accès refusé."}, status=status.HTTP_403_FORBIDDEN)

        serializer = ManualPaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        invoice_id = data["invoice_id"]
        amount_cents = data.get("amount_cents")
        note = data.get("note", "")

        # Récupérer la facture
        try:
            invoice = Invoice.objects.get(id=invoice_id)
        except Invoice.DoesNotExist:
            return Response({"detail": "Facture introuvable."}, status=status.HTTP_404_NOT_FOUND)

        clinic = resolve_user_clinic(user)
        if not is_superadmin(user):
            if not clinic or invoice.clinic != clinic:
                return Response({"detail": "Hors de votre clinique."}, status=status.HTTP_403_FORBIDDEN)

        if invoice.statusInvoice == "paid":
            return Response({"detail": "Facture déjà payée."}, status=status.HTTP_400_BAD_REQUEST)

        # Mettre à jour la facture
        invoice.statusInvoice = "paid"
        invoice.paid_at = datetime.utcnow()
        invoice.is_online_payment = False
        invoice.save()
        
        invoice.consultation.payee = True
        invoice.consultation.save()

        # Montant : soit celui fourni, soit celui de la facture
        effective_amount = amount_cents if amount_cents is not None else invoice.amount_cents

        # Créer le Payment associé (offline)
        payment = Payment(
            invoice=invoice,
            amount_cents=effective_amount,
            currency=invoice.currency,
            provider="offline",
            statusPayment="succeeded",
        )
        # on peut stocker la note dans error_message si tu veux garder une trace
        if note:
            payment.error_message = note
        payment.save()

        data = InvoiceDetailSerializer(invoice).data
        return Response(data, status=status.HTTP_200_OK)

class ConfirmStripePaymentAPIView(APIView):
    """
    Confirmé le paiement d’une facture après le retour depuis Stripe,
    SANS utiliser de webhook.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Paiements"],
        summary="Confirmer un paiement Stripe (sans webhook)",
        description=(
            "Le front appelle cette route après le retour depuis Stripe Checkout, "
            "avec invoice_id et session_id. L’API vérifie l’état réel côté Stripe "
            "et met à jour Invoice + Payment."
        ),
        request=StripeConfirmPaymentSerializer,
        responses={200: OpenApiResponse(response=InvoiceDetailSerializer)},
    )
    def post(self, request, *args, **kwargs):
        user = request.user
        serializer = StripeConfirmPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        invoice_id = data["invoice_id"]
        session_id = data.get("session_id")

        # 1) Récupérer la facture
        try:
            invoice = Invoice.objects.get(id=invoice_id)
        except Invoice.DoesNotExist:
            return Response({"detail": "Facture introuvable."}, status=404)

        # 2) Vérifier les droits : patient propriétaire OU super admin
        if not is_superadmin(user):
            # user -> UserAccount via _doc
            user_doc = getattr(user, "_doc", None)
            if not user_doc or invoice.patient.user.id != user_doc.id:
                return Response({"detail": "Vous n'êtes pas autorisé à confirmer ce paiement."},
                                status=403)

        # 3) Choisir le session_id si non fourni (on récupère celui stocké dans invoice)
        if not session_id:
            session_id = invoice.stripe_checkout_session_id
        if not session_id:
            return Response({"detail": "Aucune session Stripe associée à cette facture."},
                            status=400)

        # 4) Utiliser StripeService avec la clinique de la facture
        stripe_service = StripeService(clinic=invoice.clinic)

        try:
            session = stripe_service.retrieve_session(session_id)
        except Exception as e:
            return Response({"detail": f"Erreur Stripe: {e}"}, status=400)

        # 5) Vérifier l’état du paiement
        # Selon la version Stripe, tu peux avoir:
        # - session.payment_status == "paid"
        # - session.status == "complete"
        payment_status = getattr(session, "payment_status", None) or session.get("payment_status")
        status_session = getattr(session, "status", None) or session.get("status")

        if payment_status != "paid" and status_session != "complete":
            return Response(
                {"detail": "Paiement non encore validé par Stripe.",
                 "payment_status": payment_status,
                 "status": status_session},
                status=400,
            )

        payment_intent = session.get("payment_intent")

        # 6) Mettre à jour Invoice
        if invoice.statusInvoice != "paid":
            invoice.statusInvoice = "paid"
            invoice.paid_at = datetime.utcnow()
            invoice.stripe_payment_intent_id = payment_intent
            invoice.save()

        # 7) Mettre à jour Payment associé
        payment = Payment.objects(invoice=invoice).order_by("-created_at").first()
        if payment:
            payment.statusPayment = "succeeded"
            payment.stripe_payment_intent_id = payment_intent or payment.stripe_payment_intent_id
            payment.raw_payload = session
            payment.save()
        else:
            Payment(
                invoice=invoice,
                amount_cents=invoice.amount_cents,
                currency=invoice.currency,
                provider="stripe",
                statusPayment="succeeded",
                stripe_payment_intent_id=payment_intent,
                raw_payload=session,
            ).save()
            
        if invoice.consultation:
            invoice.consultation.payee = True
            invoice.consultation.save()

        # 8) (Optionnel) envoyer la facture par mail
        # send_invoice_email_to_patient(invoice)

        data = InvoiceDetailSerializer(invoice).data
        return Response(data, status=200)
