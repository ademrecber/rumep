from django.urls import path, include
from django.views.generic import TemplateView, RedirectView
from .views import views
from tester_portal.views import join as tester_join

urlpatterns = [
    path('test-katilim/', tester_join, name='tester_join'),
    path('test-katilim/yonetim/', RedirectView.as_view(url='https://rux-api-production.up.railway.app/management/?view=testers', permanent=False)),
    path('rux-family-safe/', include('rux_family_safe.urls')),
    path('rumep-spor/terms-of-use/', TemplateView.as_view(template_name='rumep-spor/terms.html'), name='rumep_spor_terms'),
    path('rumep-spor/data-deletion/', TemplateView.as_view(template_name='rumep-spor/data.html'), name='rumep_spor_data'),
    path('', views.landing_page, name='landing_page'),
    path('rumep-spor/', views.rumep_spor, name='rumep_spor'), # Rumep Spor Sayfası
    path('rumep-spor/privacy-policy/', views.rumep_spor_privacy, name='rumep_spor_privacy'), # Rumep Spor Gizlilik Politikası
    path('privacy-policy/', views.privacy_policy, name='privacy_policy'),
    path('terms-of-service/', views.terms_of_service, name='terms_of_service'),
    path('contact/', views.contact, name='contact'),
    path('about/', views.about, name='about'),
    path('usage-guide/', views.usage_guide, name='usage_guide'),
    path('cookie-policy/', views.cookie_policy, name='cookie_policy'),
    path('statistics/', views.statistics, name='statistics'),

]
