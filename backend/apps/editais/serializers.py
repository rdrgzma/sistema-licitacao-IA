from rest_framework import serializers

from .models import Edital, EditalArquivo, IngestionRun


class EditalArquivoSerializer(serializers.ModelSerializer):
    class Meta:
        model = EditalArquivo
        fields = [
            "id", "sequencial_documento", "titulo", "tipo_documento",
            "url_origem", "arquivo", "baixado", "erro_download",
        ]


class EditalListSerializer(serializers.ModelSerializer):
    decisao = serializers.CharField(source="analise.decisao", default=None, read_only=True)
    precisao = serializers.IntegerField(source="analise.precisao", default=None, read_only=True)

    class Meta:
        model = Edital
        fields = [
            "id", "numero_controle_pncp", "objeto", "orgao_razao_social",
            "municipio", "uf", "modalidade_nome", "valor_estimado",
            "data_publicacao", "data_encerramento_proposta",
            "status", "decision_stage", "decisao", "precisao",
        ]


class EditalDetailSerializer(serializers.ModelSerializer):
    arquivos = EditalArquivoSerializer(many=True, read_only=True)
    analise = serializers.SerializerMethodField()

    class Meta:
        model = Edital
        fields = [
            "id", "numero_controle_pncp", "orgao_cnpj", "ano_compra",
            "sequencial_compra", "objeto", "orgao_razao_social", "unidade_nome",
            "municipio", "uf", "codigo_ibge", "modalidade_id", "modalidade_nome",
            "situacao", "valor_estimado", "data_publicacao",
            "data_abertura_proposta", "data_encerramento_proposta",
            "link_origem", "status", "decision_stage", "arquivos", "analise",
            "created_at", "updated_at",
        ]

    def get_analise(self, obj):
        analise = getattr(obj, "analise", None)
        if analise is None:
            return None
        from apps.agente.serializers import AnaliseResultadoSerializer
        return AnaliseResultadoSerializer(analise).data


class IngestionRunSerializer(serializers.ModelSerializer):
    class Meta:
        model = IngestionRun
        fields = [
            "id", "data_inicial", "data_final", "iniciado_em", "finalizado_em",
            "encontrados", "novos", "atualizados", "erros", "sucesso",
        ]


class IngestaoRequestSerializer(serializers.Serializer):
    data_inicial = serializers.DateField()
    data_final = serializers.DateField()

    def validate(self, attrs):
        if attrs["data_final"] < attrs["data_inicial"]:
            raise serializers.ValidationError("data_final não pode ser anterior a data_inicial.")
        return attrs
