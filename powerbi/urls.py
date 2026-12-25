from django.urls import path

from . import views

urlpatterns = [
    path('embed-token/', views.embed_token, name='powerbi_embed_token'),
]
