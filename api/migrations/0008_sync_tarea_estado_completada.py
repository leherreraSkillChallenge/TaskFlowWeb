from django.db import migrations


def synchronize_completion_flag(apps, schema_editor):
    Tarea = apps.get_model("api", "Tarea")
    database = schema_editor.connection.alias
    Tarea.objects.using(database).filter(estado="completada").update(
        completada=True
    )
    Tarea.objects.using(database).exclude(estado="completada").update(
        completada=False
    )


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0007_alter_tarea_sprint_not_null"),
    ]

    operations = [
        migrations.RunPython(
            synchronize_completion_flag,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
