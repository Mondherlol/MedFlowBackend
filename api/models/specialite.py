# api/models/specialite.py

from mongoengine import StringField, BooleanField
from .base import Timestamped  # comme pour Doctor, Clinic, etc.

class Specialite(Timestamped):
    """
    Spécialité médicale (Cardiology, Dermatology, etc.)
    """
    name = StringField(max_length=120, required=True, unique=True)
    description = StringField(default="")
    is_active = BooleanField(default=True)

    meta = {
        "collection": "specialites",
        "ordering": ["name"],
        "indexes": ["name"],
    }

    def __str__(self):
        return self.name
