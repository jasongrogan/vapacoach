from django.urls import path

from . import api_views

urlpatterns = [
    path('auth/token/', api_views.TokenObtainView.as_view(), name='api_auth_token'),
    path('me/', api_views.MeView.as_view(), name='api_me'),
    path('sessions/', api_views.SessionListCreateView.as_view(), name='api_sessions'),
    path('sessions/<str:client_uuid>/', api_views.SessionDetailView.as_view(),
         name='api_session_detail'),
]
