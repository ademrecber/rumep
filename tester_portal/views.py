from urllib.parse import urlencode
from uuid import uuid4
from django.core.signing import salted_hmac
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.utils.cache import patch_cache_control
from django.views.decorators.http import require_http_methods
from . import gateway
from .copy import COPY
from .forms import ParticipationForm


@require_http_methods(['GET', 'POST', 'HEAD'])
def join(request, csrf_failed=False):
    language = 'en' if request.GET.get('lang') == 'en' else 'tr'
    ui = COPY[language]
    client_key = request.get_signed_cookie('rumep_test_client', default='', max_age=604800)
    new_client = not client_key
    if new_client:
        client_key = uuid4().hex
    apps, error, status = [], '', 200
    try:
        apps = gateway.applications()
    except gateway.IntakeUnavailable:
        error, status = ui['unavailable'], 503
    oversized = int(request.META.get('CONTENT_LENGTH') or 0) > 4096
    posted = request.POST if request.method == 'POST' and not oversized else None
    selected = posted.get('app') if posted is not None else request.GET.get('app')
    selected = selected or (apps[0]['id'] if apps else '')
    app = next((a for a in apps if a['id'] == selected), None)
    intent = posted.get('intent', 'apply') if posted is not None else 'apply'
    checking = intent == 'check'
    form = ParticipationForm(posted, apps=apps, checking=checking)
    check_result = ''
    if csrf_failed:
        error, status = ui['csrf_refresh'], 403
    elif oversized:
        error, status = ui['invalid'], 413
    elif request.method == 'POST' and apps:
        if intent in ('apply', 'check') and form.is_valid() and not form.cleaned_data['website'] and not new_client:
            try:
                payload = {
                    'app': form.cleaned_data['app'], 'email': form.cleaned_data['email'],
                    'language': language,
                    'clientHash': salted_hmac('tester-client-v1', client_key, algorithm='sha256').hexdigest(),
                }
                if not checking:
                    payload['consent'] = True
                result = gateway.call('/check' if checking else '', payload=payload)
                # Never trust a supplied next= URL or put the email in the redirect.
                if result.get('status') == 'added' and app and result.get('testUrl') == app['testUrl']:
                    response = HttpResponseRedirect(app['storeUrl'], status=303)
                    return private(response)
                if checking and result.get('status') in ('pending', 'not_found'):
                    check_result = result['status']
                elif result.get('status') != 'pending':
                    raise gateway.IntakeUnavailable()
                else:
                    target = '/test-katilim/?' + urlencode({'app': selected, 'sent': '1', 'lang': language}) + '#check'
                    response = HttpResponseRedirect(target, status=303)
                    response.set_signed_cookie('rumep_test_receipt', selected, max_age=604800,
                                               secure=True, httponly=True, samesite='Lax')
                    return private(response)
            except gateway.IntakeLimited:
                error, status = ui['limited'], 429
            except gateway.IntakeUnavailable:
                error, status = ui['error'], 503
        else:
            error, status = ui['invalid'], 400
    sent = (request.get_signed_cookie('rumep_test_receipt', default='', max_age=604800) == selected
            and request.GET.get('new') != '1') or check_result == 'pending'
    if check_result == 'not_found' or (error and not checking):
        sent = False
    query = urlencode({'app': selected}) if app else ''
    data = {'ui': ui, 'language': language, 'apps': apps, 'selected': selected, 'app': app,
            'form': form if not checking else ParticipationForm(apps=apps),
            'check_form': form if checking else ParticipationForm(apps=apps, checking=True),
            'checking': checking, 'check_result': check_result, 'sent': sent,
            'error': error,
            'tr_url': '/test-katilim/?' + query, 'en_url': '/test-katilim/?' + query + '&lang=en'}
    response = render(request, 'tester_portal/join.html', data, status=status)
    response['Content-Language'] = language
    if new_client:
        response.set_signed_cookie('rumep_test_client', client_key, max_age=604800,
                                   secure=True, httponly=True, samesite='Lax')
    if check_result == 'pending':
        response.set_signed_cookie('rumep_test_receipt', selected, max_age=604800,
                                   secure=True, httponly=True, samesite='Lax')
    elif check_result == 'not_found':
        response.delete_cookie('rumep_test_receipt', samesite='Lax')
    return private(response)


def private(response):
    patch_cache_control(response, private=True, no_store=True)
    response['Referrer-Policy'] = 'same-origin'
    response['X-Robots-Tag'] = 'noindex, nofollow'
    response['X-Frame-Options'] = 'DENY'
    response['X-Content-Type-Options'] = 'nosniff'
    response['Content-Security-Policy'] = "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'none'; form-action 'self' https://play.google.com; frame-ancestors 'none'; base-uri 'none'"
    return response
