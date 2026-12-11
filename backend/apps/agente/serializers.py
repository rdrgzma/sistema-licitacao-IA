from rest_framework import serializers

from .models import AgentConfig, AnaliseResultado, CompanyCapability


class AgentConfigSerializer(serializers.ModelSerializer):
    # A chave nunca é devolvida; só pode ser gravada. Expomos apenas se está configurada.
    openai_api_key = serializers.CharField(
        write_only=True, required=False, allow_blank=True, style={"input_type": "password"}
    )
    openai_configurado = serializers.BooleanField(read_only=True)

    class Meta:
        model = AgentConfig
        fields = [
            "id", "nome", "nome_empresa", "instrucoes", "criterios_decisao", "termos_area",
            "termos_fora", "limiar_precisao",
            "modelo_triagem", "modelo_decisao", "openai_api_key", "openai_configurado",
            "atualizado_em",
        ]
        read_only_fields = ["id", "atualizado_em"]

    def update(self, instance, validated_data):
        # Só atualiza a chave se um valor não-vazio for enviado (evita apagar sem querer).
        key = validated_data.pop("openai_api_key", None)
        if key:
            instance.openai_api_key = key.strip()
        return super().update(instance, validated_data)


class CompanyCapabilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = CompanyCapability
        fields = ["id", "titulo", "descricao", "ativo", "criado_em", "atualizado_em"]
        read_only_fields = ["id", "criado_em", "atualizado_em"]


class AnaliseResultadoSerializer(serializers.ModelSerializer):
    feedback_por_nome = serializers.CharField(source="feedback_por.full_name", default=None, read_only=True)

    class Meta:
        model = AnaliseResultado
        fields = [
            "id", "decisao", "precisao", "resumo_executivo", "pontos_relevantes",
            "servicos_identificados", "justificativa", "modo", "modelo_triagem",
            "modelo_decisao", "capacidades_usadas", "triagem_aprovada", "criado_em",
            "feedback_correto", "feedback_decisao_correta", "feedback_comentario",
            "feedback_por_nome", "feedback_em",
        ]


class FeedbackSerializer(serializers.Serializer):
    correto = serializers.BooleanField()
    decisao_correta = serializers.ChoiceField(
        choices=["pode_participar", "nao_pode", "inconclusivo"], required=False, allow_blank=True
    )
    comentario = serializers.CharField(required=False, allow_blank=True)
