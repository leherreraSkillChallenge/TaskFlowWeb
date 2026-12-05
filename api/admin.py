from django.contrib import admin

from .models import Persona, Tarea


@admin.register(Persona)
class PersonaAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "correo", "activo")
    list_filter = ("activo",)
    search_fields = ("nombre", "correo")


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
