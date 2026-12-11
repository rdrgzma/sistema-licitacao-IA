"""RAG com ChromaDB sobre as capacidades da empresa (treinamento do agente).

Usa embeddings locais (default do ChromaDB, MiniLM via ONNX) — sem dependência
de API externa para indexação/recuperação.
"""
from __future__ import annotations

import logging

import chromadb
from chromadb.config import Settings as ChromaSettings
from django.conf import settings

from .models import CompanyCapability

logger = logging.getLogger(__name__)

COLLECTION = "capacidades_empresa"


def _client():
    return chromadb.PersistentClient(
        path=settings.CHROMA_PERSIST_DIR,
        settings=ChromaSettings(anonymized_telemetry=False),
    )


def _collection():
    return _client().get_or_create_collection(COLLECTION)


def reindexar_capacidades() -> int:
    """Reconstrói o índice a partir das capacidades ativas. Retorna a quantidade."""
    client = _client()
    try:
        client.delete_collection(COLLECTION)
    except Exception:  # noqa: BLE001 — coleção pode não existir
        pass
    col = client.get_or_create_collection(COLLECTION)

    caps = list(CompanyCapability.objects.filter(ativo=True))
    if not caps:
        logger.info("Nenhuma capacidade ativa para indexar.")
        return 0
    col.add(
        ids=[str(c.id) for c in caps],
        documents=[c.texto_indexavel for c in caps],
        metadatas=[{"titulo": c.titulo} for c in caps],
    )
    logger.info("RAG: %s capacidades indexadas.", len(caps))
    return len(caps)


def recuperar_capacidades(consulta: str, k: int = 5) -> list[dict]:
    """Top-K capacidades mais relevantes ao texto de consulta."""
    if not consulta.strip():
        return []
    col = _collection()
    if col.count() == 0:
        reindexar_capacidades()
        col = _collection()
        if col.count() == 0:
            return []
    n = min(k, col.count())
    res = col.query(query_texts=[consulta[:4000]], n_results=n)
    docs = (res.get("documents") or [[]])[0]
    metas = (res.get("metadatas") or [[]])[0]
    dists = (res.get("distances") or [[]])[0]
    out = []
    for doc, meta, dist in zip(docs, metas, dists):
        # ChromaDB default = distância L2 (menor = mais similar). Converte p/ 0-1.
        score = round(1.0 / (1.0 + float(dist)), 4) if dist is not None else None
        out.append({
            "titulo": (meta or {}).get("titulo", ""),
            "texto": doc,
            "score": score,
        })
    return out
