from django.db import migrations, models
from django.contrib.auth.hashers import identify_hasher, make_password, is_password_usable


def hash_legacy_passwords(apps, schema_editor):
    for model_name in ("UserDetail", "DoctorDetail"):
        model = apps.get_model("home", model_name)
        for profile in model.objects.using(schema_editor.connection.alias).iterator():
            if not is_password_usable(profile.password):
                continue
            try:
                identify_hasher(profile.password)
            except ValueError:
                model.objects.using(schema_editor.connection.alias).filter(pk=profile.pk).update(
                    password=make_password(profile.password)
                )
    apps.get_model("home", "TwoFactorAuth").objects.using(schema_editor.connection.alias).update(
        is_used=True, otp_code=""
    )


class Migration(migrations.Migration):
    dependencies = [("home", "0024_payment_stripe_charge_id_payment_stripe_customer_id_and_more")]
    operations = [
        migrations.AlterField(model_name="userdetail", name="password", field=models.CharField(max_length=128)),
        migrations.AlterField(model_name="doctordetail", name="password", field=models.CharField(max_length=128)),
        migrations.AlterField(model_name="twofactorauth", name="otp_code", field=models.CharField(max_length=128)),
        migrations.AddField(model_name="twofactorauth", name="attempts", field=models.PositiveSmallIntegerField(default=0)),
        migrations.RunPython(hash_legacy_passwords, migrations.RunPython.noop),
    ]
