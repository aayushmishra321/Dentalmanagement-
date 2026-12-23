# DentalCare upgrade report

## Scope and outcome

The existing Django project was upgraded in-place across deployment, database, authentication, security, core workflows, interface, AI features and verification. The original SQLite database, media and 24 original application migration files were preserved. There was no push, public deployment, paid-service provisioning or destructive operation on existing clinic data.

The project is ready for local synthetic demonstrations and staged deployment testing. Live clinic operation remains subject to the outstanding integration, privacy, storage and access reviews below.

## Findings and root causes

| Finding | Root cause | Change |
| --- | --- | --- |
| Insecure credentials | Default Django key and SMTP password embedded in source; multiple settings definitions | Environment-only settings, strict secret requirement, ignored .env files and credential rotation instructions |
| Incompatible identity handling | Template authentication used custom patient/doctor models while API login compared raw passwords and JWT assumed a different Django user identity | Hash migration and consistent hashing, custom clinic JWT principal, stable Django-account bridge, token rotation/revocation and password-signature checks |
| Cross-account data access | API querysets and several email-keyed template routes trusted client-supplied identity parameters | Scope data to authenticated patient/doctor, enforce authorized doctor-patient relationships, restrict reports and exports to administrators |
| OTP abuse and leakage | Random or plaintext codes, no attempt limit, password reset displayed codes on delivery failure | Cryptographically generated hashed OTPs, expiration, attempt limits, database-backed request throttling and explicit email failure handling |
| Sensitive caching and uploads | Service worker cached arbitrary successful responses and debug URLs exposed media directly | Cache only static assets, invalidate old caches, private authenticated file responses and no-store response headers |
| Deployment failures | Repeated Django settings, old requirements, implicit SQLite fallback, deprecated static configuration, temporary file logging | PostgreSQL primary via Psycopg, Django 5.2 LTS, modern WhiteNoise storage, explicit runtime, bounded connection management, console logging and health check |
| Payment misrepresentation | Creating a Stripe intent was treated as payment success, cash was automatically completed and invoices were created too early | Hosted checkout, pending state, idempotency key, verified signed webhooks, amount/currency matching, status updates and verified invoice timestamps |
| Appointment conflicts | Check-then-save booking logic and emergency requests forcibly moved existing patients | Shared transactional booking/rescheduling services, row locks, normalized slot validation, availability checks, lookup indexes and confirmed-action audit records |
| Record loss | Cascading payment, no-show and reschedule foreign keys were removed with appointments | Nullable SET_NULL relationships preserve financial and workflow history |
| Reminders and email | Synchronous Gmail SMTP with silent failures and repeated periodic reminders | Resend HTTPS backend, optional SMTP, Celery tasks, bounded retries and reminder deduplication |
| UI inconsistency | Separate templates used conflicting colors, gradients and navigation patterns | Shared accessible teal/navy theme, responsive side navigation, light/dark mode, original homepage and AI interfaces |
| No AI boundary | No isolated knowledge retrieval or structured execution layer | Modular clinic_ai app, approved knowledge documents, retrieval and citations, explicit transactional confirmation, read-only analytics and reviewed summary workflow |

## Implementation

### PostgreSQL and deployments

- PostgreSQL is mandatory in normal settings, configured with DATABASE_URL and Psycopg 3. A separate migration-only SQLite settings module requires an explicitly selected disposable database copy.
- The Render blueprint has an HTTP health check and explicit Python runtime. Static files are collected during build and served by WhiteNoise. Gunicorn binds to the supplied port.
- Free Render deployment is intended for synthetic demos. Medical uploads and report storage are disabled by default in production until persistent storage is explicitly configured. Paid disk storage requires MEDIA_ROOT and ENABLE_PRIVATE_UPLOADS on the mounted service. The disk is not shared with independent workers.
- Docker Compose supports PostgreSQL, Redis and Qdrant, as well as optional application, worker and beat profiles. The CI workflow uses PostgreSQL and a Linux Gunicorn health smoke test.

### Authentication and payments

- Existing patient and doctor models and template sessions are retained. JWTs use separate access and refresh tokens, rotation and blacklisting. Session and token authorization checks the current profile password hash signature; password changes invalidate older credentials.
- Database-backed request throttling works independently of Redis. Administrative reporting requires a Django superuser. Legacy API resource writes without appropriate business services are restricted.
- Stripe checkout initiation creates/reuses a local pending record. Completion requires a matching signed event. Cash confirmation is a superuser action. Historical completed records are kept and separately labeled as requiring verification until reconciled.
- Appointment booking, cancellation and rescheduling use real IDs, prices and database rows. Existing clinic slot strings remain; emergency booking no longer displaces an existing patient automatically.

### AI features

