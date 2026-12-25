"""Public environment identity, same shape as the live ERP's endpoints."""
from django.conf import settings
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthEnvironmentView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({
            'status': 'ok',
            'environment': settings.APP_ENV,
            'service': settings.SERVICE_NAME,
            'database_environment': settings.DATABASE_ENVIRONMENT,
            'app_environment': settings.MOBILE_APP_ENVIRONMENT,
            'version': settings.SERVICE_VERSION,
            'commit': '',
        })


class AppEnvironmentView(APIView):
    """Legacy alias kept for older app builds."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({
            'app_environment': settings.MOBILE_APP_ENVIRONMENT,
            'environment': settings.APP_ENV,
            'database_environment': settings.DATABASE_ENVIRONMENT,
            'service': settings.SERVICE_NAME,
            'status': 'ok',
        })
