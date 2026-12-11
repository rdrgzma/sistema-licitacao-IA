"""Extração de texto dos documentos do edital (PDF e ZIP contendo PDFs)."""
from __future__ import annotations

import io
import logging
import zipfile

from pypdf import PdfReader

logger = logging.getLogger(__name__)

MAX_CHARS = 18000  # corta para caber no contexto/custo da triagem


def _texto_de_pdf(fonte, max_chars: int) -> str:
    """Extrai texto de um PDF (caminho ou file-like)."""
    try:
        reader = PdfReader(fonte)
    except Exception as e:  # noqa: BLE001
        logger.warning("Falha ao abrir PDF: %s", e)
        return ""
    partes: list[str] = []
    total = 0
    for page in reader.pages:
        try:
            txt = page.extract_text() or ""
        except Exception:  # noqa: BLE001
            txt = ""
        if not txt:
            continue
        partes.append(txt)
        total += len(txt)
        if total >= max_chars:
            break
    return "\n".join(partes)[:max_chars].strip()


def _texto_de_zip(path: str, max_chars: int) -> str:
    """Abre um ZIP e extrai o texto dos PDFs contidos (o PNCP às vezes zipa o edital)."""
    textos: list[str] = []
    restante = max_chars
    try:
        with zipfile.ZipFile(path) as zf:
            nomes = [n for n in zf.namelist() if n.lower().endswith(".pdf")]
            for nome in nomes:
                try:
                    dados = zf.read(nome)
                except Exception:  # noqa: BLE001
                    continue
                t = _texto_de_pdf(io.BytesIO(dados), restante)
                if t:
                    textos.append(t)
                    restante -= len(t)
                if restante <= 0:
                    break
    except Exception as e:  # noqa: BLE001
        logger.warning("Falha ao abrir ZIP %s: %s", path, e)
        return ""
    return "\n\n".join(textos).strip()


def extrair_texto_arquivo(path: str, max_chars: int = MAX_CHARS) -> str:
    """Detecta o tipo real pelo cabeçalho (PDF ou ZIP) e extrai o texto."""
    try:
        with open(path, "rb") as f:
            assinatura = f.read(4)
    except OSError as e:
        logger.warning("Falha ao ler arquivo %s: %s", path, e)
        return ""
    if assinatura[:2] == b"PK":  # ZIP
        return _texto_de_zip(path, max_chars)
    return _texto_de_pdf(path, max_chars)


def extrair_texto_edital(edital, max_chars: int = MAX_CHARS) -> str:
    """Concatena o texto dos arquivos baixados do edital."""
    textos: list[str] = []
    restante = max_chars
    for arq in edital.arquivos.filter(baixado=True):
        if not arq.arquivo:
            continue
        try:
            caminho = arq.arquivo.path
        except (ValueError, NotImplementedError):
            continue
        t = extrair_texto_arquivo(caminho, max_chars=restante)
        if t:
            textos.append(f"[{arq.tipo_documento or arq.titulo}]\n{t}")
            restante -= len(t)
        if restante <= 0:
            break
    return "\n\n".join(textos).strip()
