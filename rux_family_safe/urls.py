from django.urls import path
from . import views

app_name = 'rux_family_safe'
urlpatterns = [
    path('', views.page, {'document': 'home'}, name='home'),
    path('privacy-policy/', views.page, {'document': 'privacy'}, name='privacy'),
    path('terms-of-use/', views.page, {'document': 'terms'}, name='terms'),
    path('subscriptions/', views.page, {'document': 'subscriptions'}, name='subscriptions'),
    path('data-deletion/', views.deletion, name='deletion'),
    path('support/', views.page, {'document': 'support'}, name='support'),
]
