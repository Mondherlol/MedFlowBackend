# api/models/auto_diagnostic.py

from mongoengine import (
    EmbeddedDocument,
    StringField,
    FloatField,
    ListField,
    EmbeddedDocumentField,
)
from .base import Timestamped  # ton mixin avec created_at / updated_at


class AutoSymptom(EmbeddedDocument):
    """
    Un symptôme décrit par l'utilisateur ou détecté par l'IA.
    Exemple :
      {
        "symptomeName": "maux de tête",
        "intensite": "forte",
        "bodyPart": "tête"
      }
    """
    symptomeName = StringField(required=True, max_length=200)
    intensite = StringField(default="", max_length=100)
    bodyPart = StringField(default="", max_length=100)


class AutoDiseasePrediction(EmbeddedDocument):
    """
    Une maladie probable retournée par l'IA.
    Exemple :
      {
        "disease": "Migraine",
        "specialty": "Neurologie",
        "severity": "modéré",
        "treatment": "antalgiques, repos",
        "at_risk_age": "adulte",
        "cause": "stress, manque de sommeil",
        "confidence": 0.87
      }
    """
    disease = StringField(required=True, max_length=200)
    specialty = StringField(default="", max_length=200)
    severity = StringField(default="", max_length=100)
    treatment = StringField(default="")
    at_risk_age = StringField(default="", max_length=100)
    cause = StringField(default="")
    confidence = FloatField(min_value=0.0, max_value=1.0, required=True)


class AutoDiagnostic(Timestamped):
    """
    Résultat complet d’un auto-diagnostic IA, indépendamment de tout patient/docteur.

    - symptoms   : liste de symptômes saisis
    - predictions: liste de maladies probables
    - model_version : version du modèle IA utilisé
    
    """
    symptoms = ListField(
        EmbeddedDocumentField(AutoSymptom),
        default=list,
    )
    predictions = ListField(
        EmbeddedDocumentField(AutoDiseasePrediction),
        default=list,
    )

    #model_version = StringField(default="", max_length=100) # version du modèle IA utilisé
    #raw_input = StringField(default="")  # prompt brut, JSON d'entrée, etc.
    notes = StringField(default="")

    meta = {
        "collection": "auto_diagnostics",
        "ordering": ["-created_at"],
    }
