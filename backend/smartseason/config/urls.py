from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/users/", include("apps.accounts.urls_users")),
    path("api/v1/fields/", include("apps.fields.urls")),
    path("api/v1/updates/", include("apps.updates.urls")),
    path("api/v1/dashboard/", include("apps.dashboard.urls")),
]
