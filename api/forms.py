from django import forms

from .models import Persona, Proyecto, Sprint, Tarea


class BootstrapModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                css_class = "form-check-input"
            elif isinstance(widget, forms.Select):
                css_class = "form-select"
            else:
                css_class = "form-control"
            widget.attrs["class"] = (
                f"{widget.attrs.get('class', '')} {css_class}".strip()
            )


class ProyectoForm(BootstrapModelForm):
    class Meta:
        model = Proyecto
        fields = ["nombre", "descripcion", "activo"]
        widgets = {
            "descripcion": forms.Textarea(attrs={"rows": 3}),
        }


class SprintForm(BootstrapModelForm):
    class Meta:
        model = Sprint
        fields = ["proyecto", "nombre", "fecha_inicio", "fecha_fin", "activo"]
        widgets = {
            "fecha_inicio": forms.DateInput(attrs={"type": "date"}),
            "fecha_fin": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, proyecto=None, **kwargs):
        super().__init__(*args, **kwargs)
        if proyecto is not None:
            self.fields["proyecto"].initial = proyecto.pk
            self.fields["proyecto"].disabled = True

    def clean(self):
        cleaned_data = super().clean()
        fecha_inicio = cleaned_data.get("fecha_inicio")
        fecha_fin = cleaned_data.get("fecha_fin")
        if fecha_inicio and fecha_fin and fecha_fin < fecha_inicio:
            self.add_error(
                "fecha_fin",
                "La fecha fin no puede ser anterior a la fecha de inicio.",
            )
        return cleaned_data


class PersonaForm(BootstrapModelForm):
    class Meta:
        model = Persona
        fields = ["nombre", "correo", "activo"]


class TareaForm(BootstrapModelForm):
    class Meta:
        model = Tarea
        fields = [
            "codigo",
            "titulo",
            "alcance",
            "prioridad",
            "estado",
            "sprint",
            "fecha_inicio",
            "fecha_entrega",
            "responsable",
            "categoria",
            "autor",
            "area",
        ]
        widgets = {
            "alcance": forms.Textarea(attrs={"rows": 3}),
            "fecha_inicio": forms.DateInput(attrs={"type": "date"}),
            "fecha_entrega": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, sprint=None, **kwargs):
        super().__init__(*args, **kwargs)
        if sprint is not None:
            self.fields["sprint"].initial = sprint.pk
            self.fields["sprint"].disabled = True

    def clean_codigo(self):
        return self.cleaned_data["codigo"].strip()

    def clean_titulo(self):
        return self.cleaned_data["titulo"].strip()

    def clean(self):
        cleaned_data = super().clean()
        fecha_inicio = cleaned_data.get("fecha_inicio")
        fecha_entrega = cleaned_data.get("fecha_entrega")
        if (
            fecha_inicio
            and fecha_entrega
            and fecha_entrega < fecha_inicio
        ):
            self.add_error(
                "fecha_entrega",
                "La fecha de entrega no puede ser anterior a la fecha de inicio.",
            )
        return cleaned_data

    def save(self, commit=True):
        tarea = super().save(commit=False)
        tarea.completada = tarea.estado == Tarea.Estado.COMPLETADA
        if commit:
            tarea.save()
            self.save_m2m()
        return tarea