- RAG supports TXT, Markdown and text-extractable PDF ingestion, bounded chunking, Gemini embeddings, Qdrant retrieval, citations from approved active chunks, local conversation history and a fallback when a provider or source is unavailable.
- Scheduling uses a constrained Gemini function declaration set for availability, upcoming appointments, booking, rescheduling, and cancellation. Write actions become patient-owned expiring proposals and only execute when confirmed. The actual service validates arguments and checks conflicts again.
- Doctor summaries use authorized source records and local extraction by default. Gemini generation is gated behind explicitly synthetic demonstration accounts and physician confirmation. Drafts and reviewed summaries are visibly distinguished; original records are preserved.
- Administrator analytics use fixed read-only ORM operations. A real-data chart and table display the selected result. The legacy booking model does not contain service type, so the service report uses documented procedure counts. Cancellation rates are computable for audited bookings after this upgrade.
- Feedback classification uses submitted ratings and approximate keyword themes. The original reviews remain unchanged.
- The optional no-show module uses local pandas/scikit-learn, weekday/time features, a dummy baseline and logistic regression, held-out evaluation and explicit insufficient-data behavior. When enabled and validation is adequate, estimates can order reminder processing without excluding any appointment.

### UI assets

The homepage, shared template theme, dashboard navigation, mobile layout and AI workflow pages were redesigned. Screenshots are stored under docs/screenshots and were taken using synthetic accounts. The built-in imagegen tool generated a unique illustration asset at static/cssfiles/clinic-hero.png. Prompt: original photorealistic horizontal healthcare website hero depicting a South Asian dentist and dental assistant in a bright contemporary Indian clinic, white and teal palette, professional reassuring daylight, no logos, signage, text, watermark or patient records. The depicted people and clinic are illustrative.

## Database migration inventory

| Migration | Purpose |
| --- | --- |
| home/0025_secure_credentials | Expand password and OTP fields, hash legacy plaintext values, invalidate existing OTPs and add attempt tracking |
| home/0026_payment_checkout | Stripe checkout identifier, cancellation state and preserved payment references |
| home/0027_appointment_integrity | Appointment indexes and preserved no-show/reschedule history |
| home/0028_verified_payment | Payment verification timestamp |
| home/0029_reminder_delivery | Reminder deduplication timestamp |
| home/0030_database_rate_limits | Shared persistent rate-limit buckets |
| clinic_ai/0001_initial | Knowledge documents/chunks, messages, appointment proposals and reviewed summaries |

## Safe SQLite-to-PostgreSQL transfer

The following procedure was rehearsed using a synthetic SQLite database at migration 0024 and an empty isolated PostgreSQL target. The rehearsal verified one linked patient, doctor and appointment and a usable hashed legacy password. The user's real database was not read into the test fixture, migrated or modified.

1. Stop the legacy application for a consistent backup. Save the SQLite database and media privately.
2. Create a new empty PostgreSQL database using a dedicated role. Configure private .env with its DATABASE_URL.
3. Make a disposable copy of the SQLite database in the ignored transfer directory. Apply migrations only to this copy.
4. Export the copied and migrated records into an ignored fixture. Store it as sensitive data.
5. Apply migrations to the new PostgreSQL database, then import into the empty target.
6. Verify counts and relationships for all clinical models and representative workflows before switching the application. Retain the original backup and copy the media separately to the private configured storage.

```powershell
New-Item -ItemType Directory -Force legacy-transfer
Copy-Item db.sqlite3 legacy-transfer/source.sqlite3
$env:LEGACY_SQLITE_COPY = (Resolve-Path legacy-transfer/source.sqlite3).Path
python manage.py migrate --settings=dentalmanagement.legacy_settings
python manage.py dumpdata home auth.User auth.Group --natural-foreign --natural-primary --indent 2 --output legacy-transfer/clinic.json --settings=dentalmanagement.legacy_settings
python manage.py migrate
python manage.py loaddata legacy-transfer/clinic.json
```

Inspect legacy third-party tables, star ratings, background schedules and any additional application-specific records before migration if they were used. Sessions and existing OTPs must be re-established. The local schema uses legacy email string references for appointments, so verify consistency between visit records and patient/doctor identities.

## Remaining work and production gates

