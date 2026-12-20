from django.urls import path
from . import views

app_name = 'ai_assistant'

urlpatterns = [
    path('', views.page_assistant, name='page_assistant'),
    path('api/chat/', views.chat_api, name='chat_api'),
    path('faq/', views.liste_faq, name='liste_faq'),
    path('faq/creer/', views.creer_faq, name='creer_faq'),
    path('faq/<int:pk>/modifier/', views.modifier_faq, name='modifier_faq'),
    path('faq/<int:pk>/supprimer/', views.supprimer_faq, name='supprimer_faq'),
]
