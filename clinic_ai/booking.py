from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.utils import timezone

from home.models import DoctorDetail, bookappointment
from home import appointments as core
from .models import AppointmentProposal
from .providers import generate


def tool(name, description, properties, required):
    return {"name": name, "description": description, "parameters": {
        "type": "OBJECT", "properties": properties, "required": required,
    }}


STRING = {"type": "STRING"}
NUMBER = {"type": "NUMBER"}
INTEGER = {"type": "INTEGER"}
TOOLS = [
    tool("find_dentists", "Find clinics and available appointments by date, city and maximum fee.",
         {"date": STRING, "city": STRING, "max_fee": NUMBER}, ["date"]),
    tool("my_appointments", "Show authenticated patient's upcoming appointments.", {}, []),
    tool("book", "Propose booking. Ask the patient to select an exact doctor identifier, date and time.",
         {"doctor": STRING, "date": STRING, "time": STRING}, ["doctor", "date", "time"]),
    tool("reschedule", "Propose changing an appointment to a specific date and time.",
         {"appointment_id": INTEGER, "date": STRING, "time": STRING}, ["appointment_id", "date", "time"]),
    tool("cancel", "Propose cancelling an appointment by its ID.", {"appointment_id": INTEGER}, ["appointment_id"]),
    tool("clarify", "Ask user to provide missing dates, IDs or details.", {"question": STRING}, ["question"]),
]


def upcoming(patient):
    return list(bookappointment.objects.filter(useremail=patient.email, appdate__gte=timezone.localdate().isoformat())
                .order_by("appdate", "apptime").values("id", "doctorname", "appdate", "apptime", "consultationfee")[:30])


def find_dentists(args):
    day = date.fromisoformat(args.get("date", ""))
    if day < timezone.localdate() or day > timezone.localdate() + timedelta(days=180):
        raise ValueError
    city = args.get("city", "")
    maximum = Decimal(str(args.get("max_fee", "999999")))
    if not maximum.is_finite() or maximum < 0 or len(city) > 100:
        raise ValueError
    results = []
    for doctor in DoctorDetail.objects.filter(city__icontains=city).order_by("name")[:100]:
        try:
            fee = Decimal(doctor.consultationfee.replace("₹", "").strip())
        except InvalidOperation:
            continue
        if not fee.is_finite() or not 0 < fee <= maximum:
            continue
        slots = []
        for time in core.SLOTS:
            try:
                core.validate_slot(day.isoformat(), time)
            except core.AppointmentError:
                continue
            if core.slot_available(doctor.email, day.isoformat(), time):
                slots.append(time)
        if slots:
            results.append({"doctor": doctor.name, "identifier": doctor.email, "clinic": doctor.clinicname,
                            "city": doctor.city, "fee": str(fee), "date": day.isoformat(), "slots": slots})
        if len(results) == 12:
            break
    return results


def propose(patient, name, args):
    if name == "book":
        day, time = core.validate_slot(args.get("date"), args.get("time"))
        doctor = DoctorDetail.objects.get(pk=args.get("doctor"))
        if not core.slot_available(doctor.email, day, time):
            raise core.AppointmentError("This slot is already booked")
        arguments = {"doctor_email": doctor.email, "day": day, "slot": time, "method": "Offline Payment"}
        description = f"Book Dr. {doctor.name} at {doctor.clinicname} on {day} at {time}. Consultation fee ₹{doctor.consultationfee}."
    else:
        appointment = bookappointment.objects.get(pk=int(args["appointment_id"]), useremail=patient.email)
        arguments = {"appointment_id": appointment.pk}
        description = f"Cancel appointment {appointment.pk} with Dr. {appointment.doctorname} on {appointment.appdate} at {appointment.apptime}."
        if name == "reschedule":
            day, time = core.validate_slot(args.get("date"), args.get("time"))
            arguments.update({"day": day, "slot": time})
            description = f"Reschedule appointment {appointment.pk} with Dr. {appointment.doctorname} to {day} at {time}."
    proposal = AppointmentProposal.objects.create(patient=patient, action=name, arguments=arguments, description=description)
    return proposal


def execute_request(patient, question):
    call = generate(question, f"Today is {timezone.localdate()}. Choose one scheduling function. "
                    "Never invent doctor identifiers or appointment IDs. Use clarify when information is missing.", tools=TOOLS)
    name, args = call.get("name"), call.get("args", {})
    if not isinstance(args, dict):
        raise ValueError
    if name == "find_dentists":
        return {"message": "Available slots based on the clinic's standard scheduling hours.", "doctors": find_dentists(args)}
    if name == "my_appointments":
        return {"message": "Your upcoming appointments", "appointments": upcoming(patient)}
    if name in {"book", "reschedule", "cancel"}:
        proposal = propose(patient, name, args)
        return {"message": proposal.description, "proposal": proposal.pk}
    if name == "clarify":
        return {"message": "Please provide a date, doctor identifier, time or appointment ID as appropriate."}
    raise ValueError


@transaction.atomic
def confirm(patient, proposal_id):
    proposal = AppointmentProposal.objects.select_for_update().get(pk=proposal_id, patient=patient)
    if proposal.confirmed_at or proposal.created_at < timezone.now() - timedelta(minutes=10):
        raise ValueError("This confirmation has expired or was already applied.")
    functions = {"book": core.book, "reschedule": core.reschedule, "cancel": core.cancel}
    functions[proposal.action](patient.email, **proposal.arguments)
    proposal.confirmed_at = timezone.now()
    proposal.save(update_fields=["confirmed_at"])
    return "Appointment action completed."
