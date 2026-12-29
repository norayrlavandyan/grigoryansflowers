from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from shop.admin import admin_site
from shop.views import storefront
urlpatterns = [path("admin/", admin_site.urls), path("api/", include("shop.urls")), path("", storefront)]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
