from django.db import models


class Proyecto(models.Model):
    nombre = models.CharField(max_length=150)
    descripcion = models.TextField(blank=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nombre

    class Meta:
        ordering = ["nombre"]


class Sprint(models.Model):
    proyecto = models.ForeignKey(
        Proyecto,
        on_delete=models.PROTECT,
        related_name="sprints",
    )
    nombre = models.CharField(max_length=150)
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.proyecto.nombre} - {self.nombre}"

    class Meta:
        ordering = ["fecha_inicio", "nombre"]


class Persona(models.Model):
    nombre = models.CharField(max_length=150)
    correo = models.EmailField(unique=True, null=True, blank=True)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


class Tarea(models.Model):
    class Prioridad(models.TextChoices):
        BAJA = "baja", "Baja"
        MEDIA = "media", "Media"
        ALTA = "alta", "Alta"

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        EN_PROGRESO = "en_progreso", "En progreso"
        COMPLETADA = "completada", "Completada"

    codigo = models.CharField(max_length=50, unique=True)
    titulo = models.CharField(max_length=200)
    alcance = models.TextField(blank=True)
    prioridad = models.CharField(
        max_length=10,
        choices=Prioridad.choices,
        default=Prioridad.MEDIA,
    )
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
    )
    sprint = models.ForeignKey(
        Sprint,
        on_delete=models.PROTECT,
        related_name="tareas",
    )
    fecha_inicio = models.DateField(null=True, blank=True)
    fecha_entrega = models.DateField(null=True, blank=True)
    responsable = models.ForeignKey(
        Persona,
        on_delete=models.PROTECT,
        related_name="tareas_responsables",
        null=True,
        blank=True,
    )
    categoria = models.CharField(max_length=100, blank=True)
    autor = models.ForeignKey(
        Persona,
        on_delete=models.PROTECT,
        related_name="tareas_autor",
        null=True,
        blank=True,
    )
    area = models.CharField(max_length=100, blank=True)
    completada = models.BooleanField(default=False)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.titulo

    class Meta:
        ordering = ["-fecha_creacion"]