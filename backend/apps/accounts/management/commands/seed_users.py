import os
import secrets

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.accounts.models import Role

User = get_user_model()


class Command(BaseCommand):
    """Cria o usuário Administrador inicial.

    Usa as variáveis ADMIN_EMAIL, ADMIN_PASSWORD e ADMIN_NAME (do .env.docker).
    Se ADMIN_PASSWORD estiver vazia, gera uma senha aleatória forte e mostra UMA vez no log.
    Nunca sobrescreve a senha de um admin que já existe.
    Os demais usuários (Diretoria, Licitação) são criados pela tela "Usuários".
    """

    help = "Cria o usuário administrador inicial (a partir de ADMIN_EMAIL / ADMIN_PASSWORD)."

    def handle(self, *args, **options):
        email = (os.environ.get("ADMIN_EMAIL") or "admin@suaempresa.com.br").strip().lower()
        name = (os.environ.get("ADMIN_NAME") or "Administrador").strip()
        password = os.environ.get("ADMIN_PASSWORD") or ""

        if User.objects.filter(email=email).exists():
            self.stdout.write(f"Administrador {email} já existe; nada alterado.")
            return

        gerada = not password
        if gerada:
            password = secrets.token_urlsafe(14)

        User.objects.create_superuser(email=email, password=password, full_name=name, role=Role.ADMIN)
        self.stdout.write(self.style.SUCCESS(f"Administrador criado: {email}"))
        if gerada:
            self.stdout.write(self.style.WARNING(
                f"Senha gerada automaticamente (anote e troque no primeiro acesso): {password}"
            ))
