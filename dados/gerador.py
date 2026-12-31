"""Gera a planilha de pedidos (entrada do robô) e a base do portal fictício.

Uso: python dados/gerador.py [--extras 50] [--semente 1]
Todos os nomes, matrículas e valores são inventados.
"""
import argparse
import json
import random
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

PASTA = Path(__file__).parent
NOMES = ["Lia Moura", "Caio Prates", "Nina Farias", "Otto Reis", "Ivo Salles", "Bia Torres"]
SEMPRE = 999

# (linha da planilha, registro do portal ou None, desfecho esperado)
# planilha: número, matrícula, funcionário, valor
# portal: matrícula, valor em texto, aprovação, quantas consultas caem antes de responder
CASOS = [
    (("REE-1001", "F-201", "Lia Moura", 148.9), ("F-201", "R$ 148,90", "Aprovado", 0), "CONFERIDO"),
    (("REE-1002", "F-202", "Caio Prates", "1.280,00"), ("F-202", "R$ 1.280,00", "Aprovado", 0), "CONFERIDO"),
    (("REE-1003", " f-203 ", "Nina Farias", 72), ("F-203", "R$ 72,00", "Aprovado", 0), "CONFERIDO"),
    (("REE-1004", "F-204", "Otto Reis", 315.4), ("F-204", "R$ 315,41", "Aprovado", 0), "VALOR_DIVERGENTE"),
    (("REE-1005", "F-205", "Ivo Salles", 96.5), ("F-250", "R$ 96,50", "Aprovado", 0), "MATRICULA_DIVERGENTE"),
    (("REE-1006", "F-206", "Bia Torres", 540), ("F-206", "R$ 540,00", "Recusado", 0), "NAO_APROVADO"),
    (("REE-1007", "F-201", "Lia Moura", 61.3), None, "NAO_ENCONTRADO"),
    (("REE-1008", "F-202", "Caio Prates", "1.234"), ("F-202", "R$ 1.234,00", "Aprovado", 0), "VALOR_INVALIDO"),
    (("REE-1009", "F-203", "Nina Farias", 210), ("F-203", "R$ 210,00", "Aprovado", 1), "CONFERIDO"),
    (("REE-1010", "F-204", "Otto Reis", 88), ("F-204", "R$ 88,00", "Aprovado", SEMPRE), "ERRO_DE_SISTEMA"),
    (("REE-10X1", "F-205", "Ivo Salles", 45), None, "NUMERO_INVALIDO"),
    (("REE-1012", None, "Bia Torres", 133.7), ("F-206", "R$ 133,70", "Aprovado", 0), "MATRICULA_VAZIA"),
    (("REE-1001", "F-201", "Lia Moura", 148.9), None, "DUPLICADO"),
    ((None, "F-203", "Nina Farias", 19.9), None, "SEM_NUMERO"),
]


def em_reais(valor):
    return "R$ " + f"{valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def montar(extras=0, semente=1):
    """Devolve (casos, base do portal). Os extras são pedidos corretos, para dar volume."""
    sorteio = random.Random(semente)
    casos = list(CASOS)
    for i in range(extras):
        valor = sorteio.randint(1000, 250000) / 100
        pessoa = sorteio.randrange(len(NOMES))
        matricula = f"F-{201 + pessoa}"
        casos.append(((f"REE-{2000 + i}", matricula, NOMES[pessoa], valor),
                      (matricula, em_reais(valor), "Aprovado", 0), "CONFERIDO"))
    base = {linha[0]: dict(zip(("matricula", "valor", "aprovacao", "quedas"), portal), funcionario=linha[2])
            for linha, portal, _ in casos if portal}
    return casos, base


def gravar(pasta, extras=0, semente=1):
    casos, base = montar(extras, semente)
    livro = Workbook()
    aba = livro.active
    aba.title = "Pedidos"
    aba.append(["Numero", "Matricula", "Funcionario", "Valor"])
    for linha, _, _ in casos:
        aba.append(linha)
    for celula in aba[1]:
        celula.font = Font(bold=True)
    for coluna, largura in zip("ABCD", (12, 12, 18, 12)):
        aba.column_dimensions[coluna].width = largura
    aba.freeze_panes = "A2"
    pasta = Path(pasta)
    livro.save(pasta / "pedidos.xlsx")
    (pasta / "portal.json").write_text(json.dumps(base, ensure_ascii=False, indent=2), encoding="utf-8")
    return casos


if __name__ == "__main__":
    opcoes = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcoes.add_argument("--extras", type=int, default=0, choices=range(0, 8001), metavar="0-8000")
    opcoes.add_argument("--semente", type=int, default=1)
    args = opcoes.parse_args()
    casos = gravar(PASTA, args.extras, args.semente)
    print(f"{len(casos)} linhas em {PASTA / 'pedidos.xlsx'}")
    for linha, _, esperado in casos[:len(CASOS)]:
        print(f"  {linha[0] or '(vazio)':<10} {esperado}")
