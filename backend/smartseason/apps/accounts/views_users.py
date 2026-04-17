from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import User
from .permissions import IsAdminRole
from .serializers import UserCreateSerializer, UserSerializer


class UserViewSet(viewsets.ModelViewSet):
    """
    GET    /api/v1/users/       — admin only: list all users
    POST   /api/v1/users/       — admin only: create user
    GET    /api/v1/users/{id}/  — admin only: retrieve user
    PATCH  /api/v1/users/{id}/  — admin only: partial update
    DELETE /api/v1/users/{id}/  — admin only: delete user
    GET    /api/v1/users/me/    — any authenticated: own profile
    """

    queryset = User.objects.all().order_by("id")
    permission_classes = [IsAdminRole]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        return UserSerializer

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def me(self, request):
        return Response(UserSerializer(request.user).data)
