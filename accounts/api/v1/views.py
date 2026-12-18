from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import UserAccountSerializer
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from drf_spectacular.utils import (
    extend_schema,
    OpenApiParameter,
    inline_serializer,
)


class UserAccountApiView(APIView):
    permission_classes = [
        IsAuthenticated,
    ]

    @extend_schema(responses={200: UserAccountSerializer})
    def get(self, request):

        return Response(UserAccountSerializer(instance=request.user).data)
