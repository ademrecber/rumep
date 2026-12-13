"""Exercise the real middleware, including stale/null-origin browser submissions."""
import os
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ['DJANGO_SETTINGS_MODULE'] = 'rumep.public_settings'
os.environ['SECRET_KEY'] = 'local-csrf-regression-only-key'
import django
django.setup()
from django.test import Client, SimpleTestCase

APP = {'id': 'rux-family-safe', 'name': 'Rux Family Safe', 'premiumDays': 15,
       'testUrl': 'https://play.google.com/apps/testing/net.rumep.ruxfamilysafe',
       'storeUrl': 'https://play.google.com/store/apps/details?id=net.rumep.ruxfamilysafe'}


@patch('tester_portal.gateway.applications', return_value=[APP])
class BrowserCsrfTests(SimpleTestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.url = '/test-katilim/'

    def token(self, response):
        return re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', response.content.decode()).group(1)

    def payload(self, token):
        return {'csrfmiddlewaretoken': token, 'app': APP['id'], 'email': 'person@example.com',
                'consent': 'on', 'website': ''}

    def test_secure_same_origin_post_is_accepted(self, apps):
        page = self.client.get(self.url, secure=True)
        self.assertEqual(page['Referrer-Policy'], 'same-origin')
        with patch('tester_portal.gateway.call', return_value={'status': 'pending'}) as call:
            result = self.client.post(self.url, self.payload(self.token(page)), secure=True,
                                      HTTP_ORIGIN='https://testserver', HTTP_REFERER='https://testserver/test-katilim/')
            self.assertEqual(result.status_code, 303)
            self.assertEqual(call.call_count, 1)

    def test_stale_null_origin_form_preserves_fields_but_never_submits(self, apps):
        page = self.client.get(self.url, secure=True)
        old_token = self.token(page)
        with patch('tester_portal.gateway.call', return_value={'status': 'pending'}) as call:
            denied = self.client.post(self.url, self.payload(old_token), secure=True, HTTP_ORIGIN='null')
            self.assertEqual(denied.status_code, 403)
            self.assertFalse(call.called)
            self.assertContains(denied, 'person@example.com', status_code=403)
            self.assertContains(denied, 'Başvurun henüz gönderilmedi', status_code=403)
            self.assertEqual(denied['Referrer-Policy'], 'same-origin')
            self.assertNotEqual(self.token(denied), old_token)
            retried = self.client.post(self.url, self.payload(self.token(denied)), secure=True,
                                      HTTP_ORIGIN='https://testserver')
            self.assertEqual(retried.status_code, 303)
            self.assertEqual(call.call_count, 1)

    def test_foreign_origin_and_invalid_tokens_still_cannot_write(self, apps):
        page = self.client.get(self.url, secure=True)
        with patch('tester_portal.gateway.call') as call:
            denied = self.client.post(self.url, self.payload(self.token(page)), secure=True,
                                     HTTP_ORIGIN='https://evil.invalid')
            self.assertEqual(denied.status_code, 403)
            denied = self.client.post(self.url, self.payload('x' * 32), secure=True,
                                     HTTP_ORIGIN='https://testserver')
            self.assertEqual(denied.status_code, 403)
            self.assertFalse(call.called)


if __name__ == '__main__':
    unittest.main()
