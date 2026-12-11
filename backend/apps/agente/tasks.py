from __future__ import annotations

import logging

from celery import shared_task
from django.db.models import Q
from django.utils import timezone

from apps.editais.models import AnalysisStatus, Edital

from .analyzer import analisar_edital

logger = logging.getLogger(__name__)


@shared_task(name="agente.analisar_edital")
def analisar_edital_task(edital_id: int, forcar: bool = False):
    edital = Edital.objects.get(pk=edital_id)
    resultado = analisar_edital(edital, forcar=forcar)
    return {
        "edital_id": edital_id,
        "decisao": resultado.decisao,
        "precisao": resultado.precisao,
        "modo": resultado.modo,
    }


@shared_task(name="agente.analisar_pendentes")
def analisar_pendentes(limite: int = 50):
    """Enfileira a análise dos editais pendentes, um a um.

    Nunca analisa editais vencidos (prazo de propostas já encerrado). Prioriza os de
    prazo mais próximo. Editais sem prazo informado são analisados normalmente.
    """
    agora = timezone.now()
    ids = list(
        Edital.objects.filter(status=AnalysisStatus.PENDENTE)
        .filter(Q(data_encerramento_proposta__gte=agora) | Q(data_encerramento_proposta__isnull=True))
        .order_by("data_encerramento_proposta")
        .values_list("id", flat=True)[:limite]
    )
    Edital.objects.filter(id__in=ids).update(status=AnalysisStatus.NA_FILA)
    for eid in ids:
        analisar_edital_task.delay(eid)
    return {"enfileirados": len(ids)}
