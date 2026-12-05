import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("api", "0006_tarea_sprint"),
    ]

    operations = [
        migrations.AlterField(
            model_name="tarea",
            name="sprint",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="tareas",
                to="api.sprint",
            ),
        ),
    ]
