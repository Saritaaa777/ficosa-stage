from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.tableau_de_bord, name='tableau_de_bord'),
    path('statistiques/', views.statistiques, name='statistiques'),
    path('api/statistiques/', views.api_statistiques, name='api_statistiques'),
]
