from datetime import datetime, timezone

from mongoengine import DateTimeField, Document, ReferenceField, StringField

from accounts.models import User

PENDING = "pending"
COMPLETED = "completed"
STATUS_CHOICES = (PENDING, COMPLETED)


def utcnow():
    return datetime.now(timezone.utc)


class Task(Document):
    """A single task. Stored in the `tasks` collection."""

    owner = ReferenceField(User, required=True, reverse_delete_rule=2)  # 2 = CASCADE
    title = StringField(required=True, min_length=1, max_length=200)
    description = StringField(max_length=1000, default="")
    status = StringField(choices=STATUS_CHOICES, default=PENDING)
    created_at = DateTimeField(default=utcnow)
    updated_at = DateTimeField(default=utcnow)

    meta = {
        "collection": "tasks",
        # Tasks are always listed for one user, newest first.
        "indexes": [("owner", "-created_at")],
        "ordering": ["-created_at"],
    }

    def to_dict(self):
        return {
            "id": str(self.id),
            "title": self.title,
            "description": self.description or "",
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __str__(self):
        return self.title
