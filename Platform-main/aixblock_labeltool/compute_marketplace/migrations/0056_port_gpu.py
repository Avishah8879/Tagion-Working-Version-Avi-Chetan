from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):

    dependencies = [
        ("compute_marketplace", "0055_cryto_payment"),
    ]

    operations = [
        migrations.AddField(
            model_name="ComputeGPU",
            name="port_available",
            field=models.JSONField(("port_available"), null=True, blank=True)
        ),
    ]
