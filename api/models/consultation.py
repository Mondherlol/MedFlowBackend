from mongoengine import Document,BooleanField, ReferenceField, StringField, DateField,FloatField, DateTimeField
from datetime import datetime
import re

from api.models import Doctor, Patient, Clinic

CONSULTATION_STATUS = ("attente", "confirme", "annule","termine","encours")
HH_MM_REGEX = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")

class Consultation(Document):
    date = DateField(required=True)

    heure_debut = StringField(required=True, regex=HH_MM_REGEX)
    heure_fin   = StringField(required=True, regex=HH_MM_REGEX)

    diagnostique = StringField(default="")
    ordonnance   = StringField(default="")
    statusConsultation = StringField(choices=CONSULTATION_STATUS, default="attente")

    doctor  = ReferenceField(Doctor, required=True)
    patient = ReferenceField(Patient, required=True)
    clinic = ReferenceField(Clinic, required=True)
    auto_diagnostic = ReferenceField('AutoDiagnostic', required=False, null=True)
    
    tarif_consultation = FloatField(default=0.0)
    payee = BooleanField(default=False)

    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)

    meta = {
            "collection": "consultations",
            "indexes": [
                "date", "statusConsultation", "doctor", "patient"
            ]
        }
    def _to_minutes(self, hhmm: str) -> int:
        h, m = hhmm.split(":")
        return int(h)*60 + int(m)

    def clean(self):
        # 1) Ordre horaire
        if self._to_minutes(self.heure_fin) <= self._to_minutes(self.heure_debut):
            raise ValueError("heure_fin doit être strictement > heure_debut.")
    def save(self, *args, **kwargs):
        self.updated_at = datetime.utcnow()
        return super().save(*args, **kwargs)
