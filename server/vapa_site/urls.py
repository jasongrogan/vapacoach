from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('members/dashboard/', include('coaching.dashboard_urls')),
    path('members/', include('files.urls')),
    path('api/', include('files.api_urls')),
    path('api/', include('coaching.api_urls')),
    path('files/<int:pk>/', __import__('files.views', fromlist=['file_download']).file_download, name='file_download'),
    path('', include('core.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
