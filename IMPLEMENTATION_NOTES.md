# GLORY Concert Platform — Updated Build

## Product scope
This is a concert information and operations platform, not a church-management system. The public site is for concert information, programme details, ministers, media, livestreams, announcements, contact and voluntary support.

## Explicit exclusions
- No attendee registration form, attendee database, registration confirmation or attendee QR check-in.
- No ticketing or ticket sales. Attendance remains free and open.
- No sponsors, partnerships or sponsor management.
- No public PWA. The installable PWA manifest is linked only from the admin dashboard.
- No social campaign manager, poster manager, referrals, email marketing, influencer tracking or media-partner tracking.
- No volunteer application form. The old `/volunteer` URL redirects to Contact.

## Included operational improvements
- Mature editorial public visual system: deep navy, restrained warm gold, warm neutral surfaces, refined typography and responsive layouts.
- Admin visual refresh with consistent panels, accessible focus states and responsive controls.
- Admin-only PWA manifest and private admin start URL.
- Admin dashboard metrics for published event count, ministers, gallery images, contact messages, active public push devices, active admin push devices and first-party page-view analytics.
- Privacy-conscious traffic tracking stores public URL paths and broad device class only; it does not store IP addresses or full user-agent strings.
- Live read-only application/database health check in the admin dashboard using `/health`.
- Existing event, minister, gallery, contact and push notification management retained.
- SEO routes and metadata retained, including robots.txt and sitemap.xml.
- Voluntary support page retained separately from free concert attendance, with bank/support details editable from the admin dashboard.

## Environment and deployment
1. Install dependencies with `pip install -r requirements.txt`.
2. Configure environment variables from `.env.example`; never commit `.env`.
3. Set `DATABASE_URL`, `FLASK_SECRET_KEY`, admin credentials and all three VAPID values in Render.
4. Deploy and verify `/health`, public pages, admin login and notification delivery on HTTPS.
5. Install the admin PWA from the authenticated admin dashboard only.

## Validation notes
Python files are syntax-compiled as part of packaging. Flask/browser integration tests and real push delivery require dependencies, a configured database, HTTPS, and real VAPID credentials; these cannot be certified by static inspection alone.
