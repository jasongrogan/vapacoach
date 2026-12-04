from django.urls import path

from . import dashboard

urlpatterns = [
    path('', dashboard.dashboard, name='coaching_dashboard'),
    path('coach/<str:username>/', dashboard.coach_detail, name='coaching_coach_detail'),
    path('export.csv', dashboard.export_csv, name='coaching_export_csv'),
]
