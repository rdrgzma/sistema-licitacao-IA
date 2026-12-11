"""Schema de saída estruturada do agente (validado pelo AGNO/Pydantic)."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class TriagemOutput(BaseModel):
    relevante: bool = Field(description="True se o edital possivelmente é da área de atuação da empresa.")
    motivo: str = Field(description="Justificativa curta da triagem.")


class AnaliseOutput(BaseModel):
    decisao: Literal["pode_participar", "nao_pode", "inconclusivo"] = Field(
        description="Decisão final sobre a participação."
    )
    precisao: int = Field(ge=0, le=100, description="Confiança da decisão, de 0 a 100.")
    resumo_executivo: str = Field(description="Resumo executivo do edital para a diretoria (2-4 frases).")
    pontos_relevantes: list[str] = Field(
        default_factory=list, description="Pontos relevantes: prazos, valor, exigências, habilitação."
    )
    servicos_identificados: list[str] = Field(
        default_factory=list, description="Serviços do objeto identificados no edital."
    )
    justificativa: str = Field(description="Justificativa objetiva da decisão à luz dos critérios.")
