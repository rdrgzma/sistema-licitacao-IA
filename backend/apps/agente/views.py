from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdmin, IsDiretoria
from apps.editais.models import AnalysisStatus, Edital

from .models import AgentConfig, AnaliseResultado, CompanyCapability
from .rag import reindexar_capacidades
from .serializers import (
    AgentConfigSerializer,
    AnaliseResultadoSerializer,
    CompanyCapabilitySerializer,
    FeedbackSerializer,
)
from .tasks import analisar_edital_task, analisar_pendentes


class AgentConfigView(APIView):
    """Configuração singleton do agente. GET autenticado, PUT só Admin."""

    def get_permissions(self):
        return [IsAdmin()] if self.request.method != "GET" else [IsAuthenticated()]

    def get(self, request):
        return Response(AgentConfigSerializer(AgentConfig.load()).data)

    def put(self, request):
        serializer = AgentConfigSerializer(AgentConfig.load(), data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class CompanyCapabilityViewSet(viewsets.ModelViewSet):
    queryset = CompanyCapability.objects.all()
    serializer_class = CompanyCapabilitySerializer
    permission_classes = [IsAdmin]

    def _reindex(self):
        return reindexar_capacidades()

    def perform_create(self, serializer):
        serializer.save()
        self._reindex()

    def perform_update(self, serializer):
        serializer.save()
        self._reindex()

    def perform_destroy(self, instance):
        instance.delete()
        self._reindex()

    @action(detail=False, methods=["post"])
    def reindexar(self, request):
        return Response({"indexadas": self._reindex()})


class AnaliseTriggerView(APIView):
    """Dispara a análise de um edital específico (Diretoria/Admin)."""
    permission_classes = [IsDiretoria]

    def post(self, request, edital_id: int):
        if not Edital.objects.filter(pk=edital_id).exists():
            return Response({"detail": "Edital não encontrado."}, status=404)
        forcar = bool(request.data.get("forcar"))
        task = analisar_edital_task.delay(edital_id, forcar)
        return Response({"task_id": task.id, "status": "enfileirado"}, status=202)


class FeedbackView(APIView):
    """Diretoria valida se a IA acertou — base da acurácia e da melhoria contínua."""
    permission_classes = [IsDiretoria]

    def post(self, request, edital_id: int):
        try:
            analise = AnaliseResultado.objects.get(edital_id=edital_id)
        except AnaliseResultado.DoesNotExist:
            return Response({"detail": "Edital ainda não analisado."}, status=404)

        serializer = FeedbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        analise.feedback_correto = data["correto"]
        analise.feedback_decisao_correta = (
            "" if data["correto"] else data.get("decisao_correta", "")
        )
        analise.feedback_comentario = data.get("comentario", "")
        analise.feedback_por = request.user
        analise.feedback_em = timezone.now()
        analise.save()
        return Response(AnaliseResultadoSerializer(analise).data)


class AnalisarPendentesView(APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        limite = int(request.data.get("limite", 50))
        task = analisar_pendentes.delay(limite)
        pendentes = Edital.objects.filter(status=AnalysisStatus.PENDENTE).count()
        return Response(
            {"task_id": task.id, "pendentes": pendentes, "limite": limite, "status": "enfileirado"},
            status=status.HTTP_202_ACCEPTED,
        )
