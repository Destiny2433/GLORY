import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from main import app
from app import initialize_database


class GloryAppTests(unittest.TestCase):
    def setUp(self):
        self.database = os.path.join(tempfile.gettempdir(), 'glory_test_suite.db')
        try:
            os.remove(self.database)
        except FileNotFoundError:
            pass
        app.config.update(TESTING=True, DATABASE=self.database, WTF_CSRF_ENABLED=False)
        with app.app_context():
            initialize_database()
        self.client = app.test_client()

    def csrf_token(self):
        response = self.client.get('/contact')
        self.assertEqual(response.status_code, 200)
        with self.client.session_transaction() as session:
            return session['_csrf_token']

    def test_public_pages_render(self):
        for path in ['/', '/about', '/events', '/ministers', '/gallery_page', '/support', '/volunteer', '/contact', '/notifications']:
            with self.subTest(path=path):
                self.assertLess(self.client.get(path).status_code, 500)

    def test_service_worker_is_served_with_root_scope_and_no_cache(self):
        response = self.client.get('/sw.js')
        self.assertEqual(response.status_code, 200)
        self.assertIn('javascript', response.content_type)
        self.assertEqual(response.headers.get('Service-Worker-Allowed'), '/')
        self.assertIn('no-cache', response.headers.get('Cache-Control', ''))

    def test_admin_help_dialog_has_reliable_close_behavior(self):
        with self.client.session_transaction() as session:
            session['admin_logged_in'] = True

        response = self.client.get('/admin')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"help.style.display = 'none'", response.data)
        self.assertIn(b"help.style.display = 'flex'", response.data)
        self.assertIn(b"const close = () => { help.style.display = 'none'; }", response.data)
        self.assertNotIn(b'{{ message }}', response.data)

    def test_missing_page_uses_custom_404(self):
        response = self.client.get('/does-not-exist')
        self.assertEqual(response.status_code, 404)
        self.assertIn(b'We could not find that page', response.data)

    def test_public_form_requires_csrf(self):
        response = self.client.post('/contact', data={'name': 'Test', 'email': 'test@example.com', 'message': 'Hello'})
        self.assertEqual(response.status_code, 400)

    def test_contact_form_persists(self):
        token = self.csrf_token()
        response = self.client.post('/contact', data={
            '_csrf_token': token,
            'name': 'Test Visitor',
            'email': 'test@example.com',
            'subject': 'General',
            'message': 'Hello Glory',
        })
        self.assertEqual(response.status_code, 302)
        connection = sqlite3.connect(self.database)
        row = connection.execute('SELECT name, message FROM contact_messages').fetchone()
        connection.close()
        self.assertEqual(row, ('Test Visitor', 'Hello Glory'))

    def test_invalid_push_subscription_is_rejected(self):
        token = self.csrf_token()
        response = self.client.post('/api/push/subscribe', json={}, headers={'X-CSRF-Token': token})
        self.assertEqual(response.status_code, 400)

    def test_notifications_page_includes_device_confirmation(self):
        response = self.client.get('/notifications')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"registration.showNotification('ECWA Glory notifications enabled'", response.data)
        self.assertIn(b"button.textContent = 'Send test notification'", response.data)

    def test_ministers_lineup_reads_from_sqlite(self):
        connection = sqlite3.connect(self.database)
        connection.execute(
            'INSERT INTO ministers (name, role, image, bio) VALUES (?, ?, ?, ?)',
            ('Test Psalmist', 'Guest Minister', 'test-psalmist.jpg', 'A test biography.'),
        )
        connection.commit()
        connection.close()

        response = self.client.get('/ministers')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Test Psalmist', response.data)
        self.assertIn(b'Guest Minister', response.data)

    def test_one_browser_can_subscribe_to_both_audiences(self):
        token = self.csrf_token()
        subscription = {
            'endpoint': 'https://push.example.test/subscription/123',
            'keys': {'p256dh': 'test-p256dh', 'auth': 'test-auth'},
        }
        # Public and administrator alerts can share a browser subscription,
        # but administrator alerts are intentionally restricted to a logged-in
        # administrator.
        with self.client.session_transaction() as session:
            session['admin_logged_in'] = True

        for audience in ('visitor', 'admin'):
            response = self.client.post(
                '/api/push/subscribe',
                json={**subscription, 'audience': audience},
                headers={'X-CSRF-Token': token},
            )
            self.assertEqual(response.status_code, 200)

        connection = sqlite3.connect(self.database)
        row = connection.execute(
            'SELECT audience, active FROM push_subscriptions WHERE endpoint=?',
            (subscription['endpoint'],),
        ).fetchone()
        connection.close()
        self.assertEqual(row, ('visitor,admin', 1))

    def test_admin_broadcast_notification_sends_push(self):
        with self.client.session_transaction() as session:
            session['admin_logged_in'] = True
            session['_csrf_token'] = 'admin-token'

        with patch.dict(os.environ, {
            'VAPID_PUBLIC_KEY': 'test-public-key',
            'VAPID_PRIVATE_KEY': 'test-private-key',
            'VAPID_SUBJECT': 'mailto:test@example.com',
        }), patch('app.webpush', object()), patch(
            'app.send_push_notification',
            return_value={'sent': 2, 'failed': 0, 'expired': 0, 'total': 2}
        ) as mocked_send:
            response = self.client.post('/admin', data={
                '_csrf_token': 'admin-token',
                'admin_action': 'send_broadcast_notification',
                'notification_title': 'New announcement',
                'notification_message': 'The next service is this weekend.',
                'notification_audience': 'visitor',
            }, follow_redirects=False)

        self.assertEqual(response.status_code, 302)
        mocked_send.assert_called_once_with(
            'New announcement', 'The next service is this weekend.',
            'http://localhost/', audience='visitor', return_report=True
        )


if __name__ == '__main__':
    unittest.main()
