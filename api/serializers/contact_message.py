# api/serializers/contact_message.py
from rest_framework import serializers
from api.models.contact_message import ContactMessage
from api.serializers.userAccount import UserAccountReadSerializer  # si tu en as un
from drf_spectacular.utils import extend_schema_field

class ContactMessageCreateSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=160)
    email = serializers.EmailField()
    subject = serializers.CharField(max_length=200)
    message = serializers.CharField()

    def create(self, validated_data):
        obj = ContactMessage(**validated_data)
        obj.save()
        return obj


class ContactMessageReadSerializer(serializers.Serializer):
    id = serializers.CharField(read_only=True)
    full_name = serializers.CharField()
    email = serializers.EmailField()
    subject = serializers.CharField()
    message = serializers.CharField()
    status = serializers.CharField()

    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()

    # infos de réponse
    responded_by = serializers.SerializerMethodField()
    response_message = serializers.CharField(allow_blank=True)
    responded_at = serializers.DateTimeField(allow_null=True)

    @extend_schema_field(UserAccountReadSerializer)
    def get_responded_by(self, obj):
        if not obj.responded_by:
            return None
        # Si tu as déjà un serializer sur UserAccount, tu peux l’utiliser
        try:
            from api.serializers.userAccount import UserAccountReadSerializer
            return UserAccountReadSerializer(obj.responded_by, context=self.context).data
        except Exception:
            return {
                "id": str(obj.responded_by.id),
                "email": getattr(obj.responded_by, "email", ""),
                "full_name": getattr(obj.responded_by, "full_name", ""),
            }

    @classmethod
    def from_instance(cls, obj):
        return cls({
            "id": str(obj.id),
            "full_name": obj.full_name,
            "email": obj.email,
            "subject": obj.subject,
            "message": obj.message,
            "status": obj.status,
            "created_at": obj.created_at,
            "updated_at": obj.updated_at,
            "response_message": getattr(obj, "response_message", ""),
            "responded_at": getattr(obj, "responded_at", None),
            "responded_by": obj.responded_by,
        })


class ContactMessageReplySerializer(serializers.Serializer):
    response_message = serializers.CharField()

    def validate_response_message(self, value):
        if not value.strip():
            raise serializers.ValidationError("Le message de réponse ne peut pas être vide.")
        return value
