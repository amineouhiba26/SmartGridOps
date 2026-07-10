from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Our own user model, standing in for Django's default one.

    It's empty for now — same fields as the default User. We're creating it
    this early only because Django won't let you swap AUTH_USER_MODEL after
    the first migration without a lot of pain. Role fields (Operator/
    Supervisor/Admin) get added here in Sprint 5.
    """
