from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import FieldViewSet

router = DefaultRouter()
router.register("", FieldViewSet, basename="field")

urlpatterns = [
    path("", include(router.urls)),
]
