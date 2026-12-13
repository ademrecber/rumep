"""Tests use mocked transport, no email, production DB or real registration."""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ['DJANGO_SETTINGS_MODULE'] = 'rumep.public_settings'
os.environ['SECRET_KEY'] = 'local-portal-test-only-key'
import django
django.setup()
from django.test import Client, SimpleTestCase
from django.db.backends.dummy.base import DatabaseWrapper
from tester_portal import gateway

APP = {'id': 'rux-family-safe', 'name': 'Rux Family Safe', 'premiumDays': 15,
       'testUrl': 'https://play.google.com/apps/testing/net.rumep.ruxfamilysafe',
       'storeUrl': 'https://play.google.com/store/apps/details?id=net.rumep.ruxfamilysafe'}


@patch('tester_portal.gateway.applications', return_value=[APP])
class PortalTests(SimpleTestCase):
    def setUp(self):
        self.client = Client()
        self.url = '/test-katilim/'
        self.data = {'app': APP['id'], 'email': 'tester@example.com', 'consent': 'on', 'website': ''}
        with patch('tester_portal.gateway.applications', return_value=[APP]):
            self.client.get(self.url)

    def test_get_is_public_bilingual_and_db_free(self, apps):
        with patch.object(DatabaseWrapper, 'cursor', side_effect=AssertionError('No DB')):
            for lang in ['tr', 'en']:
                r = self.client.get(self.url, {'lang': lang, 'app': APP['id']})
                self.assertEqual(r.status_code, 200)
                self.assertIn(f'<html lang="{lang}">', r.content.decode())
                self.assertContains(r, APP['storeUrl'])
                self.assertNotContains(r, 'href="' + APP['testUrl'] + '"')
                self.assertContains(r, '15')
                self.assertNotContains(r, '<script')
                self.assertIn('no-store', r['Cache-Control'])
                self.assertEqual(r['Referrer-Policy'], 'same-origin')

    def test_pending_receipt_and_repeat_added_redirect(self, apps):
        with patch('tester_portal.gateway.call', return_value={'status': 'pending'}) as call:
            r = self.client.post(self.url, self.data)
            self.assertEqual(r.status_code, 303)
            self.assertNotIn('tester@example.com', r.url)
            self.assertEqual(len(call.call_args.kwargs['payload']['clientHash']), 64)
            self.assertContains(self.client.get(r.url), 'Başvurun alındı.')
            self.assertNotContains(self.client.get(r.url), 'value="apply"')
            self.assertContains(self.client.get(self.url), 'Başvurun alındı.')
            self.assertContains(self.client.get(self.url), 'value="check"')
        with patch('tester_portal.gateway.call', return_value={'status': 'added', 'testUrl': APP['testUrl']}):
            r = self.client.post(self.url, self.data)
            self.assertEqual(r.status_code, 303)
            self.assertEqual(r.url, APP['storeUrl'])
        self.assertNotContains(Client().get(self.url + '?app=rux-family-safe&sent=1'), 'Başvurun alındı.')

    def test_csrf_and_payload_validation(self, apps):
        self.assertEqual(Client(enforce_csrf_checks=True).post(self.url, self.data).status_code, 403)
        with patch('tester_portal.gateway.call') as call:
            for changes in [{'email': 'bad'}, {'consent': ''}, {'website': 'bot'}, {'app': 'other'}]:
                self.assertEqual(self.client.post(self.url, {**self.data, **changes}).status_code, 400)
            self.assertFalse(call.called)
            self.assertEqual(self.client.post(self.url, {**self.data, 'email': 'x' * 5000}).status_code, 413)

    def test_no_false_success_or_open_redirect(self, apps):
        for failure, code in [(gateway.IntakeUnavailable(), 503), (gateway.IntakeLimited(), 429)]:
            with patch('tester_portal.gateway.call', side_effect=failure):
                self.assertEqual(self.client.post(self.url, self.data).status_code, code)
        with patch('tester_portal.gateway.call', return_value={'status': 'added', 'testUrl': 'https://evil.invalid'}):
            self.assertEqual(self.client.post(self.url, self.data).status_code, 503)

    def test_application_scope_is_selected_and_escaped(self, apps):
        other = {**APP, 'id': 'another-app', 'name': '<Another>', 'premiumDays': 0,
                 'testUrl': 'https://play.google.com/apps/testing/net.example.another',
                 'storeUrl': 'https://play.google.com/store/apps/details?id=net.example.another'}
        apps.return_value = [APP, other]
        r = self.client.get(self.url + '?app=another-app')
        self.assertContains(r, '&lt;Another&gt;')
        self.assertContains(r, other['storeUrl'])
        self.assertNotContains(r, '15 gün ücretsiz Premium')
        with patch('tester_portal.gateway.call', return_value={'status': 'added', 'testUrl': other['testUrl']}) as call:
            self.assertEqual(self.client.post(self.url, {**self.data, 'app': other['id']}).url, other['storeUrl'])
            self.assertEqual(call.call_args.kwargs['payload']['app'], other['id'])

    def test_client_identity_is_signed_and_distinct_even_behind_same_proxy(self, apps):
        other = Client()
        other.get(self.url)
        self.assertNotEqual(self.client.cookies['rumep_test_client'].value,
                            other.cookies['rumep_test_client'].value)
        with patch('tester_portal.gateway.call', return_value={'status': 'pending'}) as call:
            self.client.post(self.url, self.data, REMOTE_ADDR='100.64.0.1')
            first = call.call_args.kwargs['payload']['clientHash']
            other.post(self.url, self.data, REMOTE_ADDR='100.64.0.1')
            self.assertNotEqual(first, call.call_args.kwargs['payload']['clientHash'])
            self.client.cookies['rumep_test_client'] = 'tampered'
            self.assertEqual(self.client.post(self.url, self.data).status_code, 400)

    def test_returning_lookup_does_not_require_reapplying_or_consent(self, apps):
        data = {**self.data, 'intent': 'check'}
        data.pop('consent')
        with patch('tester_portal.gateway.call', return_value={'status': 'pending'}) as call:
            r = self.client.post(self.url, data)
            self.assertEqual(r.status_code, 200)
            self.assertContains(r, 'test listesine eklenmeyi bekliyor')
            self.assertNotContains(r, 'value="apply"')
            self.assertEqual(call.call_args.args[0], '/check')
            self.assertNotIn('consent', call.call_args.kwargs['payload'])

    def test_unknown_lookup_prompts_registration_but_never_submits_one(self, apps):
        with patch('tester_portal.gateway.call', return_value={'status': 'not_found'}) as call:
            r = self.client.post(self.url, {**self.data, 'intent': 'check'})
            self.assertEqual(r.status_code, 200)
            self.assertContains(r, 'başvuru bulunamadı')
            self.assertEqual(r.cookies['rumep_test_receipt']['max-age'], 0)
            self.assertContains(r, 'value="apply"')
            self.assertEqual(call.call_args.args[0], '/check')
            self.assertEqual(call.call_count, 1)

    def test_added_lookup_redirects_to_matching_test_link(self, apps):
        with patch('tester_portal.gateway.call', return_value={'status': 'added', 'testUrl': APP['testUrl']}) as call:
            r = self.client.post(self.url, {**self.data, 'intent': 'check'})
            self.assertEqual(r.status_code, 303)
            self.assertEqual(r.url, APP['storeUrl'])
            self.assertEqual(call.call_args.args[0], '/check')

    def test_store_link_validation_rejects_foreign_hosts_and_extra_parameters(self, apps):
        self.assertTrue(gateway.valid_store_url(APP['storeUrl']))
        for url in ['https://evil.invalid/', APP['storeUrl'] + '&next=evil', APP['testUrl']]:
            self.assertFalse(gateway.valid_store_url(url))


if __name__ == '__main__':
    unittest.main()
