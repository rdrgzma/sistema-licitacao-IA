from django.db import models


class Decisao(models.TextChoices):
    PODE = "pode_participar", "Pode participar"
    NAO = "nao_pode", "Não pode participar"
    INCONCLUSIVO = "inconclusivo", "Inconclusivo"


# Valores iniciais neutros. Ajuste tudo pela tela "Configuração do Agente".
DEFAULT_NOME_AGENTE = "Agente de Licitações"
DEFAULT_NOME_EMPRESA = "Sua Empresa"
DEFAULT_INSTRUCOES = (
    "Você é um analista de licitações da empresa informada. Analise o edital e decida se a "
    "empresa PODE participar, considerando o objeto, os serviços/produtos exigidos e as "
    "capacidades da empresa fornecidas no contexto."
)
DEFAULT_CRITERIOS = (
    "A empresa PODE participar quando o objeto do edital corresponde a um ou mais dos "
    "serviços/produtos listados nas capacidades cadastradas.\n\n"
    "NÃO participa quando o objeto é de outra natureza, não coberta pelas capacidades. "
    "Em caso de objeto misto ou ambíguo, marque inconclusivo com precisão moderada."
)


def parse_termos(texto: str) -> list[str]:
    """Converte texto livre (uma por linha ou separadas por vírgula/;) em lista normalizada."""
    import re

    itens = re.split(r"[\n,;]+", texto or "")
    vistos, out = set(), []
    for item in itens:
        t = re.sub(r"\s+", " ", item).strip().lower()
        if len(t) >= 3 and t not in vistos:
            vistos.add(t)
            out.append(t)
    return out


class AgentConfig(models.Model):
    """Configuração/treinamento do agente. Linha única (singleton)."""
    nome = models.CharField(max_length=120, default=DEFAULT_NOME_AGENTE)
    nome_empresa = models.CharField(
        max_length=160, default=DEFAULT_NOME_EMPRESA,
        help_text="Nome da empresa que participa das licitações (usado nos prompts da IA).",
    )
    instrucoes = models.TextField(
        help_text="Instruções/persona do agente: como analisar editais.",
        default=DEFAULT_INSTRUCOES,
    )
    criterios_decisao = models.TextField(
        help_text="Critérios objetivos para PODE/NÃO participar.",
        default=DEFAULT_CRITERIOS,
    )
    termos_area = models.TextField(
        blank=True, default="",
        help_text=(
            "Palavras-chave da área de atuação (uma por linha). Usadas na triagem e no modo "
            "heurístico. Em branco = usa os títulos das capacidades cadastradas."
        ),
    )
    termos_fora = models.TextField(
        blank=True, default="",
        help_text="Palavras-chave que indicam edital FORA da área (uma por linha).",
    )
    limiar_precisao = models.IntegerField(
        default=70,
        help_text="Precisão mínima (0-100) para considerar a decisão confiável.",
    )
    modelo_triagem = models.CharField(max_length=60, blank=True)
    modelo_decisao = models.CharField(max_length=60, blank=True)

    # Integração OpenAI (configurável pelo sistema, não pelo .env)
    openai_api_key = models.CharField(max_length=255, blank=True, default="")

    atualizado_em = models.DateTimeField(auto_now=True)

    @property
    def openai_configurado(self) -> bool:
        return bool(self.openai_api_key)

    class Meta:
        verbose_name = "Configuração do Agente"

    def __str__(self):
        return self.nome

    @classmethod
    def load(cls) -> "AgentConfig":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class CompanyCapability(models.Model):
    """Capacidade/serviço que a empresa executa — base do RAG (treinamento)."""
    titulo = models.CharField(max_length=160)
    descricao = models.TextField(help_text="Descrição detalhada do serviço/capacidade.")
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["titulo"]
        verbose_name_plural = "Capacidades da empresa"

    def __str__(self):
        return self.titulo

    @property
    def texto_indexavel(self) -> str:
        return f"{self.titulo}\n{self.descricao}"


class AnaliseResultado(models.Model):
    edital = models.OneToOneField(
        "editais.Edital", related_name="analise", on_delete=models.CASCADE
    )
    decisao = models.CharField(max_length=20, choices=Decisao.choices)
    precisao = models.IntegerField(help_text="0-100")
    resumo_executivo = models.TextField(blank=True)
    pontos_relevantes = models.JSONField(default=list, blank=True)
    servicos_identificados = models.JSONField(default=list, blank=True)
    justificativa = models.TextField(blank=True)

    # Metadados de execução
    modo = models.CharField(max_length=20, default="real")  # real | heuristico
    modelo_triagem = models.CharField(max_length=60, blank=True)
    modelo_decisao = models.CharField(max_length=60, blank=True)
    capacidades_usadas = models.JSONField(default=list, blank=True)
    triagem_aprovada = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    # Feedback da diretoria (acurácia / melhoria contínua)
    feedback_correto = models.BooleanField(null=True, blank=True)  # None=não avaliado
    feedback_decisao_correta = models.CharField(
        max_length=20, choices=Decisao.choices, blank=True
    )
    feedback_comentario = models.TextField(blank=True)
    feedback_por = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="feedbacks",
    )
    feedback_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.edital.numero_controle_pncp}: {self.decisao} ({self.precisao})"
