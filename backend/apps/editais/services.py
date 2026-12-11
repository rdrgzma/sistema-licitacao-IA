"""Serviço de ingestão de editais do PNCP — idempotente e resiliente."""
from __future__ import annotations

import logging
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.core.files.base import ContentFile
from django.utils import timezone

from .models import Edital, EditalArquivo, IngestionRun
from .pncp import DEFAULT_MODALIDADES, PncpClient

logger = logging.getLogger(__name__)

# Tipos de documento que nos interessam baixar.
TIPOS_DOC_RELEVANTES = {"Edital", "Anexo", "Termo de Referência"}


def _parse_dt(value):
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
    except (ValueError, TypeError):
        return None
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt, timezone.get_current_timezone())
    return dt


def _parse_decimal(value):
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _map_item(item: dict) -> dict:
    orgao = item.get("orgaoEntidade") or {}
    unidade = item.get("unidadeOrgao") or {}
    return {
        "orgao_cnpj": orgao.get("cnpj", "") or "",
        "ano_compra": item.get("anoCompra") or 0,
        "sequencial_compra": item.get("sequencialCompra") or 0,
        "objeto": item.get("objetoCompra", "") or "",
        "orgao_razao_social": (orgao.get("razaoSocial") or "")[:255],
        "unidade_nome": (unidade.get("nomeUnidade") or "")[:255],
        "municipio": (unidade.get("municipioNome") or "")[:120],
        "uf": (unidade.get("ufSigla") or "")[:2],
        "codigo_ibge": (unidade.get("codigoIbge") or "")[:10],
        "modalidade_id": item.get("modalidadeId"),
        "modalidade_nome": (item.get("modalidadeNome") or "")[:120],
        "situacao": (item.get("situacaoCompraNome") or "")[:120],
        "valor_estimado": _parse_decimal(item.get("valorTotalEstimado")),
        "data_publicacao": _parse_dt(item.get("dataPublicacaoPncp")),
        "data_abertura_proposta": _parse_dt(item.get("dataAberturaProposta")),
        "data_encerramento_proposta": _parse_dt(item.get("dataEncerramentoProposta")),
        "link_origem": (item.get("linkSistemaOrigem") or "")[:1000],
        "raw": item,
    }


def _baixar_arquivos(client: PncpClient, edital: Edital) -> None:
    try:
        arquivos = client.listar_arquivos(
            edital.orgao_cnpj, edital.ano_compra, edital.sequencial_compra
        )
    except Exception as e:  # noqa: BLE001 — resiliência por edital
        logger.warning("Falha ao listar arquivos de %s: %s", edital.numero_controle_pncp, e)
        return

    for arq in arquivos:
        seq = arq.get("sequencialDocumento")
        if seq is None:
            continue
        obj, _ = EditalArquivo.objects.get_or_create(
            edital=edital,
            sequencial_documento=seq,
            defaults={
                "titulo": (arq.get("titulo") or "")[:300],
                "tipo_documento": (arq.get("tipoDocumentoNome") or "")[:120],
                "url_origem": arq.get("url") or arq.get("uri") or "",
            },
        )
        if obj.baixado or not obj.url_origem:
            continue
        try:
            conteudo, nome = client.baixar_arquivo(obj.url_origem)
            fname = f"{edital.numero_controle_pncp.replace('/', '_')}_{seq}_{nome}"[:200]
            obj.arquivo.save(fname, ContentFile(conteudo), save=False)
            obj.baixado = True
            obj.erro_download = ""
        except Exception as e:  # noqa: BLE001
            obj.erro_download = str(e)[:300]
            logger.warning("Falha download %s: %s", obj.url_origem, e)
        obj.save()


def ingerir_periodo(
    data_inicial: date,
    data_final: date,
    modalidades: list[int] | None = None,
    baixar_pdfs: bool = True,
) -> IngestionRun:
    """Ingere editais publicados no intervalo. Idempotente por numeroControlePNCP."""
    modalidades = modalidades or getattr(settings, "PNCP_MODALIDADES", DEFAULT_MODALIDADES)
    run = IngestionRun.objects.create(data_inicial=data_inicial, data_final=data_final)

    with PncpClient() as client:
        for modalidade in modalidades:
            try:
                for item in client.iter_contratacoes(data_inicial, data_final, modalidade):
                    numero = item.get("numeroControlePNCP")
                    if not numero:
                        continue
                    run.encontrados += 1
                    campos = _map_item(item)
                    edital, criado = Edital.objects.update_or_create(
                        numero_controle_pncp=numero, defaults=campos
                    )
                    if criado:
                        run.novos += 1
                    else:
                        run.atualizados += 1
                    if baixar_pdfs and (criado or not edital.arquivos.exists()):
                        _baixar_arquivos(client, edital)
            except Exception as e:  # noqa: BLE001 — não aborta as outras modalidades
                run.erros += 1
                run.detalhe_erros.append({"modalidade": modalidade, "erro": str(e)[:300]})
                logger.exception("Erro ingerindo modalidade %s", modalidade)

    run.finalizado_em = timezone.now()
    run.sucesso = run.erros == 0
    run.save()
    logger.info(
        "Ingestão %s→%s: %s encontrados, %s novos, %s atualizados, %s erros",
        data_inicial, data_final, run.encontrados, run.novos, run.atualizados, run.erros,
    )
    return run
