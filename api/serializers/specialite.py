# api/serializers/specialite.py

from rest_framework import serializers
from api.models import Specialite

class SpecialiteMiniSerializer(serializers.Serializer):
    id = serializers.CharField(read_only=True)
    name = serializers.CharField()

    def to_representation(self, obj):
        return {
            "id": str(obj.id),
            "name": obj.name,
        }


class SpecialiteSerializer(serializers.Serializer):
    id = serializers.CharField(read_only=True)
    name = serializers.CharField(max_length=120)
    description = serializers.CharField(allow_blank=True, required=False)
    is_active = serializers.BooleanField(required=False, default=True)

    def create(self, validated_data):
        specialite = Specialite(**validated_data)
        specialite.save()
        return specialite

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        return instance

    def to_representation(self, obj):
        return {
            "id": str(obj.id),
            "name": obj.name,
            "description": getattr(obj, "description", ""),
            "is_active": getattr(obj, "is_active", True),
            "created_at": obj.created_at.isoformat() if getattr(obj, "created_at", None) else None,
            "updated_at": obj.updated_at.isoformat() if getattr(obj, "updated_at", None) else None,
        }
