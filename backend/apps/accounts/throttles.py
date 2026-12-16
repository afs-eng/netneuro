from django.utils.crypto import salted_hmac
from rest_framework.throttling import SimpleRateThrottle

from .serializers import LoginSerializer


class LoginIdentityThrottle(SimpleRateThrottle):
    """Orçamento básico por identificador, complementar ao limite por origem."""

    scope = 'login_identity'

    def get_cache_key(self, request, view):
        if request.method != 'POST':
            return None
        form = LoginSerializer(data=request.data)
        if not form.is_valid():
            return None
        data = form.validated_data
        kind = 'email' if 'email' in data else 'username'
        value = data[kind].lower() if kind == 'email' else data[kind]
        # Não consulta a existência da conta nem grava e-mail, username ou senha no cache.
        digest = salted_hmac('accounts.login_identity', f'{kind}:{value}',
                             algorithm='sha256').hexdigest()
        return self.cache_format % {'scope': self.scope, 'ident': digest}
