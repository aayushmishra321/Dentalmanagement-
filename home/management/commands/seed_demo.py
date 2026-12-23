import os
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction

from home.models import UserDetail, DoctorDetail


class Command(BaseCommand):
    help = "Create explicitly synthetic demonstration accounts in a development database."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Synthetic seed data requires DEBUG=True.")
        password = os.getenv("DEMO_PASSWORD", "")
        try:
            validate_password(password)
        except ValidationError:
            raise CommandError("Set DEMO_PASSWORD to a strong password.")
        with transaction.atomic():
            UserDetail.objects.get_or_create(email="patient@synthetic.example.test", defaults={
                "name": "Demo Patient", "contact": "000000000001", "dateofbirth": "1990-01-01",
                "gender": "Other", "address": "Synthetic address", "pincode": "000000", "password": password,
            })
            for number, name, city, fee in [(2, "Anika Sharma", "Mumbai", "600"), (3, "Rohan Mehta", "Mumbai", "750")]:
                DoctorDetail.objects.get_or_create(email=f"doctor{number}@synthetic.example.test", defaults={
                    "name": name, "contact": f"00000000000{number}", "experience": "5",
                    "clinicname": "Example Dental Clinic (synthetic)", "city": city,
                    "consultationfee": fee, "password": password,
                })
        self.stdout.write(self.style.SUCCESS("Synthetic demo accounts are available. Existing accounts were preserved."))
