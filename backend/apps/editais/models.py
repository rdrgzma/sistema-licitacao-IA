from django.db import models


class AnalysisStatus(models.TextChoices):
    PENDENTE = "pendente", "Pendente de análise"
    NA_FILA = "na_fila", "Na fila"
    ANALISANDO = "analisando", "Analisando"
    ANALISADO = "analisado", "Analisado"
    ERRO = "erro", "Erro na análise"


class DecisionStage(models.TextChoices):
    """Pipeline da diretoria (F4)."""
    PENDENTE = "pendente", "Pendente"
    VAMOS_PARTICIPAR = "vamos_participar", "Vamos participar"
    NAO_VAMOS = "nao_vamos", "Não vamos"
    GANHAMOS = "ganhamos", "Ganhamos"


# Estágios que permanecem visíveis mesmo após o prazo (processo em andamento/ganho).
STAGES_SEMPRE_VISIVEIS = [DecisionStage.VAMOS_PARTICIPAR, DecisionStage.GANHAMOS]


class Edital(models.Model):
    # Identidade PNCP
    numero_controle_pncp = models.CharField(max_length=80, unique=True, db_index=True)
    orgao_cnpj = models.CharField(max_length=14)
    ano_compra = models.IntegerField()
    sequencial_compra = models.IntegerField()

    # Conteúdo / negócio
    objeto = models.TextField()
    orgao_razao_social = models.CharField(max_length=255, blank=True)
    unidade_nome = models.CharField(max_length=255, blank=True)
    municipio = models.CharField(max_length=120, blank=True)
    uf = models.CharField(max_length=2, blank=True, db_index=True)
    codigo_ibge = models.CharField(max_length=10, blank=True)

    modalidade_id = models.IntegerField(null=True, blank=True)
    modalidade_nome = models.CharField(max_length=120, blank=True)
    situacao = models.CharField(max_length=120, blank=True)
    valor_estimado = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)

    # Datas
    data_publicacao = models.DateTimeField(null=True, blank=True, db_index=True)
    data_abertura_proposta = models.DateTimeField(null=True, blank=True)
    data_encerramento_proposta = models.DateTimeField(null=True, blank=True)

    link_origem = models.URLField(max_length=1000, blank=True)
    raw = models.JSONField(default=dict, blank=True)  # payload completo do PNCP

    # Estado interno
    status = models.CharField(
        max_length=20, choices=AnalysisStatus.choices,
        default=AnalysisStatus.PENDENTE, db_index=True,
    )
    decision_stage = models.CharField(
        max_length=20, choices=DecisionStage.choices,
        default=DecisionStage.PENDENTE, db_index=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-data_publicacao", "-created_at"]
        indexes = [models.Index(fields=["status", "uf"])]

    def __str__(self):
        return f"{self.numero_controle_pncp} — {self.objeto[:60]}"


class EditalArquivo(models.Model):
    edital = models.ForeignKey(Edital, related_name="arquivos", on_delete=models.CASCADE)
    sequencial_documento = models.IntegerField()
    titulo = models.CharField(max_length=300, blank=True)
    tipo_documento = models.CharField(max_length=120, blank=True)
    url_origem = models.URLField(max_length=1000)
    arquivo = models.FileField(upload_to="editais/%Y/%m/", null=True, blank=True)
    baixado = models.BooleanField(default=False)
    erro_download = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("edital", "sequencial_documento")
        ordering = ["sequencial_documento"]

    def __str__(self):
        return f"{self.titulo or self.url_origem}"


class IngestionRun(models.Model):
    """Auditoria de cada execução de ingestão."""
    data_inicial = models.DateField()
    data_final = models.DateField()
    iniciado_em = models.DateTimeField(auto_now_add=True)
    finalizado_em = models.DateTimeField(null=True, blank=True)
    encontrados = models.IntegerField(default=0)
    novos = models.IntegerField(default=0)
    atualizados = models.IntegerField(default=0)
    erros = models.IntegerField(default=0)
    detalhe_erros = models.JSONField(default=list, blank=True)
    sucesso = models.BooleanField(default=False)

    class Meta:
        ordering = ["-iniciado_em"]

    def __str__(self):
        return f"Ingestão {self.data_inicial}→{self.data_final} (+{self.novos} novos)"
