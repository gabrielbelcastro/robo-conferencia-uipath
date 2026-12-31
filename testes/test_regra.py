"""A regra C# que o robô usa, testada sem o UiPath."""
import pytest


@pytest.mark.parametrize("valor", ["1234.5", "1234.50", "1234,50", "1.234,50", "R$ 1.234,50", " R$\u00a01.234,50 "])
def test_formatos_do_mesmo_valor_batem(regra, valor):
    assert regra("validar", "REE-1001", "F-1", valor) == ""
    assert regra("conferir", "F-1", valor, "F-1", "R$ 1.234,50", "Aprovado") == "CONFERIDO"


@pytest.mark.parametrize("valor", ["", "a confirmar", "1.234", "1,234.50", "12,5", "0", "-10,00", "1.23,45", "1e3"])
def test_valor_ambiguo_ou_nao_positivo_e_recusado(regra, valor):
    assert regra("validar", "REE-1001", "F-1", valor) == "VALOR_INVALIDO"


@pytest.mark.parametrize("numero", ["", "1001", "ree-1001", "REE-10X1", "REE-10011", "REE-1001; REE-1002"])
def test_numero_fora_do_formato(regra, numero):
    assert regra("validar", numero, "F-1", "10,00") == "NUMERO_INVALIDO"


def test_matricula_vazia(regra):
    assert regra("validar", "REE-1001", "  ", "10,00") == "MATRICULA_VAZIA"


@pytest.mark.parametrize("portal, esperado", [
    (("f-1 ", "R$ 10,00", "Aprovado"), "CONFERIDO"),
    (("F-2", "R$ 10,00", "Aprovado"), "MATRICULA_DIVERGENTE"),
    (("F-1", "R$ 10,01", "Aprovado"), "VALOR_DIVERGENTE"),
    (("F-1", "R$ 10,00", "Recusado"), "NAO_APROVADO"),
    (("F-1", "R$ 10,00", "Pendente"), "NAO_APROVADO"),
    (("F-2", "R$ 99,00", "Recusado"), "MATRICULA_DIVERGENTE"),
])
def test_comparacao_com_o_portal(regra, portal, esperado):
    assert regra("conferir", "F-1", "10,00", *portal) == esperado


@pytest.mark.parametrize("portal", [("F-1", "", "Aprovado"), ("F-1", "R$ --", "Aprovado"), ("F-1", "R$ 10,00", "Em análise")])
def test_tela_ilegivel_e_erro_de_sistema_e_nao_do_pedido(regra, portal):
    assert regra("conferir", "F-1", "10,00", *portal).startswith("ERRO_DE_SISTEMA")


def test_situacao_da_tela(regra):
    assert regra("encontrado", "Pedido REE-1001 encontrado", "REE-1001") == "sim"
    assert regra("encontrado", "Pedido REE-1001 não encontrado", "REE-1001") == "nao"


@pytest.mark.parametrize("tela", ["Pedido REE-1000 encontrado", "", "Portal fora do ar"])
def test_tela_de_outro_pedido_nunca_e_aceita(regra, tela):
    assert regra("encontrado", tela, "REE-1001").startswith("ERRO_DE_SISTEMA")


def test_linha_do_resultado(regra):
    assert regra("csv", "REE-1001", "CONFERIDO") == "2026-01-02 03:04:05;REE-1001;CONFERIDO;Planilha e portal batem"
    assert ";'=1+1;" in regra("csv", "=1+1", "NUMERO_INVALIDO")
    assert ';"a;b""c";' in regra("csv", 'a;b"c', "NUMERO_INVALIDO")
