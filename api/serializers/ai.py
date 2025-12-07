# api/serializers/ai.py

from rest_framework import serializers
from api.serializers.doctor import DoctorMiniSerializer  # tu l’as déjà

class SymptomTriageRequestSerializer(serializers.Serializer):
    symptoms = serializers.CharField(
        help_text="Description libre des symptômes en anglais."
    )
    sex = serializers.ChoiceField(
        choices=[("M", "Male"), ("F", "Female"), ("O", "Other")],
        required=False,
        allow_null=True,
        help_text="Sexe du patient (optionnel).",
    )
    age = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=0,
        help_text="Âge du patient (optionnel).",
    )
    lang = serializers.ChoiceField(
        choices=[("en", "English"), ("fr", "French"), ("ar", "Arabic")],
        default="fr",
        required=False,
        help_text="Langue de la réponse (en = anglais, fr = français).",
    )


class SymptomTriageDiseaseSerializer(serializers.Serializer):
    disease = serializers.CharField()
    specialty = serializers.CharField()
    severity = serializers.CharField()
    treatment = serializers.CharField()
    at_risk_age = serializers.CharField()
    cause = serializers.CharField()
    confidence = serializers.FloatField()
    # Liste des médecins pour cette spécialité
    doctors = DoctorMiniSerializer(many=True)


class SymptomTriageResponseSerializer(serializers.Serializer):
    results = SymptomTriageDiseaseSerializer(many=True)
    best_confidence = serializers.FloatField()
