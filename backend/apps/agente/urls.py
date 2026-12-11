from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AgentConfigView,
    AnalisarPendentesView,
    AnaliseTriggerView,
    CompanyCapabilityViewSet,
    FeedbackView,
)

router = DefaultRouter()
router.register(r"capacidades", CompanyCapabilityViewSet, basename="capacidade")

urlpatterns = [
    path("agente/config/", AgentConfigView.as_view(), name="agente-config"),
    path("agente/analisar-pendentes/", AnalisarPendentesView.as_view(), name="analisar-pendentes"),
    path("agente/editais/<int:edital_id>/analisar/", AnaliseTriggerView.as_view(), name="analisar-edital"),
    path("agente/editais/<int:edital_id>/feedback/", FeedbackView.as_view(), name="feedback-edital"),
    path("agente/", include(router.urls)),
]
