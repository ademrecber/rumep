"""Small worker-local email safety limits; no external cache or paid service."""
import hashlib
import time
from django.conf import settings
from django.core.cache import cache


def _key(value):
    return hashlib.sha256((settings.SECRET_KEY + ':' + value).encode()).hexdigest()


def reserve_request(address, remote):
    # REMOTE_ADDR is supplied by the web server; never trust caller-supplied X-Forwarded-For.
    # The shared proxy budget is intentionally larger than the per-account budget.
    minute = int(time.time() // 60)
    for identity, limit in [('global', 30), ('peer:' + remote, 10)]:
        key = f'rux-mail-budget:{minute}:' + _key(identity)
        cache.add(key, 0, timeout=120)
        if cache.incr(key) > limit:
            return None
    account_key = 'rux-delete:' + _key(address.lower())
    return account_key if cache.add(account_key, True, timeout=60) else None
