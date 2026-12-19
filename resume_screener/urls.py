"""
resume_screener/urls.py  — Root URL configuration
---------------------------------------------------
WHY TWO URL FILES?
  Django uses a two-level URL system:
  1. This ROOT file: maps top-level paths to each app's urls.py
  2. screener/urls.py: maps specific paths inside the screener app

  This keeps URL routing modular — as the project grows, each app
  manages its own URLs independently.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),

    # Route everything (empty prefix '') to the screener app's urls.py
    # WHY include('')? Our app IS the whole site, so it handles all routes.
    path('', include('screener.urls')),
]

# WHY + static(...)? In DEBUG mode, Django can serve uploaded media files
# directly. In production you'd use Nginx for this, but for development
# this one line is enough.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)