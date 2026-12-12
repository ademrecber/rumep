"""Isolated public web tests. No production DB, Firebase, Maps, payment or email."""
import os
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ['DJANGO_SETTINGS_MODULE'] = 'rumep.public_settings'
os.environ['SECRET_KEY'] = 'isolated-rux-public-test-key'
import django
django.setup()
from django.core import mail
from django.core.cache import cache
from django.db.backends.dummy.base import DatabaseWrapper
from django.test import Client, SimpleTestCase, override_settings
from django.urls import reverse


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
                   EMAIL_HOST_USER='operator@example.invalid')
class RuxPublicSiteTest(SimpleTestCase):
    def setUp(self):
        cache.clear()
        mail.outbox = []
        self.client = Client()
        self.url = reverse('rux_family_safe:deletion')
        self.payload = {'email': 'account@example.invalid', 'details': 'Please review my account.',
                        'confirm': 'on', 'website': ''}

    def test_all_twelve_pages_work_without_database_and_have_language_metadata(self):
        with patch.object(DatabaseWrapper, 'cursor', side_effect=AssertionError('Database forbidden')):
            for name in ['home', 'privacy', 'terms', 'subscriptions', 'deletion', 'support']:
                for language in ['tr', 'en']:
                    with self.subTest(page=name, language=language):
                        path = reverse('rux_family_safe:' + name)
                        response = self.client.get(path, {'lang': language})
                        self.assertEqual(response.status_code, 200)
                        self.assertEqual(response['Content-Language'], language)
                        html = response.content.decode()
                        self.assertIn(f'<html lang="{language}">', html)
                        self.assertIn('Rux Family Safe', html)
                        self.assertIn('info@rumep.net', html)
                        self.assertNotIn('<script', html)
                        self.assertNotIn('fonts.googleapis.com', html)
                        self.assertEqual(len(re.findall('<h1[ >]', html)), 1)

    def test_deletion_form_accepts_request_without_deleting_account_or_storing_in_database(self):
        with patch.object(DatabaseWrapper, 'cursor', side_effect=AssertionError('Database forbidden')):
            response = self.client.post(self.url + '?lang=en', self.payload)
            self.assertEqual(response.status_code, 302)
            self.assertEqual(response.url, self.url + '?sent=1&lang=en')
            self.assertEqual(len(mail.outbox), 1)
            self.assertEqual(mail.outbox[0].to, ['operator@example.invalid'])
            self.assertEqual(mail.outbox[0].reply_to, ['account@example.invalid'])
            self.assertIn('Identity verification is required', mail.outbox[0].body)
            self.assertNotIn('account@example.invalid', response.url)
            self.assertTrue(response.cookies['rux_deletion_receipt']['secure'])
            self.assertTrue(response.cookies['rux_deletion_receipt']['httponly'])
            self.assertIn('no-store', response['Cache-Control'])
            confirmation = self.client.get(response.url)
            self.assertIn('This does not mean your account has been deleted', confirmation.content.decode())

    def test_success_cannot_be_faked_with_url_parameter(self):
        response = self.client.get(self.url + '?sent=1&lang=en')
        self.assertNotIn('class="success"', response.content.decode())

    def test_missing_consent_invalid_email_and_excess_data_do_not_send(self):
        for changes in [{'confirm': ''}, {'email': 'bad\nBcc: other@example.invalid'},
                        {'details': 'x' * 1501}, {'website': 'bot.invalid'}]:
            with self.subTest(changes=list(changes)):
                response = self.client.post(self.url, self.payload | changes)
                self.assertEqual(response.status_code, 400)
        self.assertEqual(len(mail.outbox), 0)

    def test_csrf_and_methods_are_enforced(self):
        self.assertEqual(Client(enforce_csrf_checks=True).post(self.url, self.payload).status_code, 403)
        self.assertEqual(self.client.delete(self.url).status_code, 405)
        self.assertEqual(self.client.post(reverse('rux_family_safe:privacy')).status_code, 405)

    def test_repeat_submission_is_throttled_but_other_accounts_are_not_blocked(self):
        self.assertEqual(self.client.post(self.url, self.payload).status_code, 302)
        self.assertEqual(self.client.post(self.url, self.payload).status_code, 429)
        self.assertEqual(self.client.post(self.url, self.payload | {'email': 'other@example.invalid'}).status_code, 302)
        self.assertEqual(len(mail.outbox), 2)

    def test_smtp_failure_never_reports_success_and_can_be_retried(self):
        with patch('rux_family_safe.views.EmailMessage.send', side_effect=OSError('fixture')):
            response = self.client.post(self.url, self.payload)
        self.assertEqual(response.status_code, 503)
        self.assertNotIn('rux_deletion_receipt', response.cookies)
        self.assertIn('info@rumep.net', response.content.decode())
        self.assertEqual(self.client.post(self.url, self.payload).status_code, 302)

    def test_zero_mail_result_is_not_success(self):
        with patch('rux_family_safe.views.EmailMessage.send', return_value=0):
            self.assertEqual(self.client.post(self.url, self.payload).status_code, 503)

    def test_changing_email_cannot_send_unbounded_messages(self):
        for number in range(10):
            self.assertEqual(self.client.post(self.url,
                self.payload | {'email': f'account{number}@example.invalid'}).status_code, 302)
        self.assertEqual(self.client.post(self.url,
            self.payload | {'email': 'overflow@example.invalid'}).status_code, 429)
        self.assertEqual(len(mail.outbox), 10)

    def test_large_post_is_rejected_before_sending(self):
        response = self.client.post(self.url, self.payload | {'details': 'x' * 9000})
        self.assertEqual(response.status_code, 413)
        self.assertEqual(len(mail.outbox), 0)

    @override_settings(EMAIL_HOST_USER='', EMAIL_HOST_PASSWORD='')
    def test_unconfigured_smtp_shows_working_email_path_instead_of_broken_form(self):
        html = self.client.get(self.url).content.decode()
        self.assertNotIn('<form', html)
        self.assertIn('mailto:info@rumep.net?subject=Rux', html)
        self.assertIn('Silme talebi e-postası hazırla', html)
        self.assertIn('subject=Rux%20Family%20Safe', html)
        self.assertEqual(len(mail.outbox), 0)

    def test_form_data_is_escaped_on_error(self):
        response = self.client.post(self.url, self.payload | {'details': '<script>alert(1)</script>', 'confirm': ''})
        self.assertNotIn('<script>alert', response.content.decode())
        self.assertIn('&lt;script&gt;', response.content.decode())

    def test_in_app_deletion_is_primary_and_external_request_remains_available(self):
        for language, primary, secondary in [
            ('tr', 'Hesabını uygulamadan sil', 'Uygulamaya erişemiyor musun?'),
            ('en', 'Delete your account in the app', 'Cannot access the app?'),
        ]:
            html = self.client.get(self.url, {'lang': language}).content.decode()
            self.assertLess(html.index(primary), html.index(secondary))
            self.assertIn('app-deletion-title', html)
            self.assertIn('info@rumep.net', html)

    def test_home_keeps_spor_assets_and_links_to_rux(self):
        html = self.client.get('/').content.decode()
        self.assertIn('/rux-family-safe/', html)
        self.assertIn('/static/rumep-spor/screen-1.webp', html)
        self.assertIn('net.rumep.spor', html)
        self.assertIn('/static/rux-family-safe/app-icon.webp', html)
        self.assertIn('/static/rux-family-safe/home-screen.webp', html)
        self.assertIn('/test-katilim/?app=rux-family-safe', html)
        self.assertIn('Ücretsiz test et', html)
        self.assertNotIn('GELİŞTİRME AŞAMASINDA', html)

    def test_every_internal_rux_link_resolves(self):
        paths = [reverse('rux_family_safe:' + key) for key in
                 ['home', 'privacy', 'terms', 'subscriptions', 'deletion', 'support']]
        for path in paths:
            html = self.client.get(path).content.decode()
            for target in set(re.findall('href="(/rux-family-safe/[^"#]*)', html)):
                self.assertEqual(self.client.get(target).status_code, 200, target)


if __name__ == '__main__':
    unittest.main()
