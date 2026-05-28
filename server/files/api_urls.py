from django.urls import path
from . import views

urlpatterns = [
    path('files/public/', views.api_public_files, name='api_public_files'),
]
