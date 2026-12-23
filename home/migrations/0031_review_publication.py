from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("home", "0030_database_rate_limits")]

    operations = [
        migrations.AddField(model_name="doctorrating", name="publication_requested",
                            field=models.BooleanField(default=False)),
        migrations.AddField(model_name="doctorrating", name="public_approved",
                            field=models.BooleanField(default=False)),
    ]
