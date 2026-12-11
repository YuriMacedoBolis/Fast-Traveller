from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from viagens.models import AtracaoViagem, Categoria, Viagem

Usuario = get_user_model()


class ViagemWebTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(
            username="ana", email="ana@teste.com", password="senha12345"
        )
        self.outro = Usuario.objects.create_user(
            username="bob", email="bob@teste.com", password="senha12345"
        )
        self.categoria = Categoria.objects.create(
            nome="Museu",
            slug="museu",
            geoapify_categories="entertainment.museum",
            custo_medio=Decimal("30.00"),
            tempo_medio_horas=Decimal("2.50"),
        )
        self.viagem = Viagem.objects.create(
            usuario=self.usuario,
            destino="Salvador",
            duracao_dias=4,
            orcamento_total=Decimal("2000.00"),
            data_inicio=date.today() + timedelta(days=15),
        )
        self.client.login(username="ana", password="senha12345")

    def test_lista_exige_login(self):
        self.client.logout()
        resposta = self.client.get(reverse("viagens:lista"))
        self.assertEqual(resposta.status_code, 302)

    def test_lista_mostra_apenas_viagens_do_usuario(self):
        Viagem.objects.create(
            usuario=self.outro,
            destino="Recife",
            duracao_dias=3,
            orcamento_total=Decimal("900.00"),
            data_inicio=date.today() + timedelta(days=20),
        )
        resposta = self.client.get(reverse("viagens:lista"))
        self.assertContains(resposta, "Salvador")
        self.assertNotContains(resposta, "Recife")

    def test_busca_filtra_por_destino(self):
        resposta = self.client.get(reverse("viagens:lista"), {"destino": "sal"})
        self.assertContains(resposta, "Salvador")

        resposta = self.client.get(reverse("viagens:lista"), {"destino": "tokyo"})
        self.assertNotContains(resposta, "Salvador")

    def test_detalhe_de_outro_usuario_retorna_404(self):
        self.client.logout()
        self.client.login(username="bob", password="senha12345")
        resposta = self.client.get(reverse("viagens:detalhe", args=[self.viagem.pk]))
        self.assertEqual(resposta.status_code, 404)

    @patch("viagens.services.sugestoes.buscar_lugares")
    @patch("viagens.services.sugestoes.geocodificar")
    def test_detalhe_mostra_sugestoes_da_api(self, geo, lugares):
        geo.return_value = {"lat": -12.97, "lon": -38.50}
        lugares.return_value = [
            {
                "nome": "Museu de Arte da Bahia",
                "endereco": "Salvador",
                "categorias": ["entertainment.museum"],
                "api_external_id": "abc123",
                "distancia": 500,
            }
        ]
        resposta = self.client.get(reverse("viagens:detalhe", args=[self.viagem.pk]))
        self.assertContains(resposta, "Museu de Arte da Bahia")

    @patch("viagens.services.sugestoes.geocodificar")
    def test_detalhe_usa_fallback_quando_api_falha(self, geo):
        from viagens.services.geoapify import ErroServicoExterno

        geo.side_effect = ErroServicoExterno("A busca demorou demais para responder.")
        resposta = self.client.get(reverse("viagens:detalhe", args=[self.viagem.pk]))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "demorou demais")

    def test_adicionar_e_remover_atracao(self):
        url = reverse("viagens:adicionar_atracao", args=[self.viagem.pk])
        self.client.post(
            url,
            {
                "nome": "Elevador Lacerda",
                "endereco": "Centro",
                "categoria": "museu",
                "custo_estimado": "30.00",
                "tempo_estimado_horas": "1.00",
                "api_external_id": "xyz",
            },
        )
        self.assertEqual(self.viagem.atracoes.count(), 1)

        atracao = self.viagem.atracoes.first()
        self.client.post(
            reverse("viagens:remover_atracao", args=[self.viagem.pk, atracao.pk])
        )
        self.assertEqual(self.viagem.atracoes.count(), 0)

    def test_relatorio_calcula_saldo(self):
        AtracaoViagem.objects.create(
            viagem=self.viagem,
            categoria=self.categoria,
            nome="Museu X",
            custo_estimado=Decimal("500.00"),
            tempo_estimado_horas=Decimal("2.00"),
        )
        resposta = self.client.get(reverse("viagens:relatorio", args=[self.viagem.pk]))
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.context["dados"]["saldo_restante"], Decimal("1500.00"))

    def test_relatorio_csv_tem_cabecalho_e_linhas(self):
        AtracaoViagem.objects.create(
            viagem=self.viagem,
            categoria=self.categoria,
            nome="Museu X",
            custo_estimado=Decimal("500.00"),
            tempo_estimado_horas=Decimal("2.00"),
        )
        resposta = self.client.get(
            reverse("viagens:relatorio_csv", args=[self.viagem.pk])
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertIn("text/csv", resposta["Content-Type"])
        conteudo = resposta.content.decode("utf-8")
        self.assertIn("Atracao;Categoria", conteudo)
        self.assertIn("Museu X", conteudo)

    def test_criar_viagem_com_data_passada_falha(self):
        resposta = self.client.post(
            reverse("viagens:nova"),
            {
                "destino": "Curitiba",
                "data_inicio": (date.today() - timedelta(days=5)).isoformat(),
                "duracao_dias": 3,
                "orcamento_total": "1000.00",
            },
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(Viagem.objects.filter(destino="Curitiba").exists())

    def test_excluir_viagem(self):
        self.client.post(reverse("viagens:excluir", args=[self.viagem.pk]))
        self.assertFalse(Viagem.objects.filter(pk=self.viagem.pk).exists())

    @patch("viagens.services.sugestoes.geocodificar")
    def test_detalhe_com_destino_nao_encontrado_nao_quebra(self, geo):
        from viagens.services.geoapify import DestinoNaoEncontrado

        geo.side_effect = DestinoNaoEncontrado("Não encontramos esse destino.")
        resposta = self.client.get(reverse("viagens:detalhe", args=[self.viagem.pk]))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "encontramos esse destino")

    @patch("viagens.services.sugestoes.buscar_lugares")
    @patch("viagens.services.sugestoes.geocodificar")
    def test_adicionar_atracao_usando_os_valores_do_formulario(self, geo, lugares):
        import re

        geo.return_value = {"lat": -12.97, "lon": -38.50}
        lugares.return_value = [
            {
                "nome": "Museu de Arte da Bahia",
                "endereco": "Salvador",
                "categorias": ["entertainment.museum"],
                "api_external_id": "abc123",
                "distancia": 500,
            }
        ]
        pagina = self.client.get(
            reverse("viagens:detalhe", args=[self.viagem.pk])
        ).content.decode("utf-8")

        campos = dict(
            re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)"', pagina)
        )
        self.assertIn("custo_estimado", campos)

        self.client.post(
            reverse("viagens:adicionar_atracao", args=[self.viagem.pk]), campos
        )

        atracao = self.viagem.atracoes.first()
        self.assertIsNotNone(atracao)
        self.assertEqual(atracao.nome, "Museu de Arte da Bahia")
        self.assertEqual(atracao.custo_estimado, Decimal("30.00"))
