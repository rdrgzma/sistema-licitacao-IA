"""Pipeline de análise de editais.

Dois níveis quando há OPENAI_API_KEY:
  1) Triagem barata (gpt-5-nano) — descarta o que claramente não é da área.
  2) Decisão precisa (gpt-5) — saída estruturada validada.

Sem chave: fallback heurístico determinístico (modo="heuristico").
"""
from __future__ import annotations

import logging
import os
import re

from django.conf import settings

from apps.editais.models import AnalysisStatus, Edital

from .extraction import extrair_texto_edital
from .models import AgentConfig, AnaliseResultado, CompanyCapability, Decisao, parse_termos
from .rag import recuperar_capacidades
from .schema import AnaliseOutput, TriagemOutput

logger = logging.getLogger(__name__)

def _termos_area(config, capacidades_titulos: list[str] | None = None) -> list[str]:
    """Palavras-chave da área de atuação (config) ou, se vazio, títulos das capacidades."""
    termos = parse_termos(config.termos_area)
    if termos:
        return termos
    if capacidades_titulos is None:
        capacidades_titulos = list(
            CompanyCapability.objects.filter(ativo=True).values_list("titulo", flat=True)
        )
    return parse_termos("\n".join(t.replace("/", "\n") for t in capacidades_titulos))


def _termos_fora(config) -> list[str]:
    return parse_termos(config.termos_fora)


def _openai_key(config) -> str:
    """Chave da config do sistema (banco) tem prioridade; .env é fallback."""
    return (config.openai_api_key or "").strip() or getattr(settings, "OPENAI_API_KEY", "")


def _tem_openai(config) -> bool:
    return bool(_openai_key(config))


def _norm(texto: str) -> str:
    return re.sub(r"\s+", " ", (texto or "").lower())


def _brl(value) -> str:
    """Formata valor em reais no padrão pt-BR: 403507089.36 -> R$ 403.507.089,36."""
    if value in (None, ""):
        return "—"
    s = f"{float(value):,.2f}"  # 403,507,089.36
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"


def _build_context(edital: Edital, texto: str, capacidades: list[dict], config: AgentConfig) -> str:
    caps = "\n".join(f"- {c['titulo']}: {c['texto']}" for c in capacidades) or "(nenhuma cadastrada)"
    return (
        f"## Empresa\n{config.nome_empresa}\n\n"
        f"## Critérios de decisão\n{config.criterios_decisao}\n\n"
        f"## Capacidades da empresa (recuperadas por relevância)\n{caps}\n\n"
        f"## Edital\n"
        f"Objeto: {edital.objeto}\n"
        f"Órgão: {edital.orgao_razao_social} — {edital.municipio}/{edital.uf}\n"
        f"Modalidade: {edital.modalidade_nome}\n"
        f"Valor estimado: {edital.valor_estimado}\n"
        f"Encerramento das propostas: {edital.data_encerramento_proposta}\n\n"
        f"## Trecho dos documentos do edital\n{texto[:12000] or '(sem texto extraível)'}\n"
    )


# ---------------------------------------------------------------- modo real (AGNO)
def _analisar_real(edital, texto, capacidades, config) -> tuple[AnaliseOutput, dict]:
    from agno.agent import Agent
    from agno.models.openai import OpenAIChat

    os.environ["OPENAI_API_KEY"] = _openai_key(config)
    modelo_triagem = config.modelo_triagem or settings.LLM_MODEL_TRIAGE
    modelo_decisao = config.modelo_decisao or settings.LLM_MODEL_DECISION
    contexto = _build_context(edital, texto, capacidades, config)

    # 1) Triagem barata
    area = ", ".join(_termos_area(config)[:40])
    triador = Agent(
        model=OpenAIChat(id=modelo_triagem),
        response_model=TriagemOutput,
        instructions=(
            f"Você faz a triagem rápida de editais para a empresa {config.nome_empresa}. "
            f"Área de atuação (palavras-chave): {area or 'ver capacidades cadastradas'}. "
            "Responda se o edital é POSSIVELMENTE da área de atuação da empresa. "
            "Na dúvida, marque relevante=true (a etapa seguinte decide)."
        ),
    )
    triagem: TriagemOutput = triador.run(f"Objeto: {edital.objeto}\n\nÉ da área?").content

    meta = {
        "modelo_triagem": modelo_triagem,
        "modelo_decisao": modelo_decisao,
        "triagem_aprovada": triagem.relevante,
    }
    if not triagem.relevante:
        return (
            AnaliseOutput(
                decisao="nao_pode",
                precisao=85,
                resumo_executivo=f"Triagem: edital fora da área de atuação. {triagem.motivo}",
                pontos_relevantes=[],
                servicos_identificados=[],
                justificativa=triagem.motivo,
            ),
            meta,
        )

    # 2) Decisão precisa
    decisor = Agent(
        model=OpenAIChat(id=modelo_decisao),
        response_model=AnaliseOutput,
        instructions=(
            f"Empresa analisada: {config.nome_empresa}.\n{config.instrucoes}\n\n"
            "Baseie a decisão estritamente nos critérios e nas capacidades fornecidas. "
            "Seja rigoroso com a precisão: só use valores altos (>90) quando houver evidência clara. "
            "Escreva o resumo executivo para a diretoria de forma objetiva."
        ),
    )
    resultado: AnaliseOutput = decisor.run(contexto).content
    return resultado, meta


