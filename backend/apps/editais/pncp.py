"""Cliente da API pública de consultas do PNCP.

Contrato verificado em 2026-06:
- Consulta: GET /api/consulta/v1/contratacoes/publicacao
- Arquivos: GET /api/pncp/v1/orgaos/{cnpj}/compras/{ano}/{seq}/arquivos
"""
from __future__ import annotations

import logging
import time
from datetime import date
from typing import Iterator

import httpx

logger = logging.getLogger(__name__)

CONSULTA_BASE = "https://pncp.gov.br/api/consulta"
PNCP_BASE = "https://pncp.gov.br/api/pncp"

# Modalidades de contratação relevantes (configurável via settings).
# 4 Concorrência Eletrônica, 5 Concorrência Presencial,
# 6 Pregão Eletrônico, 7 Pregão Presencial.
DEFAULT_MODALIDADES = [6, 4, 7, 5]

TAMANHO_PAGINA = 50  # API exige >= 10


class PncpClient:
    def __init__(self, timeout: float = 40.0):
        self._client = httpx.Client(
            timeout=timeout,
            headers={"Accept": "application/json", "User-Agent": "Licitacao-IA/1.0"},
        )

    def _get(self, url: str, params: dict | None = None, *, max_retries: int = 4) -> httpx.Response:
        """GET com backoff em 429/5xx (a API do PNCP limita taxa)."""
        delay = 1.0
        for tentativa in range(max_retries + 1):
            resp = self._client.get(url, params=params, follow_redirects=True)
            if resp.status_code == 429 or resp.status_code >= 500:
                if tentativa == max_retries:
                    resp.raise_for_status()
                espera = float(resp.headers.get("Retry-After") or delay)
                logger.info("PNCP %s — aguardando %.1fs (tentativa %s)", resp.status_code, espera, tentativa + 1)
                time.sleep(espera)
                delay = min(delay * 2, 16)
                continue
            return resp
        return resp  # pragma: no cover

    def close(self):
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def consultar_publicacao(
        self, data_inicial: date, data_final: date, modalidade: int, pagina: int
    ) -> dict:
        """Uma página da consulta por data de publicação."""
        params = {
            "dataInicial": data_inicial.strftime("%Y%m%d"),
            "dataFinal": data_final.strftime("%Y%m%d"),
            "codigoModalidadeContratacao": modalidade,
            "pagina": pagina,
            "tamanhoPagina": TAMANHO_PAGINA,
        }
        resp = self._get(f"{CONSULTA_BASE}/v1/contratacoes/publicacao", params=params)
        resp.raise_for_status()
        return resp.json()

    def iter_contratacoes(
        self, data_inicial: date, data_final: date, modalidade: int
    ) -> Iterator[dict]:
        """Itera todos os itens de uma modalidade, paginando até o fim.

        Erros de página individual são logados e a página é pulada (resiliência).
        """
        pagina = 1
        total_paginas = 1
        while pagina <= total_paginas:
            try:
                payload = self.consultar_publicacao(data_inicial, data_final, modalidade, pagina)
            except httpx.HTTPStatusError as e:
                # 204/sem conteúdo ou erro pontual: encerra esta modalidade.
                if e.response.status_code in (204, 404):
                    return
                logger.warning("PNCP consulta falhou mod=%s pag=%s: %s", modalidade, pagina, e)
                pagina += 1
                continue
            total_paginas = payload.get("totalPaginas") or 0
            for item in payload.get("data", []) or []:
                yield item
            pagina += 1

    def listar_arquivos(self, cnpj: str, ano: int, sequencial: int) -> list[dict]:
        url = f"{PNCP_BASE}/v1/orgaos/{cnpj}/compras/{ano}/{sequencial}/arquivos"
        resp = self._get(url)
        if resp.status_code in (204, 404):
            return []
        resp.raise_for_status()
        data = resp.json()
        return data if isinstance(data, list) else []

    def baixar_arquivo(self, url: str) -> tuple[bytes, str]:
        """Baixa o binário e devolve (conteúdo, nome sugerido)."""
        resp = self._get(url)
        resp.raise_for_status()
        nome = "documento.pdf"
        cd = resp.headers.get("content-disposition", "")
        if "filename=" in cd:
            nome = cd.split("filename=")[-1].strip('"; ')
        return resp.content, nome
