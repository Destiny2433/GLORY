# GLORY Concert Platform

A Flask-powered concert website and private event operations dashboard for ECWA GLORY Concert. The public experience focuses on concert information, programme details, ministers, media, livestreams, announcements, contact and voluntary support.

## Product scope

- Public cinematic concert website with responsive editorial styling
- Event and programme publishing
- Minister and performer profiles
- Gallery and video content
- YouTube livestream information
- Public concert announcements and optional browser push notifications
- Contact enquiries
- Voluntary support information, separate from free attendance
- SEO metadata, sitemap, robots.txt and structured event data
- Private admin dashboard with event, minister, gallery, content and notification management
- Admin-only installable PWA; the public website is not a PWA
- Admin push subscription metrics and application/database health status
- Privacy-conscious first-party page-view analytics (page paths and broad device class; no IP addresses stored)

## Explicit exclusions

- No attendee registration form or attendee registration database
- No ticketing, ticket sales or attendee QR check-in; attendance is free and open
- No sponsor or partnership management
- No public-facing PWA
- No social media campaign manager, promotional poster manager, referral tracking, email marketing, influencer tracking or media-partner tracking
- No volunteer application form; the legacy `/volunteer` URL redirects to Contact

## Development

1. Create and activate a Python virtual environment.
2. Install dependencies with `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and set `DATABASE_URL`, a strong `FLASK_SECRET_KEY`, and `ADMIN_PASSWORD_HASH`.
4. Start the app with `gunicorn app:app` (or `python app.py` for local development).
5. Open `http://127.0.0.1:5000`.

The PostgreSQL/SQLite schema is initialized by the application. Do not commit `.env`, local databases, uploads, virtual environments, or cache files. Prefer `ADMIN_PASSWORD_HASH` in production; generate a Werkzeug-compatible hash with `werkzeug.security.generate_password_hash`.

## Web Push

Generate a VAPID key pair and set `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, and `VAPID_SUBJECT`. Push requires HTTPS in production (localhost is permitted for local development). Visitors opt in from `/notifications`; administrators enable their own alerts from the authenticated Admin Dashboard. A browser subscription can belong to both audiences. Published events can notify active public subscribers; administrator broadcasts can target the admin audience.

If a broadcast reports zero deliveries, check Render logs, VAPID configuration, and active subscription counts. The public and private VAPID keys must be a matching pair.

## Admin PWA

The installable manifest is linked only from the authenticated admin dashboard and starts at `/admin`. The root-scope service worker also supports browser push subscriptions on the public notifications page; that does not make the public website installable as a PWA.

## Production

Render start command: `gunicorn app:app`. Set `FLASK_DEBUG=0`, use HTTPS, configure Supabase PostgreSQL and the `gallery` Storage bucket, keep secrets in Render environment settings, and maintain database backups. `/health` verifies application/database reachability.

## Validation

Run `python -m py_compile app.py main.py` for Python syntax validation. Install the project requirements and `requirements-dev.txt`, then run `pytest -q` for application tests. Real push delivery and the installable PWA must be verified on an HTTPS deployment with valid VAPID credentials and a real browser.
