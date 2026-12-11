from django.db.models import Avg, Count
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.permissions import IsAdmin, IsDiretoria

from .models import AnalysisStatus, DecisionStage, Edital, IngestionRun
from .serializers import (
    EditalDetailSerializer,
    EditalListSerializer,
    IngestaoRequestSerializer,
    IngestionRunSerializer,
)
from .tasks import ingestao_periodo


class EditalViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = Edital.objects.all()

    def get_serializer_class(self):
        return EditalDetailSerializer if self.action == "retrieve" else EditalListSerializer

    def get_queryset(self):
        qs = super().get_queryset().select_related("analise")
        # Filtros só na listagem (não no retrieve/decidir, p/ não bloquear acesso direto).
        if self.action != "list":
            return qs

        params = self.request.query_params
        if status := params.get("status"):
            qs = qs.filter(status=status)
        if stage := params.get("decision_stage"):
            qs = qs.filter(decision_stage=stage)
        if uf := params.get("uf"):
            qs = qs.filter(uf=uf.upper())
        if modalidade := params.get("modalidade_id"):
            qs = qs.filter(modalidade_id=modalidade)
        if decisao := params.get("decisao"):
            qs = qs.filter(analise__decisao=decisao)
        if busca := params.get("q"):
            qs = qs.filter(objeto__icontains=busca)

        # Prazo: padrão esconde vencidos — EXCETO os que estamos participando ou ganhamos
        # (esses seguem visíveis mesmo após o prazo, pois o processo continua/foi ganho).
        from django.utils import timezone
        from django.db.models import Q
        from .models import STAGES_SEMPRE_VISIVEIS
        agora = timezone.now()
        prazo = params.get("prazo", "vigentes")
        if prazo == "vencidos":
            qs = qs.filter(data_encerramento_proposta__lt=agora).exclude(
                decision_stage__in=STAGES_SEMPRE_VISIVEIS
            )
        elif prazo != "todos":  # "vigentes" (padrão)
            qs = qs.filter(
                Q(data_encerramento_proposta__gte=agora)
                | Q(data_encerramento_proposta__isnull=True)
                | Q(decision_stage__in=STAGES_SEMPRE_VISIVEIS)
            )
        return qs

    @action(detail=False, methods=["post"], permission_classes=[IsAdmin])
    def ingerir(self, request):
        """Dispara ingestão sob demanda (assíncrona via Celery)."""
        serializer = IngestaoRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        di = serializer.validated_data["data_inicial"]
        df = serializer.validated_data["data_final"]
        task = ingestao_periodo.delay(di.isoformat(), df.isoformat())
        return Response(
            {"task_id": task.id, "data_inicial": di, "data_final": df, "status": "enfileirado"},
            status=202,
        )

    @action(detail=True, methods=["patch"], permission_classes=[IsDiretoria])
    def decidir(self, request, pk=None):
        """Move o edital no pipeline da diretoria (Pendente/Vamos/Não vamos)."""
        edital = self.get_object()
        stage = request.data.get("decision_stage")
        if stage not in DecisionStage.values:
            return Response(
                {"detail": f"decision_stage inválido. Opções: {DecisionStage.values}"},
                status=400,
            )
        edital.decision_stage = stage
        edital.save(update_fields=["decision_stage"])
        return Response(EditalListSerializer(edital).data)

    @action(detail=False, methods=["get"])
    def stats(self, request):
        """Indicadores para o dashboard."""
        qs = Edital.objects.all()
        por_status = {r["status"]: r["n"] for r in qs.values("status").annotate(n=Count("id"))}
        por_stage = {
            r["decision_stage"]: r["n"]
            for r in qs.values("decision_stage").annotate(n=Count("id"))
        }
        por_decisao = {
            r["analise__decisao"]: r["n"]
            for r in qs.exclude(analise__isnull=True)
            .values("analise__decisao")
            .annotate(n=Count("id"))
        }
        top_uf = list(
            qs.exclude(uf="").values("uf").annotate(n=Count("id")).order_by("-n")[:8]
        )
        analisados = qs.filter(status=AnalysisStatus.ANALISADO)
        precisao_media = analisados.aggregate(m=Avg("analise__precisao"))["m"]
        aptos = analisados.filter(analise__decisao="pode_participar").count()

        # Acurácia validada pela diretoria (feedback)
        avaliados = analisados.filter(analise__feedback_correto__isnull=False).count()
        acertos = analisados.filter(analise__feedback_correto=True).count()
        acuracia = round(100 * acertos / avaliados, 1) if avaliados else None

        return Response({
            "total": qs.count(),
            "por_status": por_status,
            "por_stage": por_stage,
            "por_decisao": por_decisao,
            "top_uf": top_uf,
            "analisados": analisados.count(),
            "aptos": aptos,
            "pendentes_decisao": por_stage.get(DecisionStage.PENDENTE, 0),
            "precisao_media": round(precisao_media, 1) if precisao_media else None,
            "feedback_avaliados": avaliados,
            "feedback_acuracia": acuracia,
        })


class IngestionRunViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = IngestionRun.objects.all()
    serializer_class = IngestionRunSerializer
    permission_classes = [IsAdmin]
