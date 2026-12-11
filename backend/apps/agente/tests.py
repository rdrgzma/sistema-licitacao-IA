from unittest import mock

from django.test import TestCase, override_settings

from apps.editais.models import Edital

from .analyzer import _analisar_heuristico, _termos_area
from .models import AgentConfig, CompanyCapability, Decisao, parse_termos


def _edital(objeto: str, n: int = 1) -> Edital:
    return Edital.objects.create(
        numero_controle_pncp=f"00000000000100-1-{n:06d}/2026",
        orgao_cnpj="00000000000100", ano_compra=2026, sequencial_compra=n,
        objeto=objeto, municipio="Cidade", uf="SP",
    )


class ParseTermosTests(TestCase):
    def test_linhas_virgulas_e_duplicados(self):
        self.assertEqual(
            parse_termos("Limpeza Predial\nportaria, PORTARIA; ab\n  manutenção   predial "),
            ["limpeza predial", "portaria", "manutenção predial"],
        )


class ConfigPadraoTests(TestCase):
    def test_config_padrao_e_neutra(self):
        cfg = AgentConfig.load()
        self.assertEqual(cfg.nome_empresa, "Sua Empresa")
        self.assertFalse(cfg.openai_configurado)


class HeuristicaTests(TestCase):
    def setUp(self):
        self.cfg = AgentConfig.load()
        CompanyCapability.objects.create(titulo="Limpeza predial", descricao="x")
        CompanyCapability.objects.create(titulo="Portaria / Recepção", descricao="y")

    def test_termos_vem_das_capacidades_quando_config_vazia(self):
        self.assertEqual(_termos_area(self.cfg), ["limpeza predial", "portaria", "recepção"])

    def test_termos_da_config_tem_prioridade(self):
        self.cfg.termos_area = "jardinagem"
        self.assertEqual(_termos_area(self.cfg), ["jardinagem"])

    def test_decisoes(self):
        self.cfg.termos_fora = "medicamento"
        pode, _ = _analisar_heuristico(_edital("Contratação de limpeza predial", 1), "", [], self.cfg)
        nao, _ = _analisar_heuristico(_edital("Aquisição de medicamento", 2), "", [], self.cfg)
        misto, _ = _analisar_heuristico(
            _edital("Limpeza predial e fornecimento de medicamento", 3), "", [], self.cfg
        )
        nada, _ = _analisar_heuristico(_edital("Pavimentação asfáltica", 4), "", [], self.cfg)
        self.assertEqual(pode.decisao, Decisao.PODE)
        self.assertEqual(nao.decisao, Decisao.NAO)
        self.assertEqual(misto.decisao, Decisao.INCONCLUSIVO)
        self.assertEqual(nada.decisao, Decisao.NAO)


@override_settings(CELERY_TASK_ALWAYS_EAGER=True)
class ConfigApiTests(TestCase):
    def setUp(self):
        from apps.accounts.models import Role, User

        self.admin = User.objects.create_user("adm@teste.dev", "SenhaForte#123", full_name="A", role=Role.ADMIN)
        self.lic = User.objects.create_user("lic@teste.dev", "SenhaForte#123", full_name="L")

    def test_chave_openai_nunca_e_devolvida(self):
        from rest_framework.test import APIClient

        c = APIClient()
        c.force_authenticate(self.admin)
        r = c.put("/api/agente/config/", {"openai_api_key": "sk-teste", "nome_empresa": "ACME"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("openai_api_key", r.json())
        self.assertTrue(r.json()["openai_configurado"])
        self.assertEqual(r.json()["nome_empresa"], "ACME")

    def test_perfil_licitacao_nao_altera_config_nem_capacidades(self):
        from rest_framework.test import APIClient

        c = APIClient()
        c.force_authenticate(self.lic)
        self.assertEqual(c.put("/api/agente/config/", {"nome_empresa": "X"}, format="json").status_code, 403)
        self.assertEqual(c.get("/api/agente/capacidades/").status_code, 403)
        self.assertEqual(c.get("/api/users/").status_code, 403)

    def test_capacidades_crud_reindexa(self):
        from rest_framework.test import APIClient

        c = APIClient()
        c.force_authenticate(self.admin)
        with mock.patch("apps.agente.views.reindexar_capacidades", return_value=1) as m:
            r = c.post("/api/agente/capacidades/", {"titulo": "Copeiragem", "descricao": "z"}, format="json")
        self.assertEqual(r.status_code, 201)
        m.assert_called_once()
