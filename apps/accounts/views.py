from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import permissions, status
from rest_framework import serializers as drf_serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import record_audit

from .serializers import LoginSerializer, UserSerializer


class CsrfView(APIView):
    authentication_classes = []
    permission_classes = []

    @extend_schema(
        responses=inline_serializer(
            name="CsrfResponse",
            fields={"csrf_token": drf_serializers.CharField()},
        )
    )
    def get(self, request):
        return Response({"csrf_token": get_token(request)})


class LoginView(APIView):
    authentication_classes = []
    permission_classes = []

    @extend_schema(request=LoginSerializer, responses={200: UserSerializer})
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(request, **serializer.validated_data)
        if user is None:
            return Response(
                {
                    "code": "invalid_credentials",
                    "message": "邮箱或密码错误",
                    "details": {},
                    "request_id": request.request_id,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        login(request, user)
        record_audit(
            actor=user,
            action="auth.login",
            target_type="user",
            target_id=str(user.id),
            metadata={"method": "session"},
            request_id=request.request_id,
        )
        return Response(UserSerializer(user).data)


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses=UserSerializer)
    def get(self, request):
        return Response(UserSerializer(request.user).data)
