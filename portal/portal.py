"""Portal de Despesas fictício, só na máquina local, para o robô consultar.

Uso: python portal/portal.py [--porta 8765]
Só biblioteca padrão. Algumas consultas "caem" (503) de propósito: ver "quedas" em dados/portal.json.
"""
import argparse
import json
import re
from collections import Counter
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, urlsplit

RAIZ = Path(__file__).parent
ESTILO = (RAIZ / "estilo.css").read_bytes()
PAGINA = (RAIZ / "pagina.html").read_text(encoding="utf-8")


def pagina(numero="", conteudo=""):
    # O resultado chega em página nova: é o título da aba que avisa o leitor de tela.
    titulo = re.search(r"<h2[^>]*>(.*?)</h2>", conteudo)
    trocas = {"titulo": f"{titulo[1]} · " if titulo else "", "numero": escape(numero, quote=True), "conteudo": conteudo}
    return re.sub(r"\{\{(\w+)\}\}", lambda m: trocas[m[1]], PAGINA)


def ficha(numero, pedido):
    linhas = [("matricula", "Matrícula", pedido["matricula"]),
              ("funcionario", "Funcionário", pedido["funcionario"]),
              ("valor", "Valor do comprovante", pedido["valor"]),
              ("aprovacao", "Aprovação do gestor", pedido["aprovacao"])]
    campos = "".join(f'<div><dt>{rotulo}</dt><dd id="{id_}">{escape(valor)}</dd></div>'
                     for id_, rotulo, valor in linhas)
    return f'<h2 id="situacao">Pedido {escape(numero)} encontrado</h2><dl>{campos}</dl>'


def nao_encontrado(numero):
    return (f'<h2 id="situacao">Pedido {escape(numero)} não encontrado</h2>'
            "<p>Confira o número no e-mail de abertura do reembolso. Ele tem o formato REE-0000.</p>")


# Sem o id "situacao": para o robô, portal fora do ar é a tela que não chegou.
INDISPONIVEL = ("<h2>Portal fora do ar</h2>"
                "<p>O registro de despesas não respondeu. Pesquise de novo em alguns instantes.</p>")
INICIO = "<p>Pesquise um pedido para ver a matrícula, o valor do comprovante e a aprovação do gestor.</p>"


def criar_servidor(base, porta=8765):
    consultas, trava = Counter(), Lock()

    class Portal(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlsplit(self.path)
            if url.path == "/estilo.css":
                return self.responder(200, ESTILO, "text/css")
            if url.path == "/":
                return self.responder(200, pagina(conteudo=INICIO))
            if url.path != "/consulta":
                return self.responder(404, pagina(conteudo="<h2>Página não encontrada</h2>"
                                                           "<p>Pesquise um pedido no campo acima.</p>"))

            numero = parse_qs(url.query).get("numero", [""])[0].strip().upper()
            if not numero:
                return self.responder(200, pagina(conteudo="<h2>Digite o número do pedido</h2>"
                                                           "<p>Ele tem o formato REE-0000.</p>"))
            pedido = base.get(numero)
            if pedido is None:
                return self.responder(200, pagina(numero, nao_encontrado(numero)))
            with trava:
                consultas[numero] += 1
                caiu = consultas[numero] <= pedido["quedas"]
            if caiu:
                return self.responder(503, pagina(numero, INDISPONIVEL))
            self.responder(200, pagina(numero, ficha(numero, pedido)))

        def responder(self, status, corpo, tipo="text/html"):
            corpo = corpo if isinstance(corpo, bytes) else corpo.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", f"{tipo}; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def log_message(self, formato, *valores):
            if self.server.falante:
                super().log_message(formato, *valores)

    servidor = ThreadingHTTPServer(("127.0.0.1", porta), Portal)
    servidor.falante = False
    return servidor


if __name__ == "__main__":
    opcoes = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcoes.add_argument("--porta", type=int, default=8765)
    args = opcoes.parse_args()
    dados = json.loads((RAIZ.parent / "dados" / "portal.json").read_text(encoding="utf-8"))
    servidor = criar_servidor(dados, args.porta)
    servidor.falante = True
    print(f"Portal em http://localhost:{args.porta} com {len(dados)} pedidos. Ctrl+C encerra.", flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
