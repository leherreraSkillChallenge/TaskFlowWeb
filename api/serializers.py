from rest_framework import serializers

from .models import Persona, Proyecto, Sprint, Tarea


class ProyectoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Proyecto
        fields = [
            "id",
            "nombre",
            "descripcion",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id", "fecha_creacion", "fecha_actualizacion"]


class SprintSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sprint
        fields = [
            "id",
            "proyecto",
            "nombre",
            "fecha_inicio",
            "fecha_fin",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id", "fecha_creacion", "fecha_actualizacion"]

    def validate(self, attrs):
        fecha_inicio = attrs.get(
            "fecha_inicio",
            getattr(self.instance, "fecha_inicio", None),
        )
        fecha_fin = attrs.get(
            "fecha_fin",
            getattr(self.instance, "fecha_fin", None),
        )

        if fecha_fin < fecha_inicio:
            raise serializers.ValidationError({
                "fecha_fin": (
                    "La fecha fin no puede ser anterior a la fecha de inicio."
                )
            })

        return attrs


class PersonaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Persona
        fields = ["id", "nombre", "correo", "activo"]
        read_only_fields = ["id"]


class TareaSerializer(serializers.ModelSerializer):
    sprint = serializers.PrimaryKeyRelatedField(
        queryset=Sprint.objects.all(),
        required=True,
        allow_null=False,
    )
    sprint_nombre = serializers.CharField(
        source="sprint.nombre",
        read_only=True,
        default=None,
    )
    proyecto_id = serializers.IntegerField(
        source="sprint.proyecto_id",
        read_only=True,
        default=None,
    )
    responsable_nombre = serializers.CharField(
        source="responsable.nombre",
        read_only=True,
        default=None,
    )
    autor_nombre = serializers.CharField(
        source="autor.nombre",
        read_only=True,
        default=None,
    )

    class Meta:
        model = Tarea
        fields = [
            "id",
            "codigo",
            "titulo",
            "alcance",
            "prioridad",
            "estado",
            "sprint",
            "sprint_nombre",
            "proyecto_id",
            "fecha_inicio",
            "fecha_entrega",
            "responsable",
            "responsable_nombre",
            "categoria",
            "autor",
            "autor_nombre",
            "area",
            "completada",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id",
            "sprint_nombre",
            "proyecto_id",
            "responsable_nombre",
            "autor_nombre",
            "fecha_creacion",
            "fecha_actualizacion",
        ]

    def validate_codigo(self, value):
        codigo = value.strip()
        if not codigo:
            raise serializers.ValidationError(
                "El codigo no puede estar vacio."
            )
        return codigo

    def validate_titulo(self, value):
        titulo = value.strip()
        if not titulo:
            raise serializers.ValidationError(
                "El titulo no puede estar vacio."
            )
        return titulo

    def validate(self, attrs):
        if "estado" in attrs:
            attrs["completada"] = attrs["estado"] == Tarea.Estado.COMPLETADA
        elif "completada" in attrs:
            if attrs["completada"]:
                attrs["estado"] = Tarea.Estado.COMPLETADA
            elif (
                self.instance is None
                or self.instance.estado == Tarea.Estado.COMPLETADA
            ):
                attrs["estado"] = Tarea.Estado.PENDIENTE

        fecha_inicio = attrs.get(
            "fecha_inicio",
            getattr(self.instance, "fecha_inicio", None),
        )
        fecha_entrega = attrs.get(
            "fecha_entrega",
            getattr(self.instance, "fecha_entrega", None),
        )

        if (
            fecha_inicio
            and fecha_entrega
            and fecha_entrega < fecha_inicio
        ):
            raise serializers.ValidationError({
                "fecha_entrega": (
                    "La fecha de entrega no puede ser anterior "
                    "a la fecha de inicio."
                )
            })

        return attrs
