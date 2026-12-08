from django.contrib import admin

from .models import Persona, Proyecto, Sprint, Tarea


@admin.register(Persona)
class PersonaAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "correo", "activo")
    list_filter = ("activo",)
    search_fields = ("nombre", "correo")


@admin.register(Proyecto)
class ProyectoAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "activo", "fecha_creacion")
    list_filter = ("activo",)
    search_fields = ("nombre", "descripcion")


@admin.register(Sprint)
class SprintAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "proyecto", "fecha_inicio", "fecha_fin", "activo")
    list_filter = ("proyecto", "activo")
    search_fields = ("nombre",)


@admin.register(Tarea)
class TareaAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "codigo",
        "titulo",
        "estado",
        "completada",
        "responsable",
        "fecha_entrega",
    )
    list_filter = ("completada", "prioridad", "estado", "categoria", "area")
    search_fields = ("codigo", "titulo", "alcance")
