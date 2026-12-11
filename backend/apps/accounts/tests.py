import io
import os
from unittest import mock

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Role, User


class SeedUsersTests(TestCase):
    def test_cria_admin_pelo_env(self):
        env = {"ADMIN_EMAIL": "Dono@Empresa.dev", "ADMIN_PASSWORD": "SenhaForte#123", "ADMIN_NAME": "Dono"}
        with mock.patch.dict(os.environ, env):
            call_command("seed_users", stdout=io.StringIO())
        u = User.objects.get(email="dono@empresa.dev")
        self.assertEqual(u.role, Role.ADMIN)
        self.assertTrue(u.check_password("SenhaForte#123"))

    def test_gera_senha_aleatoria_e_nao_sobrescreve(self):
        env = {"ADMIN_EMAIL": "a@empresa.dev", "ADMIN_PASSWORD": ""}
        with mock.patch.dict(os.environ, env):
            out = io.StringIO()
            call_command("seed_users", stdout=out)
            self.assertIn("Senha gerada", out.getvalue())
            u = User.objects.get(email="a@empresa.dev")
            u.set_password("OutraSenha#456")
            u.save()
            call_command("seed_users", stdout=io.StringIO())
        u.refresh_from_db()
        self.assertTrue(u.check_password("OutraSenha#456"))


class LoginTests(TestCase):
    def setUp(self):
        cache.clear()
        User.objects.create_user("x@empresa.dev", "SenhaForte#123", full_name="X")

    def test_login_ok_e_limite_de_tentativas(self):
        c = APIClient()
        r = c.post("/api/auth/login/", {"email": "x@empresa.dev", "password": "SenhaForte#123"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertIn("access", r.json())
        codes = [
            c.post("/api/auth/login/", {"email": "x@empresa.dev", "password": "errada"}, format="json").status_code
            for _ in range(12)
        ]
        self.assertIn(429, codes)
