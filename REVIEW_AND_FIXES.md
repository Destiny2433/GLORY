# GLORY Concert — Updated Review and Build Notes

## Product direction applied
GLORY is treated as a concert website and event operations platform, not a church-management portal.

### Explicitly excluded
- Attendee registration forms, attendee records, registration confirmations and attendee QR check-in
- Tickets and ticket sales; concert attendance remains free and open
- Sponsors and partnerships
- Public-facing PWA
- Social media campaign manager, promotional poster manager, referral tracking, campaign-specific registration links, social engagement analytics, email marketing, influencer tracking and media-partner tracking
- Volunteer application form

The legacy `/volunteer` URL redirects to the contact page. The old volunteer application page and volunteer detail template are not included in this package. The legacy database table/columns are left intact for compatibility with existing deployed databases; the public application flow is retired.

## Design updates
- Added a mature editorial visual layer using deep navy, restrained warm gold, warm neutral surfaces and refined typography.
- Reduced overly decorative styling in favour of clear hierarchy, spacing, readable content and understated interactions.
- Added consistent mobile refinements for public navigation, cards, page layouts and footer.
- Added a dedicated admin visual layer for dashboard panels, forms, navigation, focus states and status indicators.
- Created correctly sized square 192px and 512px admin PWA icons.

## Admin and operational updates
- Updated admin dashboard metrics for published events, ministers, gallery content, website enquiries, active visitor push devices and active admin push devices.
- Added a live application/database health check using `/health`.
- Added privacy-conscious first-party page-view analytics. It records public page paths and broad device class only; it does not store IP addresses or full user-agent strings.
- Added a dashboard editor for voluntary support/donation details. The public support page reads these values from `site_settings`.
- Retained event, minister, gallery, contact-message and push-notification management.
- Kept the PWA manifest linked only from the authenticated admin dashboard and protected the manifest endpoint with admin authentication.
- The root-scope service worker remains available to support browser push subscriptions on the public notification page. This does not make the public site installable as a PWA.
- Removed the event registration toggle and public event registration CTA. The legacy database column remains unused for compatibility.

## Push notifications
The previous push repairs remain in place: service worker registration before subscription, dual visitor/admin audience support for one browser endpoint, CSRF-aware subscription calls, expired endpoint handling and clearer delivery diagnostics. A real delivery test still requires HTTPS, valid matching VAPID keys and actual subscribed browsers.

## SEO
Existing SEO metadata, canonical tags, event structured data, robots.txt, sitemap.xml and text discovery files are retained. The public content remains indexable while private admin routes remain excluded from search crawling.

## Validation performed for this package
- Python syntax compilation: passed for `app.py` and `main.py`.
- Jinja template syntax parsing: passed for all included templates.
- CSS parser checks: passed for all CSS files.
- Template endpoint references: all checked references resolve to a Flask endpoint or `static`.
- Local static template assets: all checked references exist.
- PWA manifest: valid JSON and both icon files exist.
- Support settings upsert: SQLite compatibility simulation passed.

## Validation not completed
Flask, psycopg2, pywebpush and Supabase dependencies are not installed in this execution environment, and package installation could not reach the package index. Therefore the Flask integration suite, real browser layout, Render deployment and live push delivery were not run here. Run `pip install -r requirements.txt -r requirements-dev.txt` and `pytest -q` in the project environment, then verify on the deployed HTTPS site.

## Deployment checklist
1. Keep `.env` private; configure environment variables in Render.
2. Confirm `DATABASE_URL`, `FLASK_SECRET_KEY`, admin credentials and all three VAPID values are set.
3. Deploy and confirm `/health` reports database connectivity.
4. Sign in to `/admin`; verify the dashboard health panel and admin PWA installation.
5. Open `/notifications` on a visitor device and subscribe to public updates.
6. Enable admin alerts on the administrator device.
7. Send separate test notifications to public subscribers and administrators.
8. Update support bank/account details in the admin dashboard only after verifying the official details.
