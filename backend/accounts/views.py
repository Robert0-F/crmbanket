from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsActiveAuthenticated
from accounts.roles import ensure_profile, user_public_dict
from crm.api.serializers import LoginSerializer


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
        )
        if user is None or not user.is_active:
            return Response(
                {"detail": "Неверный логин или пароль."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        ensure_profile(user)
        token, _ = Token.objects.get_or_create(user=user)
        profile = user_public_dict(user)
        return Response(
            {
                "token": token.key,
                "role": profile["role"],
                "user": profile,
            }
        )


class LogoutView(APIView):
    permission_classes = [IsActiveAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response({"ok": True})


class MeView(APIView):
    permission_classes = [IsActiveAuthenticated]

    def get(self, request):
        ensure_profile(request.user)
        profile = user_public_dict(request.user)
        return Response({**profile, "role": profile["role"]})