- Rotate the exposed Django secret and SMTP app password at their source. Set a new key in local and deployment environments, configure provider keys, and revoke old credentials.
- Run integrations with valid test-mode Stripe webhook credentials, a verified Resend sending domain, Gemini and private Qdrant. The local automated suite mocks these providers or signs synthetic webhook payloads; actual live provider calls were not performed.
- Review and reconcile old Stripe or cash payment history. Partial refunds require administrative reconciliation. Existing legacy slot collisions should be investigated before adding stricter database uniqueness constraints.
- Complete any required role-aware API mutations on legacy read-only resources, and evaluate per-doctor availability calendar requirements. The shared templates remain the primary interface for those workflows.
- Review live patient access, backup/restore, data retention, privacy agreements, logging, encryption at rest, clinician oversight and security controls before admitting real patient records. The upgrade is not an independent clinical or compliance certification.
- Use a real persistent private storage solution and correct service plans. Object storage across multiple Render services would require a storage backend configuration beyond the single-service filesystem mount implemented here.
- Docker daemon was not active locally. Compose configuration was parsed, but containers and Render were not launched. Gunicorn's Linux startup is configured as a CI smoke test; it cannot be verified using Windows-native Gunicorn.
- HSTS subdomain coverage and browser preload are opt-in because they affect the user's entire domain. Configure SECURE_HSTS_INCLUDE_SUBDOMAINS and SECURE_HSTS_PRELOAD only after validating all applicable HTTPS subdomains.
- Generative answers can still be imperfect even with valid citations. A human must evaluate the knowledge content and generated summaries before real-world use. Optional no-show model evaluation was performed on synthetic examples only; no production performance claim is made.

## Local and Render instructions

The main [README](README.md) contains the exact Windows commands, environment reference, PostgreSQL setup, Docker and provider setup, API endpoints, screenshots and Render steps. Official deployment and provider references:

