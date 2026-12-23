# DentalCare — Dental Management System

Django application for dental clinic appointments, patient records, payments, treatment plans, notifications and clinic administration. The upgrade retains the existing patient and doctor models, templates and migration history.

## Quick start (Windows)

Install Python 3.11 and PostgreSQL 17/18, or Docker Desktop. From the repository root in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Copy the newly generated secret into the private .env file and update its database URL to the new PostgreSQL database. Preserve your existing private environment file if present. For local development, use DEBUG=True and DATABASE_SSL_REQUIRE=False.

Start the development database:

```powershell
docker compose up -d db
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Visit http://127.0.0.1:8000. Django administration is at /admin/. The health endpoint is /health/.

For a native PostgreSQL installation, create an empty database and a dedicated non-superuser role with ownership of that database using the PostgreSQL tools. Set DATABASE_URL to postgresql://ROLE:PASSWORD@127.0.0.1:5432/DATABASE (URL-encode special characters in passwords). Keep the database bound to localhost for development. Database migration requires the role to create and alter tables in its own schema.

For demonstrations using only synthetic accounts:

```powershell
$env:DEMO_PASSWORD = Read-Host "Enter a strong synthetic demo password"
python manage.py seed_demo
Remove-Item Env:DEMO_PASSWORD
```

The command creates patient@synthetic.example.test and doctor2@synthetic.example.test, doctor3@synthetic.example.test only if they do not already exist. Use the password you supplied. Use console email locally, which prints notification content to the development terminal. Never enable console email with real patient data.

## Architecture and stack

- Django 5.2 LTS, Django REST Framework, React, TypeScript and Vite, with legacy Django templates retained.
- PostgreSQL via Psycopg 3. Session authentication for web workflows; JWT with refresh rotation and blacklist for clinic APIs.
- Gemini REST API for knowledge embeddings, grounded responses and structured appointment/analytics function calling.
- Qdrant vector search for administrator-approved clinic knowledge.
- Stripe hosted Checkout and signed webhook verification; offline cash payment confirmation by a superuser.
- Django email backend with Resend HTTPS delivery or configurable SMTP. Celery and Redis are optional for notification tasks, scheduled reminders and ingestion.
- WhiteNoise and Gunicorn for deployment; Docker Compose; GitHub Actions for PostgreSQL verification.
- Optional pandas/scikit-learn no-show prediction and aggregate rating-based review sentiment.

Existing core models remain in home and the AI module is isolated in clinic_ai. Important relationships:

| Model | Relationships and purpose |
| --- | --- |
| UserDetail, DoctorDetail | Existing email-keyed patient and doctor identities |
| bookappointment, appointmenthistory | Active scheduling and completed visit history; email references |
| MedicalRecord, MedicalImage, PatientAllergy | Patient and treating doctor records; private images |
| Payment | Patient, doctor and optional appointment; provider identifiers, status and verification timestamp |
| TreatmentPlan, TreatmentSession | Patient, doctor and documented sessions |
| DoctorRating, AppointmentFeedback, Notification | Ratings, feedback and patient/doctor notices |
| TwoFactorAuth, UserRole, AuditLog | Authentication challenges, roles and audit entries |
| KnowledgeDocument, KnowledgeChunk | Approved sources and retrieval metadata |
| ChatMessage, AppointmentProposal, ReviewedSummary | Patient chat history, explicit action confirmation and doctor-reviewed drafts |

## Database migration and preservation

All original migrations 0001–0024 remain. Additional migrations:

- 0025_secure_credentials: larger password and OTP fields, legacy password hashing, invalidation of old challenges.
- 0026_payment_checkout: checkout identifiers, cancellation state and preserving payment rows when appointments are removed.
- 0027_appointment_integrity: appointment lookup indexes and preservation of no-show/reschedule records.
- 0028_verified_payment: payment verification timestamp.
- 0029_reminder_delivery: reminder deduplication marker.
- 0030_database_rate_limits: shared database-backed rate limiting.
- 0031_review_publication: consent and moderation for public doctor reviews.
- clinic_ai/0001_initial: knowledge, messages, proposals and summaries.

Existing completed legacy payments lack verified_at and require reconciliation before invoices or verified revenue reporting. A PostgreSQL migration is not run against the user's existing SQLite database automatically.

Follow the [safe transfer instructions](UPGRADE.md). Always restore into a newly created empty PostgreSQL database and verify row counts and relationships. Never upload the generated fixture, SQLite backups, media contents or real patient records to GitHub.

## Docker Compose

```powershell
docker compose up -d db
docker compose --profile ai up -d qdrant
docker compose --profile app up --build web
```

The local PostgreSQL and Qdrant volumes persist. The application is exposed only to localhost. For background tasks, set REDIS_URL=redis://redis:6379/0 in .env for the Compose web service, start db and run the app migration first; then:

```powershell
docker compose --profile background up --build -d redis worker beat
```

For native Windows development, use REDIS_URL=redis://127.0.0.1:6379/0 and run the worker using a solo pool. With no REDIS_URL, non-essential queued notifications use a local synchronous best-effort mode and periodic jobs are inactive.

## Configuration reference

| Variable | Purpose |
| --- | --- |
| SECRET_KEY | Required private Django key; rotate the previously exposed key |
| DEBUG, ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS, SECURE_HSTS_INCLUDE_SUBDOMAINS, SECURE_HSTS_PRELOAD | Environment/security configuration; comma-separated origins and hosts |
| DATABASE_URL, DATABASE_SSL_REQUIRE | PostgreSQL URL; SSL required by default in production |
| MEDIA_ROOT, ENABLE_PRIVATE_UPLOADS | Private persistent upload/report directory; uploads disabled by default in production |
| REDIS_URL, ENABLE_REDIS_CACHE | Optional task broker and opt-in Redis cache; rate limiting uses PostgreSQL |
| EMAIL_BACKEND, DEFAULT_FROM_EMAIL | Use Resend backend, SMTP or local console |
| RESEND_API_KEY | Resend sending key (automatically selects HTTPS backend unless EMAIL_BACKEND is overridden) |
| EMAIL_HOST, EMAIL_PORT, EMAIL_USE_TLS, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD | Optional SMTP settings |
| STRIPE_SECRET_KEY, STRIPE_PUBLISHABLE_KEY, STRIPE_WEBHOOK_SECRET | Stripe account and signed webhook configuration |
| GEMINI_API_KEY, GEMINI_MODEL, GEMINI_EMBEDDING_MODEL, GEMINI_EMBEDDING_DIMENSION | Gemini models and credentials |
| QDRANT_URL, QDRANT_API_KEY, QDRANT_COLLECTION | Vector service location and collection |
| ENABLE_NO_SHOW_PRIORITIZATION | Optional reminder ordering using validated local predictions |
| AI_SYNTHETIC_SUMMARIES | Enable external generation for explicitly synthetic demonstration patient domains only |
| CORS_ALLOWED_ORIGINS | Optional trusted browser API origins |
| DEMO_PASSWORD | Temporary environment variable used only by the synthetic seed command |

All secret values are supplied privately. Do not copy actual .env values into screenshots, logs or issues.

## Gemini and Qdrant setup

1. Obtain a Gemini API key, confirm that the configured text and embedding models are available to your account, and set GEMINI_API_KEY.
2. Start local Qdrant via the AI Compose profile or configure a private hosted instance and key. Use HTTPS for a remote provider.
3. Enable persistent private uploads. In Django admin, open Clinic AI → Knowledge documents. Upload a UTF-8 TXT/Markdown file or a text-extractable PDF. Only publish reviewed, non-patient-specific clinic policies. Mark it approved and select **Index approved clinic knowledge**. Ingestion creates the vector collection when needed and stores chunks.
4. Sign in as a synthetic patient. Try /ai/chat/ or /ai/appointments/.

The chat returns citations from indexed, currently approved source chunks. It refuses unsupported answers when no matching source is found or the returned references are invalid. Language generation remains probabilistic. Booking tool results use database rows, actual configured clinic scheduling slots and prices. Booking/reschedule/cancel proposals expire in ten minutes and require explicit confirmation.

The doctor summary workflow is accessible from the schedule. Local summaries extract documented facts; external AI is available only in the explicitly enabled synthetic demonstration mode and requires the doctor to confirm the data is synthetic. All drafts must undergo doctor review. Administrator insights use a fixed set of read-only ORM operations. Rating-based sentiment is aggregate and keyword themes are approximate.

Enable optional local ML:

```powershell
python -m pip install -r requirements-ml.txt
```

Use AI insights → No-show risk evaluation. ENABLE_NO_SHOW_PRIORITIZATION=True enables ranking of ordinary reminder delivery when the optional model has sufficient validation quality. It requires sufficient labeled examples and reports held-out baseline and logistic regression metrics. Results are advisory for reminders and may be withheld due to insufficient validation quality. The current scheduling schema uses standard clinic slots. Per-doctor availability calendars are a remaining enhancement.

## Email provider setup

For Resend, verify a sending domain, generate a send-only key, configure RESEND_API_KEY and DEFAULT_FROM_EMAIL, and leave EMAIL_BACKEND unset or set it to home.email_backend.ResendEmailBackend. SMTP remains supported through the configured environment variables. For local synthetic testing use django.core.mail.backends.console.EmailBackend. A successful provider response indicates acceptance, and final inbox delivery depends on the provider.

Rotate the previously exposed SMTP app password and revoke the old credential in the mail account. A secret removed from source may remain in Git history; credential rotation is mandatory.

## Stripe test-mode setup

Set keys from Stripe test mode. Do not use live keys when DEBUG=True.

Run your application and configure a Stripe test webhook to /stripe/webhook/ using the webhook signing secret, subscribing to:

- checkout.session.completed
- checkout.session.async_payment_succeeded
- checkout.session.async_payment_failed
- checkout.session.expired
- charge.refunded

Hosted Checkout redirects patients to Stripe. A signed event with matching checkout identifier, amount and currency is required to complete an online payment. The return page reports the current recorded status. Cash remains pending until a superuser confirms receipt in Django admin. Old payment records need reconciliation. Full refunds update status; partial refunds require administrative reconciliation.

## REST API

The base URL is /api/v1/. Swagger and the OpenAPI schema (/api/v1/docs/ and /api/v1/schema/) are restricted to superusers. Use Authorization: Bearer <access-token> for patient/doctor APIs.

| Endpoint | Purpose |
| --- | --- |
| POST auth/register/ | Register patient with hashed password |
| POST auth/login/ | Obtain access/refresh tokens, or a two-factor challenge |
| POST auth/request-2fa/ | Request a challenge after credential verification |
| POST auth/verify-2fa/ | Send challenge and otp_code to obtain tokens |
| POST auth/refresh/ | Rotate refresh token |
| POST auth/revoke/ | Revoke refresh token |
| GET doctors/ | Search providers |
| GET users/, medical-records/, payments/, notifications/, treatment-plans/ | Scoped account data |
| GET/POST appointments/ | List/book authenticated patient appointments |
| PATCH/DELETE appointments/{id}/ | Reschedule/cancel an owned appointment |
| GET statistics/ | Administrative data only |

Most legacy resource CRUD endpoints are now read-only until role-aware write services are integrated. Existing authenticated template forms remain available for supported workflows.

## Deploy on Render

For a synthetic demonstration only:

1. Open Render and create a Blueprint from the repository. The render.yaml requests a free web service. Create a PostgreSQL database separately if your workspace does not have one already.
2. Set SECRET_KEY (the Blueprint generates this). In the web service's Environment settings, add DATABASE_URL using the internal connection URL of the existing Render PostgreSQL database. Set explicit CSRF_TRUSTED_ORIGINS and ALLOWED_HOSTS if adding a custom domain.
3. Set optional provider credentials for your test integrations. Leave ENABLE_PRIVATE_UPLOADS=False on an ephemeral filesystem.
4. Render installs requirements and collects static assets using build.sh. Its startup command applies migrations and starts Gunicorn on the platform-supplied port.
5. Check /health/ after deployment. HTTP 200 with {"status":"ok"} confirms the database is reachable. A 503 indicates database connectivity is unavailable.
6. Use synthetic records only until deployment and privacy requirements are verified. Test account creation, booking, signed Stripe webhook and AI fallback in the target environment.

For production, select suitable paid PostgreSQL and web service plans. Attach a persistent disk to the web service or configure appropriate private object storage for all user files and reports; with a Render disk, mount /var/data, set MEDIA_ROOT=/var/data/dental-media and ENABLE_PRIVATE_UPLOADS=True. Ensure backup, restore and access policies are tested. The disk-backed option supports one web instance and is not shared with independent workers; use application-accessible private object storage if workers must ingest documents or generate reports. Keep background workers disabled when shared storage is unavailable.

Render free web instances can sleep, cannot retain local files across restarts and block outbound SMTP ports. Free PostgreSQL instances have limits and expiration. Dedicated background workers, persistent disks and production-grade databases may require paid plans. Review the current [Render limitations](https://render.com/docs/free), [storage documentation](https://render.com/docs/disks) and [Django deployment guide](https://render.com/docs/deploy-django).

## Validation

```powershell
python -m pip check
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --noinput
python manage.py collectstatic --noinput
docker compose config --quiet
```

Run tests only on an isolated PostgreSQL instance with a role able to create a temporary test database. GitHub Actions repeats these checks and runs a Linux Gunicorn health smoke test.

## Privacy and known limitations

This is an engineering upgrade, with live integrations and production security assurance dependent on the target infrastructure, configured credentials and review. Do not transmit identifiable patient records to Gemini. Use synthetic data for screenshots, examples and external service tests. Restrict admin access, rotate credentials, retain reliable encrypted backups, audit access and configure required provider agreements. The deployment has not been publicly launched by this work.

The test suite mocks AI provider requests and does not validate clinical quality or deliverability. Free demos do not provide production-grade persistent medical storage. Appointment times remain legacy strings with transactional conflict protection; reconciliation of historical overlapping slots and payments should be reviewed before adding strict database uniqueness constraints. Review legacy CSV exports, historical reports and remaining API write workflows before processing real patient information.
## Browser verification (optional)

Install the browser-test dependencies with `python -m pip install -r requirements-dev.txt`. Run the application on an isolated seeded development database at http://127.0.0.1:18080. Set DEMO_PASSWORD to the same temporary synthetic password used when seeding. If using an installed Chromium browser, set BROWSER_EXECUTABLE to its executable path; otherwise install Playwright Chromium with `python -m playwright install chromium`. Run `python scripts/browser_smoke.py` to verify login, dashboard navigation, mobile layout and theme switching, and update the screenshots.
## React frontend (new portal)

The Django template interface remains on **http://127.0.0.1:8000** for continuity. The React portal runs at **http://127.0.0.1:5173** and uses the same Django backend and database.

### Windows startup

In the project root, start Django and the prepared local PostgreSQL instance:

```powershell
.\start_local.ps1
```

In a second PowerShell terminal:

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev
```

