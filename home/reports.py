"""
Report Generation Utilities for Phase 5
Automated report generation with PDF, CSV, and Excel support
"""

import os
from uuid import uuid4
from xml.sax.saxutils import escape
from django.db.models import QuerySet
from datetime import datetime, timedelta
from django.conf import settings
from django.db.models import Count, Sum, Avg, Q
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.units import inch
import csv
from io import BytesIO, StringIO

from home.models import (
    UserDetail, DoctorDetail, bookappointment, appointmenthistory,
    Payment, DoctorRating, MedicalRecord, Report
)


# ============================================================================
# REPORT GENERATION FUNCTIONS
# ============================================================================

def generate_daily_appointments_report(date=None):
    """Generate daily appointments report"""
    if not date:
        date = datetime.now().date()
    
    appointments = bookappointment.objects.filter(appdate=str(date))
    
    data = {
        'date': date,
        'total_appointments': appointments.count(),
        'appointments': list(appointments.values(
            'username', 'doctorname', 'apptime', 'clinicname', 'consultationfee'
        )),
        'total_revenue': Payment.objects.filter(payment_status='completed', verified_at__isnull=False, payment_date__date=date).aggregate(total=Sum('amount'))['total'] or 0
    }
    
    return data


def generate_monthly_revenue_report(year=None, month=None):
    """Generate monthly revenue report"""
    if not year:
        year = datetime.now().year
    if not month:
        month = datetime.now().month
    
    # Get completed payments for the month
    payments = Payment.objects.filter(
        payment_status='completed', verified_at__isnull=False,
        payment_date__year=year,
        payment_date__month=month
    )
    
    data = {
        'year': year,
        'month': month,
        'total_revenue': payments.aggregate(total=Sum('amount'))['total'] or 0,
        'total_transactions': payments.count(),
        'payment_methods': payments.values('payment_method').annotate(
            count=Count('id'),
            total=Sum('amount')
        ),
        'top_doctors': payments.values('doctor__name').annotate(
            revenue=Sum('amount')
        ).order_by('-revenue')[:10]
    }
    
    return data


def generate_patient_statistics_report():
    """Generate patient statistics report"""
    total_patients = UserDetail.objects.count()
    
    # Gender distribution
    gender_dist = UserDetail.objects.values('gender').annotate(count=Count('email'))
    
    # Active patients (had appointment in last 30 days)
    thirty_days_ago = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
    active_patients = bookappointment.objects.filter(
        appdate__gte=thirty_days_ago
    ).values('useremail').distinct().count()
    
    # New patients this month - simplified query
    current_month = datetime.now().strftime('%Y-%m')
    new_patients_this_month = bookappointment.objects.filter(
        appdate__startswith=current_month
    ).values('useremail').distinct().count()
    
    data = {
        'total_patients': total_patients,
        'active_patients': active_patients,
        'gender_distribution': list(gender_dist),
        'new_patients_this_month': new_patients_this_month
    }
    
    return data


