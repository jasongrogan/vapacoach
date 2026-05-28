from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='members_dashboard'),
    path('login/',  auth_views.LoginView.as_view(
        template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    # Legacy alias — same behaviour as /files/<pk>/
    path('download/<int:pk>/', views.file_download, name='member_file_download'),
]
