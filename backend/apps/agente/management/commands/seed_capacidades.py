from django.core.management.base import BaseCommand

from apps.agente.models import CompanyCapability
from apps.agente.rag import reindexar_capacidades

# Capacidades de EXEMPLO (empresa fictícia de facilities / serviços gerais).
# Substitua pelas capacidades reais da sua empresa na tela "Configuração do Agente"
# ou rode com --limpar para começar do zero.
CAPS = [
    ("Limpeza e conservação predial",
     "Serviços contínuos de limpeza, asseio e conservação de prédios públicos, escolas, "
     "unidades de saúde e repartições, com fornecimento de mão de obra e materiais."),
    ("Manutenção predial preventiva e corretiva",
     "Manutenção predial preventiva e corretiva: elétrica, hidráulica, pintura, alvenaria "
     "e pequenos reparos em edificações."),
    ("Portaria e recepção",
     "Serviços de portaria, recepção e controle de acesso em edifícios públicos."),
    ("Jardinagem e roçada",
     "Jardinagem, roçada e conservação de áreas verdes e jardins de prédios públicos."),
    ("Copeiragem",
     "Serviços de copeiragem e apoio administrativo em órgãos públicos."),
    ("Fornecimento de materiais de limpeza",
     "Fornecimento de materiais e produtos de limpeza e higiene."),
]


class Command(BaseCommand):
    help = "Cria capacidades de EXEMPLO da empresa e reindexa a base de conhecimento (RAG)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--limpar", action="store_true",
            help="Apaga todas as capacidades cadastradas (sem criar exemplos) e reindexa.",
        )
        parser.add_argument(
            "--se-vazio", action="store_true",
            help="Só cria os exemplos se ainda não houver nenhuma capacidade cadastrada.",
        )

    def handle(self, *args, **opts):
        if opts["limpar"]:
            CompanyCapability.objects.all().delete()
        elif opts["se_vazio"] and CompanyCapability.objects.exists():
            self.stdout.write("Capacidades já cadastradas; exemplos não criados.")
        else:
            for titulo, descricao in CAPS:
                CompanyCapability.objects.get_or_create(
                    titulo=titulo, defaults={"descricao": descricao}
                )
        n = reindexar_capacidades()
        self.stdout.write(self.style.SUCCESS(
            f"{CompanyCapability.objects.count()} capacidades; {n} indexadas."
        ))