For a backend running at a different localhost port, set VITE_DJANGO_URL in frontend/.env.local. Leave VITE_API_BASE empty to use the development proxy. The browser portal uses HttpOnly authentication cookies and CSRF; no backend secrets should enter the Vite environment.

To create an administrator while the database is available:

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

Login through the portal by choosing Admin account type and using the Django administrator username. Patient/doctor registration and authentication continue to use the existing account models.

### Frontend production build

```powershell
npm --prefix frontend ci
npm --prefix frontend run test
npm --prefix frontend run build
```

### Docker

The app profile now includes an optional Nginx-hosted React frontend built with Node.js and a Python Django backend. When intentionally using the isolated Docker development database, configure .env appropriately for Docker rather than pointing the container at the Windows-native database.

```powershell
docker compose --profile app up --build -d
```

The frontend is on port 5173. The Vite development server and Docker frontend should use different ports if running both.

### Deployment to Vercel and Render

1. Create a Render Blueprint from this repository. It creates or associates the Django web service. Use your existing Render PostgreSQL database or create one separately if needed. Copy its internal database URL into the web service's `DATABASE_URL` environment variable. The runtime is pinned by `.python-version`; the build and start commands are in `render.yaml`. Confirm the service's `/health/` returns HTTP 200.
2. In Render, configure `RESEND_API_KEY` and `DEFAULT_FROM_EMAIL` using a verified sending domain. The Blueprint uses the Resend HTTPS backend because free Render services block SMTP. Optional AI and Stripe keys remain private in Render only.
3. In Vercel, import the repository, choose root directory `frontend`, framework Vite and Node.js 24.x. Set the environment variable `RENDER_BACKEND_URL` to your exact Render HTTPS service origin, for example `https://your-service.onrender.com`. The build-time configuration in `frontend/vercel.mjs` validates the origin, proxies Django paths and handles React Router deep links. Leave `VITE_API_BASE` unset. The configuration deploys static files only.
4. After Vercel assigns your frontend domain, set `FRONTEND_PUBLIC_URL` in Render to the exact Vercel HTTPS origin. Django adds this origin to trusted CSRF origins and allowed hosts. Redeploy Render. If a custom frontend domain is configured later, update this setting. Configure `CORS_ALLOWED_ORIGINS` only for additional separately authorized API clients.
5. Create a Django superuser with `python manage.py createsuperuser` in the Render Shell on a supported plan. For a free demonstration, use the external connection URL from your Render PostgreSQL dashboard with the command below, from your local repo. This creates the admin in the new hosted database; it does not transfer local patient data.

   ```powershell
   $previousDatabaseUrl = $env:DATABASE_URL
   $previousSsl = $env:DATABASE_SSL_REQUIRE
   try {
       $env:DATABASE_URL = Read-Host 'Render PostgreSQL external connection URL'
       $env:DATABASE_SSL_REQUIRE = 'True'
       .\.venv\Scripts\python.exe manage.py createsuperuser
   } finally {
       $env:DATABASE_URL = $previousDatabaseUrl
       $env:DATABASE_SSL_REQUIRE = $previousSsl
   }
   ```

6. Configure Stripe test-mode webhook at `https://your-service.onrender.com/stripe/webhook/` with the signing secret. Test OTP delivery to a synthetic or authorized account, patient booking, doctor consultation, administrator authentication, API routing, and payment verification in the deployed environment. Real medical records require durable private storage and the production controls described above.

The free Blueprint is for demonstration. Existing hosted data is retained when the same database connection is used, and the local database is never copied automatically. The current repository's older history contains an environment file; rotate all credentials previously committed before configuring production. The deployment files themselves contain no live keys.

### Migration audit and architecture

- [Feature parity inventory](docs/REACT_MIGRATION_AUDIT.md)
- [Architecture diagram](docs/ARCHITECTURE.md)

The React portal is being verified incrementally. Retain legacy pages until the corresponding workflows meet their verification criteria. Django administration remains reachable through the React administrator sidebar.
