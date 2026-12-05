from django.conf import settings
from django.core.management import call_command
from django.db import connection
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthView(APIView):
    """Endpoint ligero de liveness/readiness para el servicio."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        payload = {
            "status": "ok",
            "version": settings.SPECTACULAR_SETTINGS["VERSION"],
        }

        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            payload["database"] = "ok"
        except Exception:
            payload["status"] = "error"
            payload["database"] = "unreachable"
            return Response(payload, status=503)

        try:
            call_command("showmigrations", "--plan", verbosity=0)
            payload["migrations"] = "ok"
        except Exception:
            payload["status"] = "error"
            payload["migrations"] = "error"
            return Response(payload, status=503)

        return Response(payload)