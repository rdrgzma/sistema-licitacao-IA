from datetime import datetime

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.editais.services import ingerir_periodo


class Command(BaseCommand):
    help = "Ingere editais do PNCP para um intervalo (síncrono). Padrão: hoje."

    def add_arguments(self, parser):
        parser.add_argument("--inicio", type=str, help="YYYY-MM-DD")
        parser.add_argument("--fim", type=str, help="YYYY-MM-DD")
        parser.add_argument("--modalidades", type=str, help="ex: 6,4")
        parser.add_argument("--sem-pdf", action="store_true", help="não baixar PDFs")

    def handle(self, *args, **opts):
        hoje = timezone.localdate()
        try:
            inicio = datetime.strptime(opts["inicio"], "%Y-%m-%d").date() if opts["inicio"] else hoje
            fim = datetime.strptime(opts["fim"], "%Y-%m-%d").date() if opts["fim"] else inicio
        except ValueError as e:
            raise CommandError(f"Data inválida: {e}")

        modalidades = None
        if opts["modalidades"]:
            modalidades = [int(x) for x in opts["modalidades"].split(",")]

        self.stdout.write(f"Ingerindo {inicio} → {fim} ...")
        run = ingerir_periodo(inicio, fim, modalidades=modalidades, baixar_pdfs=not opts["sem_pdf"])
        self.stdout.write(self.style.SUCCESS(
            f"OK: {run.encontrados} encontrados, {run.novos} novos, "
            f"{run.atualizados} atualizados, {run.erros} erros."
        ))
