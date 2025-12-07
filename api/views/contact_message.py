# api/views/contact_message.py
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from drf_spectacular.utils import (
    extend_schema, extend_schema_view,
    OpenApiParameter, OpenApiTypes, OpenApiResponse
)

from api.models.contact_message import ContactMessage
from api.models.userAccount import UserAccount
from api.serializers import (
    ContactMessageCreateSerializer,
    ContactMessageReadSerializer,
    ContactMessageReplySerializer,
)
from api.permissions import IsAuthenticated, ClinicMustBeActiveOrSuperAdmin
from api.utils.authz import (
    is_superadmin, is_clinic_admin, is_receptionist,
)

from api.utils.mailer import send_email_task  # adapte le chemin si besoin


@extend_schema_view(
    list=extend_schema(
        tags=["ContactMessages"],
        summary="Lister tous les messages de contact",
        description=(
            "Accessible aux réceptionnistes, admins de clinique et super admins.\n"
            "Possible de filtrer par status (new, read, answered)."
        ),
        parameters=[
            OpenApiParameter(
                name="status",
                type=OpenApiTypes.STR,
                required=False,
                description="Filtrer par statut (new, read, answered)"
            )
        ],
        responses={200: OpenApiResponse(response=ContactMessageReadSerializer(many=True))}
    ),
    retrieve=extend_schema(
        tags=["ContactMessages"],
        summary="Détail d'un message de contact",
        responses={200: ContactMessageReadSerializer}
    ),
    create=extend_schema(
        tags=["ContactMessages"],
        summary="Envoyer un message de contact (visiteur)",
        description="Accessible sans authentification.",
        request=ContactMessageCreateSerializer,
        responses={201: ContactMessageReadSerializer}
    ),
)
class ContactMessageViewSet(viewsets.ModelViewSet):
    queryset = ContactMessage.objects
    lookup_field = "id"
    lookup_value_regex = r"[0-9a-f]{24}"

    serializer_class = ContactMessageCreateSerializer  # par défaut

    def get_permissions(self):
        # POST = public
        if self.action == "create":
            return [AllowAny()]
        # list / retrieve / reply = staff de clinique / super admin
        return [IsAuthenticated(), ClinicMustBeActiveOrSuperAdmin()]

    def get_serializer_class(self):
        if self.action in ("list", "retrieve", "reply"):
            return ContactMessageReadSerializer
        if self.action == "create":
            return ContactMessageCreateSerializer
        return ContactMessageReadSerializer

    def list(self, request, *args, **kwargs):
        user = request.user
        if not (is_superadmin(user) or is_clinic_admin(user) or is_receptionist(user)):
            return Response({"detail": "Interdit."}, status=403)

        qs = ContactMessage.objects.order_by("-created_at")
        status_param = (request.query_params.get("status") or "").strip()
        if status_param:
            qs = qs.filter(status=status_param)

        data = ContactMessageReadSerializer(qs, many=True, context={"request": request}).data
        return Response(data, status=200)

    def create(self, request, *args, **kwargs):
        ser = ContactMessageCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        obj = ser.save()
        out = ContactMessageReadSerializer(obj, context={"request": request}).data
        return Response(out, status=status.HTTP_201_CREATED)

    def retrieve(self, request, *args, **kwargs):
        user = request.user
        if not (is_superadmin(user) or is_clinic_admin(user) or is_receptionist(user)):
            return Response({"detail": "Interdit."}, status=403)

        obj = self.get_object()

        # si le message était "new", on peut le passer en "read"
        if obj.status == "new":
            obj.status = "read"
            obj.save()

        out = ContactMessageReadSerializer(obj, context={"request": request}).data
        return Response(out, status=200)

    @extend_schema(
        tags=["ContactMessages"],
        summary="Répondre à un message de contact (envoi d'email)",
        request=ContactMessageReplySerializer,
        responses={200: ContactMessageReadSerializer},
    )
    @action(detail=True, methods=["post"], url_path="reply")
    def reply(self, request, id=None):
        """
        POST /api/contact-messages/{id}/reply/
        body: { "response_message": "..." }

        - Envoie un email au visiteur
        - Met status = "answered"
        - Stocke responded_by, responded_at, response_message
        """
        user = request.user
        if not (is_superadmin(user) or is_clinic_admin(user) or is_receptionist(user)):
            return Response({"detail": "Interdit."}, status=403)

        obj = self.get_object()
        ser = ContactMessageReplySerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        response_message = ser.validated_data["response_message"]

        # 1) Envoi d'email (async via Celery)
        subject = f"Réponse à votre message: {obj.subject}"
        body = (
            f"Bonjour {obj.full_name},\n\n"
            f"Vous avez contacté la clinique avec le message suivant :\n"
            f"\"{obj.message}\"\n\n"
            f"Réponse :\n{response_message}\n\n"
            f"Merci de nous avoir contactés.\n"
            f"Cordialement,\n"
            f"L'équipe de la clinique"
        )
        # adapte si ta signature est différente
        send_email_task(subject, body, obj.email)

        # 2) Mise à jour de l'objet
        obj.status = "answered"
        obj.response_message = response_message

        from datetime import datetime
        # user associé comme UserAccount
        ua_id = getattr(user, "id", None) or getattr(user, "sub", None)
        ua = UserAccount.objects(id=str(ua_id)).first() if ua_id else None

        obj.responded_by = ua
        obj.responded_at = datetime.utcnow()
        obj.save()

        out = ContactMessageReadSerializer(obj, context={"request": request}).data
        return Response(out, status=200)
