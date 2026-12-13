"""Server-to-server intake; no website DB, email delivery or browser credentials."""
import os
import re
import requests
from django.core.cache import cache

API = 'https://rux-api-production.up.railway.app/v1/tester-intake'


class IntakeUnavailable(Exception):
    pass


class IntakeLimited(Exception):
    pass


def call(path='', payload=None):
    key = os.environ.get('TESTER_INTAKE_KEY', '')
    if len(key) < 32:
        raise IntakeUnavailable()
    try:
        response = requests.request(
            'GET' if payload is None else 'POST', API + path,
            json=payload, headers={'X-Tester-Intake-Key': key},
            timeout=(3, 6), allow_redirects=False,
        )
        if response.status_code == 429:
            raise IntakeLimited()
        if response.status_code != 200:
            raise IntakeUnavailable()
        return response.json()
    except (requests.RequestException, ValueError):
        raise IntakeUnavailable() from None


def applications():
    apps = cache.get('tester_portal_apps_v1')
    if apps is None:
        apps = call('/apps').get('apps')
        if not isinstance(apps, list) or not apps:
            raise IntakeUnavailable()
        for app in apps:
            if not re.fullmatch(r'[a-z0-9-]{2,60}', app.get('id', '')):
                raise IntakeUnavailable()
            if not valid_test_url(app.get('testUrl', '')) or not valid_store_url(app.get('storeUrl', '')):
                raise IntakeUnavailable()
        cache.set('tester_portal_apps_v1', apps, 300)
    return apps


def valid_test_url(url):
    return isinstance(url, str) and re.fullmatch(
        r'https://play\.google\.com/apps/testing/[a-zA-Z][\w]*(?:\.[a-zA-Z][\w]*){2,8}', url
    ) is not None


def valid_store_url(url):
    return isinstance(url, str) and re.fullmatch(
        r'https://play\.google\.com/store/apps/details\?id=[a-zA-Z][\w]*(?:\.[a-zA-Z][\w]*){2,8}', url
    ) is not None
