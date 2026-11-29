# Dental Management System

A Django dental clinic management backend with a REST API for patients and doctors.

## Features

- REST API built with Django REST Framework, with filtering and OpenAPI docs (drf-spectacular)
- JWT authentication (simplejwt), per-object permissions (django-guardian)
- Login protection and rate limiting (django-axes, django-ratelimit); optional two-factor auth (django-otp)
- Background and scheduled tasks with Celery and Redis
- PDF generation (ReportLab), image uploads (Pillow)
- Stripe payment integration
- Admin import/export, notifications, ratings and chart-based analytics

## Tech stack

Python, Django 4.2, Django REST Framework, PostgreSQL (psycopg), Celery, Redis, Stripe, Gunicorn, WhiteNoise

## Running locally

1. `python -m venv venv` and activate it
2. `pip install -r requirements.txt`
3. Create a `.env` file with your settings (database URL, secret key, Stripe keys)
4. `python manage.py migrate`
5. `python manage.py createsuperuser`
6. `python manage.py runserver`
