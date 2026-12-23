# React / Django architecture

The existing Django backend remains at the repository root. React lives exclusively under frontend/.

```mermaid
flowchart LR
    B[Browser: React, TypeScript, Vite] -->|Same-origin HTTPS API and HttpOnly cookies| V[Vercel static frontend and rewrites]
    V -->|API / authenticated files| D[Django / Django REST Framework on Render]
    D --> P[(PostgreSQL)]
    D --> R[(Redis)]
    R --> C[Celery worker and Beat]
    D --> A[Clinic AI services]
    C --> A
    A --> G[Gemini]
    A --> Q[(Qdrant)]
    D --> S[Stripe Checkout]
    S -->|Signed webhook| D
    C --> E[Resend HTTPS email or SMTP]
    D --> M[Private persistent medical files and reports]
    L[Legacy Django templates and administration] --> D
```

## Browser authentication and privacy

- The browser retrieves a CSRF token through /api/v1/web/session/ and sends it on mutations.
- The portal uses secure HttpOnly JWT access and rotating refresh cookies for patients and doctors, with a Django session maintained for existing private downloads and template navigation. Administrator authentication uses Django's administrator session and permissions. Existing bearer-token API routes remain available for non-browser clients.
- The frontend keeps the masked CSRF token in memory. Tokens, authenticated medical data, and responses are excluded from localStorage, sessionStorage and PWA caches.
- React's TanStack Query cache is in memory and cleared on logout. The PWA caches only an entirely public offline page.
- React accesses Django through a same-origin Vite proxy locally and Vercel rewrites in production. Django remains the only application backend; Node is frontend tooling.

## Data and deployment boundaries

The original migration history and data are retained. A local development database can be empty or imported with the documented safe transfer process. Render's ephemeral filesystem is unsuitable for live medical attachments. Deploying shared private files across web services and workers needs explicit persistent storage configuration.

Django administration is retained at /admin/ and linked from the React administrator workspace. Sensitive administration and legacy import/export actions remain available there while their replacements are evaluated.
