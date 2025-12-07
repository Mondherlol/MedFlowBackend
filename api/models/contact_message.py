# api/models/contact_message.py
from mongoengine import (
    Document, StringField, EmailField, DateTimeField,
    ReferenceField
)
from datetime import datetime

from .userAccount import UserAccount  # adapte si chemin différent

CONTACT_STATUS = ("new", "read", "answered")

class ContactMessage(Document):
    full_name = StringField(required=True, max_length=160)
    email = EmailField(required=True)
    subject = StringField(required=True, max_length=200)
    message = StringField(required=True)

    status = StringField(choices=CONTACT_STATUS, default="new")

    # Qui a répondu
    responded_by = ReferenceField(UserAccount, null=True)
    response_message = StringField(default="")
    responded_at = DateTimeField(null=True)

    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)

    meta = {
        "collection": "contact_messages",
        "indexes": ["email", "status", "-created_at"],
    }

    def clean(self):
        self.updated_at = datetime.utcnow()
