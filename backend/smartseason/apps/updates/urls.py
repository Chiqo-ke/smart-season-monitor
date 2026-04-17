from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import FieldUpdateViewSet

router = DefaultRouter()
router.register("", FieldUpdateViewSet, basename="fieldupdate")

urlpatterns = [
    path("", include(router.urls)),
]
