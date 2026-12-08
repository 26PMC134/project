"""
URL configuration for applecase project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

# Custom admin header and title
admin.site.site_header = "iPhone Backcase Store"
admin.site.site_title = "iPhone Backcase Store Management"
admin.site.index_title = "Store dashboard"

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('store.urls', namespace='store')),
]

# Serve media files and static files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