- [Render Django deployment guide](https://render.com/docs/deploy-django)
- [Render free service limitations](https://render.com/docs/free)
- [Render persistent disks](https://render.com/docs/disks)
- [Stripe hosted checkout](https://docs.stripe.com/payments/existing-customers?platform=web&ui=stripe-hosted)
- [Resend email API](https://resend.com/features/email-api)
- [Gemini content generation API](https://ai.google.dev/api/generate-content)
- [Gemini embeddings API](https://ai.google.dev/api/embeddings)
- [Qdrant vector search](https://qdrant.tech/documentation/search/search/)

## Executed verification

| Check | Actual result |
| --- | --- |
| Python runtime | Local Python 3.11.9; deployment runtime pinned to 3.11.14 |
| Dependency compatibility | pip check: no broken requirements; Django 5.2.20, Psycopg 3.3.10, DRF 3.18.3, Celery 5.7.0, WhiteNoise 6.12.0, Stripe 14.3.0, pypdf 6.21.4, pandas 3.1.2 and scikit-learn 1.9.1 installed in isolated environment |
| PostgreSQL migration | Fresh PostgreSQL 18 test cluster applied all home 0001–0030, clinic_ai and third-party migrations successfully |
| Migration drift | makemigrations --check --dry-run: no changes detected |
| Database integrity | Synthetic SQLite 0024 upgraded and imported into empty PostgreSQL. One patient, one doctor, one linked appointment and legacy password hash verified |
| Django system checks | manage.py check: zero issues |
| Production settings | manage.py check --deploy: two HSTS warnings (subdomain coverage and preload are opt-in) |
| Automated tests | 22 tests executed; all passed, including optional model tests, synthetic TXT/PDF ingestion, signed webhook, email failure, OTP, JWT, scoped access, booking, citation validation and proposal confirmation |
| Static files | collectstatic --noinput: successful |
| Browser smoke | Chromium: homepage, synthetic login, patient dashboard, clinic assistant, mobile width and dark mode passed; screenshots captured |
| Compose | docker compose config --quiet: success; Docker daemon unavailable for actually running containers |
| Linux Gunicorn / Render | CI configuration added; no execution of Linux Gunicorn or public deployment locally |

The final 22-test run used PostgreSQL through Psycopg. The test database was temporary and distinct from the user's SQLite data. The synthetic migration source, target test cluster and virtual environment remain ignored locally.

## Changed files

The following paths were changed or newly created. Original migrations 0001–0024 are unchanged.

### .github

- `.github/workflows/django.yml`

### Repository root

- `.dockerignore`
- `.env.example`
- `.gitattributes`
- `.gitignore`
- `.python-version`
- `Dockerfile`
- `README.md`
- `UPGRADE.md`
- `build.sh`
- `compose.yaml`
- `render.yaml`
- `requirements-dev.txt`
- `requirements-ml.txt`
- `requirements.txt`
- `.python-version`
- `start_and_open.py`

### clinic_ai

- `clinic_ai/__init__.py`
- `clinic_ai/admin.py`
- `clinic_ai/analytics.py`
- `clinic_ai/apps.py`
- `clinic_ai/booking.py`
- `clinic_ai/knowledge.py`
- `clinic_ai/migrations/0001_initial.py`
- `clinic_ai/migrations/__init__.py`
- `clinic_ai/models.py`
- `clinic_ai/prediction.py`
- `clinic_ai/providers.py`
- `clinic_ai/tasks.py`
- `clinic_ai/tests.py`
- `clinic_ai/urls.py`
- `clinic_ai/views.py`

### dentalmanagement

- `dentalmanagement/celery.py`
- `dentalmanagement/legacy_settings.py`
- `dentalmanagement/settings.py`
- `dentalmanagement/urls.py`

### docs

- `docs/screenshots/clinic-assistant-mobile.png`
- `docs/screenshots/clinic-assistant.png`
- `docs/screenshots/home.png`
- `docs/screenshots/patient-dashboard.png`

### home

- `home/admin.py`
- `home/api_urls.py`
- `home/api_views.py`
- `home/appointments.py`
- `home/apps.py`
- `home/authentication.py`
- `home/email_backend.py`
- `home/email_service.py`
- `home/management/__init__.py`
- `home/management/commands/__init__.py`
- `home/management/commands/seed_demo.py`
- `home/middleware.py`
- `home/migrations/0025_secure_credentials.py`
- `home/migrations/0026_payment_checkout.py`
- `home/migrations/0027_appointment_integrity.py`
- `home/migrations/0028_verified_payment.py`
- `home/migrations/0029_reminder_delivery.py`
- `home/migrations/0030_database_rate_limits.py`
- `home/models.py`
- `home/payments.py`
- `home/permissions.py`
- `home/rate_limits.py`
- `home/reports.py`
- `home/schema.py`
- `home/security.py`
- `home/serializers.py`
- `home/tasks.py`
- `home/tests.py`
- `home/urls.py`
- `home/utils.py`
- `home/views.py`

### scripts

- `scripts/browser_smoke.py`

### static

- `static/clinic-theme.js`
- `static/cssfiles/aboutusstyle.css`
- `static/cssfiles/ai.css`
- `static/cssfiles/appointmentliststyle.css`
- `static/cssfiles/appointmentpagestyle.css`
- `static/cssfiles/bookappointmentstyle.css`
- `static/cssfiles/bookemergencyappointmentstyle.css`
- `static/cssfiles/clinic-hero.png`
- `static/cssfiles/clinic-home.css`
- `static/cssfiles/clinic-theme.css`
- `static/cssfiles/contactusstyle.css`
- `static/cssfiles/doctorpagestyle.css`
- `static/cssfiles/doctorschedulestyle.css`
- `static/cssfiles/emergencyappointmentstyle.css`
- Superseded homepage stylesheet `static/cssfiles/indexstyle.css` removed after confirming the legacy homepage uses `clinic-home.css`.
- `static/cssfiles/loginstyle.css`
- `static/cssfiles/otpstyle.css`
- `static/cssfiles/prescriptionstyle.css`
- `static/cssfiles/registrationstyle.css`
- `static/cssfiles/responsive-base.css`
- `static/cssfiles/userdetailsstyle.css`
- `static/cssfiles/userhistorystyle.css`
- `static/cssfiles/userhomepstyle.css`
- `static/service-worker.js`

### templates

- `templates/aboutus.html`
- `templates/add_medical_record.html`
- `templates/advanced_search.html`
- `templates/ai_base.html`
- `templates/ai_booking.html`
- `templates/ai_chat.html`
- `templates/ai_insights.html`
- `templates/ai_summary.html`
- `templates/analytics_dashboard.html`
- `templates/appointmentlist.html`
- `templates/appointmentpage.html`
- `templates/bookappointment.html`
- `templates/bookemergencyappointment.html`
- `templates/clinic_head.html`
- `templates/clinic_navigation.html`
- `templates/contactus.html`
- `templates/create_recurring_appointment.html`
- `templates/create_treatment_plan.html`
- `templates/doctor_dashboard.html`
- `templates/doctor_profile.html`
- `templates/doctorpage.html`
- `templates/doctorschedule.html`
- `templates/emergencyappointmentpage.html`
- `templates/enable_2fa.html`
- `templates/export_data.html`
- `templates/generate_report.html`
- `templates/index.html`
- `templates/join_waitlist.html`
- `templates/login.html`
- `templates/mark_no_show.html`
- `templates/medical_records.html`
- `templates/notifications.html`
- `templates/offline.html`
- `templates/otp.html`
- `templates/patient_dashboard.html`
- `templates/payment.html`
- `templates/payment_history.html`
- `templates/payment_success.html`
- `templates/prescription.html`
- `templates/rate_doctor.html`
- `templates/registrationpage.html`
- `templates/reschedule_appointment.html`
- `templates/treatment_plan_details.html`
- `templates/userdetail.html`
- `templates/userhistory.html`
- `templates/userhomepage.html`
- `templates/verify_2fa.html`
- `templates/view_reports.html`
- `templates/view_treatment_plans.html`
