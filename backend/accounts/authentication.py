from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed


class CrmTokenAuthentication(TokenAuthentication):
    """
    Authenticate by token even if user.is_active is False.
    Inactive users are rejected with 403 by IsOwner / IsOwnerOrManager.
    (Stock DRF TokenAuthentication raises 401 for inactive users.)
    """

    def authenticate_credentials(self, key):
        model = self.get_model()
        try:
            token = model.objects.select_related("user").get(key=key)
        except model.DoesNotExist as exc:
            raise AuthenticationFailed("Неверный токен.") from exc
        return (token.user, token)
