from rest_framework.routers import DefaultRouter

from .views import EditalViewSet, IngestionRunViewSet

router = DefaultRouter()
router.register(r"editais", EditalViewSet, basename="edital")
router.register(r"ingestoes", IngestionRunViewSet, basename="ingestao")

urlpatterns = router.urls
