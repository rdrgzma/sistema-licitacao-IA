from django.core.management.base import BaseCommand

from apps.editais.models import Edital
from apps.editais.pncp import PncpClient
from apps.editais.services import _baixar_arquivos


class Command(BaseCommand):
    help = "Baixa os PDFs dos editais do PNCP (backfill para editais sem arquivos)."

    def add_arguments(self, parser):
        parser.add_argument("--limite", type=int, default=50, help="Máximo de editais a processar")
        parser.add_argument("--uf", type=str, help="Filtrar por UF (ex: SP)")
        parser.add_argument("--todos", action="store_true", help="Reprocessa mesmo os que já têm arquivos")

    def handle(self, *args, **opts):
        qs = Edital.objects.all().order_by("-data_publicacao")
        if opts["uf"]:
            qs = qs.filter(uf=opts["uf"].upper())
        if not opts["todos"]:
            qs = qs.filter(arquivos__isnull=True)
        qs = qs.distinct()[: opts["limite"]]

        total = qs.count()
        self.stdout.write(f"Baixando PDFs de {total} editais...")
        ok = 0
        with PncpClient() as client:
            for e in qs:
                try:
                    _baixar_arquivos(client, e)
                    n = e.arquivos.filter(baixado=True).count()
                    ok += 1
                    if ok % 10 == 0:
                        self.stdout.write(f"  {ok}/{total}...")
                except Exception as ex:  # noqa: BLE001
                    self.stderr.write(f"  erro no edital {e.id}: {ex}")
        baixados = sum(e.arquivos.filter(baixado=True).count() for e in qs)
        self.stdout.write(self.style.SUCCESS(
            f"Concluído: {ok}/{total} editais processados, {baixados} arquivos baixados."
        ))