def generate_doctor_performance_report():
    """Generate doctor performance report"""
    doctors = DoctorDetail.objects.all()
    
    performance_data = []
    for doctor in doctors:
        # Get appointments
        total_appointments = appointmenthistory.objects.filter(doctoremail=doctor.email).count()
        
        # Get revenue
        total_revenue = Payment.objects.filter(
            doctor=doctor,
            payment_status='completed', verified_at__isnull=False
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        # Get ratings
        avg_rating = DoctorRating.objects.filter(
            doctor=doctor,
            is_verified=True
        ).aggregate(avg=Avg('rating'))['avg'] or 0
        
        performance_data.append({
            'doctor_name': doctor.name,
            'total_appointments': total_appointments,
            'total_revenue': float(total_revenue),
            'average_rating': round(float(avg_rating), 2),
            'clinic': doctor.clinicname,
            'city': doctor.city
        })
    
    # Sort by revenue
    performance_data.sort(key=lambda x: x['total_revenue'], reverse=True)
    
    return {'doctors': performance_data}


# ============================================================================
# PDF GENERATION
# ============================================================================

def report_sections(report_data):
    scalar = [[key.replace("_", " ").title(), str(value)] for key, value in report_data.items()
              if not isinstance(value, (list, tuple, QuerySet))]
    if scalar:
        yield "Summary", [["Metric", "Value"], *scalar]
    for key, value in report_data.items():
        if isinstance(value, (list, tuple, QuerySet)):
            entries = list(value)
            if not entries:
                yield key.replace("_", " ").title(), [["No matching records"]]
            elif isinstance(entries[0], dict):
                headers = list(entries[0])
                yield key.replace("_", " ").title(), [[h.replace("_", " ").title() for h in headers],
                    *[[str(row.get(h, "")) for h in headers] for row in entries]]


def report_path(filename):
    path = os.path.join(settings.MEDIA_ROOT, "reports", filename)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def generate_pdf_report(report_data, report_type, filename):
    styles = getSampleStyleSheet()
    elements = [Paragraph(f"{report_type.replace('_', ' ').title()} Report", styles["Title"])]
    for title, rows in report_sections(report_data):
        elements.extend([Spacer(1, 0.15 * inch), Paragraph(escape(title), styles["Heading2"])])
        table = Table([[Paragraph(escape(str(value)), styles["BodyText"]) for value in row] for row in rows],
                      colWidths=[7 * inch / len(rows[0])] * len(rows[0]), repeatRows=1)
        table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5f5f2")),
                                   ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey)]))
        elements.append(table)
    path = report_path(filename)
    SimpleDocTemplate(path, pagesize=letter, leftMargin=0.6 * inch, rightMargin=0.6 * inch).build(elements)
    return path


def csv_value(value):
    text = str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


def generate_csv_report(report_data, report_type, filename):
    path = report_path(filename)
    with open(path, "w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        for title, rows in report_sections(report_data):
            writer.writerow([title])
            writer.writerows([[csv_value(value) for value in row] for row in rows])
            writer.writerow([])
    return path


def generate_report(report_type, file_format='pdf', start_date=None, end_date=None):
    """Main report generation function"""
    try:
        # Generate report data
        if report_type == 'daily_appointments':
            report_data = generate_daily_appointments_report(start_date)
        elif report_type == 'monthly_revenue':
            year = start_date.year if start_date else None
            month = start_date.month if start_date else None
            report_data = generate_monthly_revenue_report(year, month)
        elif report_type == 'patient_statistics':
            report_data = generate_patient_statistics_report()
        elif report_type == 'doctor_performance':
            report_data = generate_doctor_performance_report()
        elif report_type == "appointment_trends":
            query = appointmenthistory.objects.all()
            if start_date:
                query = query.filter(appdate__gte=str(start_date))
            if end_date:
                query = query.filter(appdate__lte=str(end_date))
            report_data = {"completed_appointments": list(query.values("appdate").annotate(count=Count("id")).order_by("appdate"))}
        elif report_type == "payment_summary":
            query = Payment.objects.all()
            if start_date:
                query = query.filter(payment_date__date__gte=start_date)
            if end_date:
                query = query.filter(payment_date__date__lte=end_date)
            verified = query.filter(payment_status="completed", verified_at__isnull=False)
            report_data = {"verified_revenue": verified.aggregate(total=Sum("amount"))["total"] or 0,
                           "payment_statuses": list(query.values("payment_status").annotate(count=Count("id")))}
        else:
            raise ValueError(f"Unknown report type: {report_type}")
        
        # Generate filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{report_type}_{timestamp}_{uuid4().hex[:12]}.{file_format}"
        
        # Generate file
        if file_format == 'pdf':
            file_path = generate_pdf_report(report_data, report_type, filename)
        elif file_format == 'csv':
            file_path = generate_csv_report(report_data, report_type, filename)
        else:
            raise ValueError(f"Unsupported file format: {file_format}")
        
        return file_path, report_data
        
    except Exception as e:
        raise Exception(f"Report generation failed: {str(e)}")
