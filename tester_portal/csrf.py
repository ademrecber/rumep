"""Recover stale forms without accepting an unverified write."""
from django.middleware.csrf import rotate_token
from django.views.csrf import csrf_failure


def failure(request, reason=''):
    if request.path != '/test-katilim/':
        return csrf_failure(request, reason=reason)
    from .views import join
    rotate_token(request)
    # Render submitted fields and a fresh token only. The intake branch is skipped.
    return join(request, csrf_failed=True)