# ------------------------------------------------------------- fallback heurístico
def _analisar_heuristico(edital, texto, capacidades, config) -> tuple[AnaliseOutput, dict]:
    base = _norm(f"{edital.objeto} {texto}")
    achados_area = [t for t in _termos_area(config) if t in base]
    achados_fora = [t for t in _termos_fora(config) if t in base]
    score_cap = max([c["score"] or 0 for c in capacidades], default=0)

    if achados_area and not achados_fora:
        decisao = Decisao.PODE
        precisao = min(95, 60 + 8 * len(achados_area) + int(score_cap * 20))
    elif achados_area and achados_fora:
        # Conflito real (objeto menciona área e fora dela): único caso inconclusivo.
        decisao = Decisao.INCONCLUSIVO
        precisao = 55
    elif achados_fora:
        decisao = Decisao.NAO
        precisao = min(92, 75 + 5 * len(achados_fora))
    else:
        # Sem termos de área: provavelmente fora do escopo da empresa.
        decisao = Decisao.NAO
        precisao = 70

    resumo = (
        f"{edital.objeto[:200]} — Órgão: {edital.municipio}/{edital.uf}. "
        f"Valor estimado: {_brl(edital.valor_estimado)}."
    )
    pontos = []
    if edital.data_encerramento_proposta:
        pontos.append(f"Encerramento das propostas: {edital.data_encerramento_proposta:%d/%m/%Y %H:%M}")
    if edital.valor_estimado:
        pontos.append(f"Valor estimado: {_brl(edital.valor_estimado)}")
    if achados_area:
        pontos.append("Termos de área encontrados: " + ", ".join(achados_area[:6]))
    if achados_fora:
        pontos.append("Termos fora da área: " + ", ".join(achados_fora[:6]))

    out = AnaliseOutput(
        decisao=decisao.value,
        precisao=int(precisao),
        resumo_executivo=resumo,
        pontos_relevantes=pontos,
        servicos_identificados=achados_area,
        justificativa=(
            "Análise heurística (sem modelo de IA configurado): baseada em termos de área "
            "vs. fora da área e na similaridade com as capacidades da empresa."
        ),
    )
    return out, {"modelo_triagem": "", "modelo_decisao": "", "triagem_aprovada": True}


# ----------------------------------------------------------------- orquestração
def analisar_edital(edital: Edital, *, forcar: bool = False) -> AnaliseResultado:
    if hasattr(edital, "analise") and not forcar:
        return edital.analise

    config = AgentConfig.load()
    edital.status = AnalysisStatus.ANALISANDO
    edital.save(update_fields=["status"])

    try:
        texto = extrair_texto_edital(edital)
        capacidades = recuperar_capacidades(f"{edital.objeto}\n{texto[:2000]}", k=5)

        usar_real = _tem_openai(config)
        if usar_real:
            try:
                out, meta = _analisar_real(edital, texto, capacidades, config)
                modo = "real"
            except Exception as e:  # noqa: BLE001 — degrada para heurística sem perder o edital
                logger.exception("Falha no modelo real, usando heurística: %s", e)
                out, meta = _analisar_heuristico(edital, texto, capacidades, config)
                modo = "heuristico"
        else:
            out, meta = _analisar_heuristico(edital, texto, capacidades, config)
            modo = "heuristico"

        resultado, _ = AnaliseResultado.objects.update_or_create(
            edital=edital,
            defaults=dict(
                decisao=out.decisao,
                precisao=out.precisao,
                resumo_executivo=out.resumo_executivo,
                pontos_relevantes=out.pontos_relevantes,
                servicos_identificados=out.servicos_identificados,
                justificativa=out.justificativa,
                modo=modo,
                modelo_triagem=meta.get("modelo_triagem", ""),
                modelo_decisao=meta.get("modelo_decisao", ""),
                triagem_aprovada=meta.get("triagem_aprovada", True),
                capacidades_usadas=[c["titulo"] for c in capacidades],
            ),
        )
        edital.status = AnalysisStatus.ANALISADO
        edital.save(update_fields=["status"])
        return resultado
    except Exception:
        edital.status = AnalysisStatus.ERRO
        edital.save(update_fields=["status"])
        raise
