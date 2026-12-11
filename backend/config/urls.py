from django.conf import settings
from django.http import JsonResponse
from django.urls import include, path, re_path
from django.views.static import serve


def health(_request):
    return JsonResponse({"status": "ok", "service": "licitacao-ia"})


urlpatterns = [
    path("api/health/", health),
    path("api/", include("apps.accounts.urls")),
    path("api/", include("apps.editais.urls")),
    path("api/", include("apps.agente.urls")),
    # Mídia (PDFs dos editais) — servida pelo app também em produção (escala interna).
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
]
