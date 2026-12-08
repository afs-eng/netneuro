from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Value
from django.db.models.functions import Lower, Trim


class EmailBackend(ModelBackend):
    """Login público por e-mail, preservando permissões e inatividade do ModelBackend."""

    def authenticate(self, request, email=None, password=None, **kwargs):
        if email is None or password is None:
            return None
        User = get_user_model()
        try:
            user = User.objects.annotate(email_key=Lower(Trim("email"))).get(
                email_key=Lower(Trim(Value(email.strip()))),
            )
        except (User.DoesNotExist, User.MultipleObjectsReturned):
            # Nunca escolhe uma conta ambígua. Mantém trabalho de hash no caso negativo.
            User().set_password(password)
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
