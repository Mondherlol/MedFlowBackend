# api/serializers/auto_diagnostic.py

from rest_framework import serializers
from api.models.auto_diagnostic import (
    AutoSymptom,
    AutoDiseasePrediction,
    AutoDiagnostic,
)


class AutoSymptomSerializer(serializers.Serializer):
    symptomeName = serializers.CharField(max_length=200)
    intensite = serializers.CharField(max_length=100, required=False, allow_blank=True)
    bodyPart = serializers.CharField(max_length=100, required=False, allow_blank=True)


class AutoDiseasePredictionSerializer(serializers.Serializer):
    disease = serializers.CharField(max_length=200)
    specialty = serializers.CharField(max_length=200, required=False, allow_blank=True)
    severity = serializers.CharField(max_length=100, required=False, allow_blank=True)
    treatment = serializers.CharField(required=False, allow_blank=True)
    at_risk_age = serializers.CharField(max_length=100, required=False, allow_blank=True)
    cause = serializers.CharField(required=False, allow_blank=True)
    confidence = serializers.FloatField(min_value=0.0, max_value=1.0)


class AutoDiagnosticCreateUpdateSerializer(serializers.Serializer):
    """
    Serializer utilisé pour créer / mettre à jour un AutoDiagnostic.
    Pas de lien vers patient/doctor/clinic/consultation.
    """

    id = serializers.CharField(read_only=True)

    symptoms = AutoSymptomSerializer(many=True)
    predictions = AutoDiseasePredictionSerializer(many=True)

    notes = serializers.CharField(required=False, allow_blank=True)

    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    def create(self, validated_data):
        symptoms_data = validated_data.pop("symptoms", [])
        predictions_data = validated_data.pop("predictions", [])

        symptoms = [AutoSymptom(**s) for s in symptoms_data]
        predictions = [AutoDiseasePrediction(**p) for p in predictions_data]

        obj = AutoDiagnostic(
            symptoms=symptoms,
            predictions=predictions,
            **validated_data,
        )
        obj.save()
        return obj

    def update(self, instance, validated_data):
        if "symptoms" in validated_data:
            symptoms_data = validated_data.pop("symptoms")
            instance.symptoms = [AutoSymptom(**s) for s in symptoms_data]

        if "predictions" in validated_data:
            predictions_data = validated_data.pop("predictions")
            instance.predictions = [AutoDiseasePrediction(**p) for p in predictions_data]

        for field in ["notes"]:
            if field in validated_data:
                setattr(instance, field, validated_data[field])

        instance.save()
        return instance


class AutoDiagnosticReadSerializer(serializers.Serializer):
    """
    Serializer de lecture complet.
    """

    id = serializers.CharField(read_only=True)

    symptoms = AutoSymptomSerializer(many=True)
    predictions = AutoDiseasePredictionSerializer(many=True)

   
    notes = serializers.CharField()

    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()

    def to_representation(self, instance):
        # instance = AutoDiagnostic
        return {
            "id": str(instance.id),
            "symptoms": AutoSymptomSerializer(instance.symptoms, many=True).data,
            "predictions": AutoDiseasePredictionSerializer(
                instance.predictions, many=True
            ).data,
            "notes": instance.notes or "",
            "created_at": instance.created_at,
            "updated_at": instance.updated_at,
        }
