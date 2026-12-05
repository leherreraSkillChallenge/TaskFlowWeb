from django.db.models.deletion import ProtectedError
from rest_framework import status
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from .models import Persona, Proyecto, Sprint, Tarea
from .serializers import (
    PersonaSerializer,
    ProyectoSerializer,
    SprintSerializer,
    TareaSerializer,
)


class ProyectoViewSet(ModelViewSet):
    queryset = Proyecto.objects.all()
    serializer_class = ProyectoSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filterset_fields = ["activo"]
    search_fields = ["nombre", "descripcion"]
    ordering_fields = ["nombre", "fecha_creacion", "fecha_actualizacion"]
    ordering = ["nombre"]

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {
                    "detail": (
                        "No se puede eliminar el proyecto mientras tenga "
                        "sprints asociados."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class SprintViewSet(ModelViewSet):
    queryset = Sprint.objects.select_related("proyecto")
    serializer_class = SprintSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filterset_fields = ["proyecto", "activo"]
    search_fields = ["nombre", "proyecto__nombre"]
    ordering_fields = [
        "nombre",
        "fecha_inicio",
        "fecha_fin",
        "fecha_creacion",
        "fecha_actualizacion",
    ]
    ordering = ["fecha_inicio", "nombre"]

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {
                    "detail": (
                        "No se puede eliminar el sprint mientras tenga "
                        "tareas asociadas."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class PersonaViewSet(ModelViewSet):
    queryset = Persona.objects.all()
    serializer_class = PersonaSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filterset_fields = ["activo"]
    search_fields = ["nombre", "correo"]
    ordering_fields = ["nombre", "correo"]
    ordering = ["nombre"]

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {
                    "detail": (
                        "No se puede eliminar la persona mientras tenga "
                        "tareas asociadas."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class TareaViewSet(ModelViewSet):
    queryset = Tarea.objects.select_related(
        "responsable",
        "autor",
        "sprint__proyecto",
    )
    serializer_class = TareaSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filterset_fields = [
        "completada",
        "prioridad",
        "estado",
        "sprint",
        "categoria",
        "area",
    ]
    search_fields = ["codigo", "titulo", "alcance", "categoria", "area"]
    ordering_fields = [
        "codigo",
        "titulo",
        "prioridad",
        "estado",
        "fecha_inicio",
        "fecha_entrega",
        "fecha_creacion",
        "fecha_actualizacion",
    ]
    ordering = ["-fecha_creacion"]

    @action(detail=False, methods=["get"])
    def estadisticas(self, request):
        queryset = self.get_queryset()

        return Response({
            "total": queryset.count(),
            "pendientes": queryset.filter(completada=False).count(),
            "completadas": queryset.filter(completada=True).count(),
            "por_estado": {
                estado: queryset.filter(estado=estado).count()
                for estado, _ in Tarea.Estado.choices
            },
            "por_prioridad": {
                prioridad: queryset.filter(prioridad=prioridad).count()
                for prioridad, _ in Tarea.Prioridad.choices
            },
        })
