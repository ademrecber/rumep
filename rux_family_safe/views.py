"""Render public documents and send requests through the existing SMTP service."""
import logging
from urllib.parse import quote, urlencode
from django.conf import settings
from django.core.cache import cache
from django.core.mail import EmailMessage
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.cache import patch_cache_control, patch_vary_headers
from django.views.decorators.http import require_http_methods
from .content_tr import DOCUMENTS as TR
from .content_en import DOCUMENTS as EN
from .copy import UI
from .forms import DeletionRequestForm
from .request_limits import reserve_request
from .landing_copy import LANDING

logger = logging.getLogger(__name__)


def context(request, document):
    language = 'en' if request.GET.get('lang') == 'en' else 'tr'
    data = (EN if language == 'en' else TR)[document]
    return {
        'language': language, 'document': document, 'ui': UI[language],
        'language_query': '?lang=en' if language == 'en' else '',
        'canonical': 'https://rumep.net' + request.path + ('?lang=en' if language == 'en' else ''),
        'alternate_tr': request.path, 'alternate_en': request.path + '?lang=en',
        **data,
    }


@require_http_methods(['GET', 'HEAD'])
def page(request, document):
    template = 'home' if document == 'home' else 'document'
    data = context(request, document)
    if document == 'home':
        data['landing'] = LANDING[data['language']]
        lang = data['language']
        data['home_screen'] = 'rux-family-safe/home-screen.webp' if lang == 'tr' else 'rux-family-safe/screen-home-en.webp'
        data['group_screen'] = f'rux-family-safe/screen-group-{lang}.webp'
        data['help_screen'] = f'rux-family-safe/screen-help-{lang}.webp'
    response = render(request, f'rux_family_safe/{template}.html', data)
    response['Content-Language'] = 'en' if request.GET.get('lang') == 'en' else 'tr'
    patch_cache_control(response, public=True, max_age=300)
    return response


@require_http_methods(['GET', 'POST', 'HEAD'])
def deletion(request):
    data = context(request, 'deletion')
    language = data['language']
    data['email_configured'] = bool(getattr(settings, 'EMAIL_HOST_USER', '') and (
        getattr(settings, 'EMAIL_HOST_PASSWORD', '') or
        settings.EMAIL_BACKEND == 'django.core.mail.backends.locmem.EmailBackend'))
    data['deletion_mailto'] = 'mailto:info@rumep.net?' + urlencode({
        'subject': 'Rux Family Safe — account deletion',
        'body': data['ui']['mail_body'],
    }, quote_via=quote)
    oversized = int(request.META.get('CONTENT_LENGTH') or 0) > 8192
    form = DeletionRequestForm(
        request.POST if request.method == 'POST' and not oversized else None, language=language)
    status = 200
    # Success is a signed, short-lived browser receipt; no account or ticket data is in the URL.
    receipt = request.get_signed_cookie('rux_deletion_receipt', default='', max_age=300)
    data['sent'] = request.GET.get('sent') == '1' and receipt == 'sent'
    if oversized:
        status = 413
        form = DeletionRequestForm({}, language=language)
        form.is_valid()
        form.add_error(None, data['ui']['send_failed'])
    elif request.method == 'POST' and form.is_valid():
        if form.cleaned_data['website']:
            status = 400
            form.add_error(None, data['ui']['send_failed'])
        else:
            key = reserve_request(form.cleaned_data['email'], request.META.get('REMOTE_ADDR', ''))
            if key is None:
                form.add_error(None, data['ui']['rate_limited'])
                status = 429
            else:
                try:
                    sender = getattr(settings, 'EMAIL_HOST_USER', '')
                    if not sender:
                        raise RuntimeError('SMTP is not configured')
                    message = EmailMessage(
                        subject='Rux Family Safe — account deletion request',
                        body=(f"Account email: {form.cleaned_data['email']}\n"
                              f"Language: {language}\n\n"
                              f"Details: {form.cleaned_data['details']}\n\n"
                              'Identity verification is required. This is not authorization to bypass active-call or group safeguards.'),
                        from_email=sender, to=[sender], reply_to=[form.cleaned_data['email']],
                    )
                    if message.send(fail_silently=False) != 1:
                        raise RuntimeError('SMTP did not accept the message')
                    target = reverse('rux_family_safe:deletion') + '?sent=1'
                    if language == 'en':
                        target += '&lang=en'
                    response = redirect(target)
                    response.set_signed_cookie('rux_deletion_receipt', 'sent', max_age=300,
                                               secure=True, httponly=True, samesite='Lax')
                    patch_cache_control(response, no_store=True, private=True)
                    return response
                except Exception:
                    cache.delete(key)
                    # Never log the address, form body, credentials or SMTP exception details.
                    logger.warning('Rux deletion request email was not accepted')
                    form.add_error(None, data['ui']['send_failed'])
                    status = 503
    elif request.method == 'POST':
        status = 400
    data['form'] = form
    response = render(request, 'rux_family_safe/deletion.html', data, status=status)
    response['Content-Language'] = language
    patch_cache_control(response, no_store=True, private=True)
    patch_vary_headers(response, ['Cookie'])
    return response
