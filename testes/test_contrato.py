"""Planilha, portal e regra juntos, com a mesma sequência que os fluxos do UiPath seguem.

Isto prova o contrato entre as peças. Não prova o robô: ele só é provado rodando no UiPath.
"""
import re
from html import unescape
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import urlopen

import pytest
from openpyxl import load_workbook

import gerador
from portal import criar_servidor

TENTATIVAS = 3  # 1 + o "Max # of retries" = 2 da fila


@pytest.fixture
def portal():
    servidor = criar_servidor(gerador.montar()[1], porta=0)
    Thread(target=servidor.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
    yield f"http://127.0.0.1:{servidor.server_port}"
    servidor.shutdown()
    servidor.server_close()


def abrir(url):
    """O navegador mostra a página mesmo com erro 503, então o corpo é o que importa."""
    try:
        with urlopen(url, timeout=5) as resposta:
            return resposta.status, resposta.read().decode()
    except HTTPError as erro:
        return erro.code, erro.read().decode()


def texto(pagina, id_):
    achado = re.search(rf'id="{id_}">([^<]*)<', pagina)
    if not achado:
        raise LookupError(id_)  # no UiPath: elemento não encontrado
    return unescape(achado[1])


def processar(regra, portal, numero, matricula, valor):
    """Uma transação, como o Process.xaml."""
    codigo = regra("validar", numero, matricula, valor)
    if codigo:
        return codigo
    pagina = abrir(f"{portal}/consulta?numero={quote(numero)}")[1]
    achou = regra("encontrado", texto(pagina, "situacao"), numero)
    if achou == "nao":
        return "NAO_ENCONTRADO"
    if achou != "sim":
        raise LookupError(achou)
    codigo = regra("conferir", matricula, valor, *(texto(pagina, i) for i in ("matricula", "valor", "aprovacao")))
    if codigo.startswith("ERRO_DE_SISTEMA"):
        raise LookupError(codigo)
    return codigo


def rodar(regra, portal, planilha):
    """Dispatcher + fila com nova tentativa + Performer. Devolve [(número, desfecho, tentativas)]."""
    vistos, saida = set(), []
    linhas = list(load_workbook(planilha)["Pedidos"].iter_rows(min_row=2, values_only=True))
    for linha in linhas:
        numero, matricula, _, valor = ("" if c is None else str(c) for c in linha)
        if not numero.strip():
            saida.append((None, "SEM_NUMERO", 0))
        elif numero in vistos:
            saida.append((numero, "DUPLICADO", 0))
        else:
            vistos.add(numero)
            for tentativa in range(1, TENTATIVAS + 1):
                try:
                    desfecho = processar(regra, portal, numero, matricula, valor)
                    break
                except (LookupError, URLError):
                    desfecho = "ERRO_DE_SISTEMA"
            saida.append((numero, desfecho, tentativa))
    return saida


def test_cada_linha_da_planilha_termina_no_desfecho_esperado(regra, portal, tmp_path):
    casos = gerador.gravar(tmp_path)
    saida = rodar(regra, portal, tmp_path / "pedidos.xlsx")
    print()
    for numero, desfecho, tentativas in saida:
        print(f"  {numero or '(vazio)':<10} {desfecho:<22} tentativas: {tentativas}")
    assert [(n, d) for n, d, _ in saida] == [(linha[0], esperado) for linha, _, esperado in casos]
    tentativas = {n: t for n, d, t in saida if t}
    assert tentativas["REE-1009"] == 2, "caiu uma vez e se recuperou"
    assert tentativas["REE-1010"] == TENTATIVAS, "esgotou as tentativas"
    assert all(t == 1 for n, t in tentativas.items() if n not in ("REE-1009", "REE-1010")), "erro de negócio não repete"


def test_portal_desligado_e_erro_de_sistema(regra, tmp_path):
    servidor = criar_servidor({}, porta=0)
    porta = servidor.server_port
    servidor.server_close()
    with pytest.raises(URLError):
        processar(regra, f"http://127.0.0.1:{porta}", "REE-1001", "F-201", "148.9")


def test_portal_responde_o_que_a_tela_promete(portal):
    assert abrir(portal + "/")[0] == 200
    assert abrir(portal + "/nada")[0] == 404
    assert "Digite o número" in abrir(portal + "/consulta?numero=")[1]
    status, corpo = abrir(portal + "/consulta?numero=REE-1010")
    assert status == 503 and 'id="situacao"' not in corpo


def test_seletores_do_robo_existem_no_portal(portal):
    fluxo = Path(__file__).parent.parent / "uipath/ReembolsoPerformer/Portal/ConsultarPortal.xaml"
    xaml = fluxo.read_text(encoding="utf-8-sig")
    alvos = set(re.findall(r"webctrl id='(\w+)' tag='(\w+)'", xaml))
    corpo = abrir(portal + "/consulta?numero=REE-1001")[1]
    assert len(alvos) == 6 and "TODO" not in xaml
    for id_, tag in alvos:
        assert re.search(rf'<{tag}\b[^>]*\bid="{id_}"', corpo, re.I), (id_, tag)
    assert re.search(r"<title>[^<]*Portal de Despesas</title>", corpo)


def test_dispatcher_reconhece_repetido_pelo_codigo():
    """O texto do erro muda com o idioma do Windows ("Duplicate Reference" / "Referência Duplicada"); o código não."""
    fluxo = (Path(__file__).parent.parent / "uipath/ReembolsoDispatcher/Main.xaml").read_text(encoding="utf-8-sig")
    assert re.findall(r'exception\.Message\.IndexOf\("([^"]+)"', unescape(fluxo)) == ["Error code: 1016"]


def test_numero_digitado_nao_vira_html(portal):
    corpo = abrir(portal + "/consulta?numero=" + quote('"><script>alert(1)</script>'))[1]
    assert "<script" not in corpo.lower()


def test_gerador_repete_com_a_mesma_semente():
    assert gerador.montar(30, 7) == gerador.montar(30, 7)
    assert gerador.montar(30, 7) != gerador.montar(30, 8)
    assert len(gerador.montar(30)[0]) == len(gerador.CASOS) + 30
