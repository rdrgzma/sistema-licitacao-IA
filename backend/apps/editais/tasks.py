from __future__ import annotations

import logging
from datetime import date, datetime

from celery import shared_task
from django.utils import timezone

from .services import ingerir_periodo

logger = logging.getLogger(__name__)


def _to_date(value) -> date:
    if isinstance(value, date):
        return value
    return datetime.strptime(value, "%Y-%m-%d").date()


@shared_task(name="editais.ingestao_diaria")
def ingestao_diaria():
    """Job agendado (~09h): ingere os editais publicados hoje."""
    hoje = timezone.localdate()
    run = ingerir_periodo(hoje, hoje)
    return {"run_id": run.id, "novos": run.novos, "encontrados": run.encontrados}


@shared_task(name="editais.ingestao_periodo")
def ingestao_periodo(data_inicial: str, data_final: str, modalidades=None):
    """Ingestão sob demanda para um intervalo (disparada pela API)."""
    run = ingerir_periodo(_to_date(data_inicial), _to_date(data_final), modalidades=modalidades)
    return {
        "run_id": run.id,
        "encontrados": run.encontrados,
        "novos": run.novos,
        "atualizados": run.atualizados,
        "erros": run.erros,
    }
