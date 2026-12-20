from django.urls import path
from . import views

app_name = 'tickets'

urlpatterns = [
    path('', views.mes_tickets, name='mes_tickets'),
    path('tous/', views.liste_technicien, name='liste_technicien'),
    path('creer/', views.creer_ticket, name='creer_ticket'),
    path('api/suggestions-titre/', views.suggestions_titre, name='suggestions_titre'),
    path('notifications/', views.liste_notifications, name='liste_notifications'),
    path('notifications/<int:pk>/', views.ouvrir_notification, name='ouvrir_notification'),
    path('<int:pk>/', views.detail_ticket, name='detail_ticket'),
    path('categories/', views.liste_categories, name='liste_categories'),
    path('categories/creer/', views.creer_categorie, name='creer_categorie'),
    path('categories/<int:pk>/modifier/', views.modifier_categorie, name='modifier_categorie'),
    path('categories/<int:pk>/supprimer/', views.supprimer_categorie, name='supprimer_categorie'),
]
