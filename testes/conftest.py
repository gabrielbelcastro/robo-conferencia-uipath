import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).parent.parent
sys.path[:0] = [str(RAIZ / "portal"), str(RAIZ / "dados")]
CSC = Path("C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe")


@pytest.fixture(scope="session")
def regra(tmp_path_factory):
    """Compila o RegraConferencia.cs do projeto UiPath e devolve uma função que o chama."""
    if not CSC.exists():
        pytest.skip("precisa do csc.exe do .NET Framework (Windows)")
    exe = tmp_path_factory.mktemp("regra") / "ponte.exe"
    fontes = [RAIZ / "testes" / "Ponte.cs", RAIZ / "uipath" / "ReembolsoPerformer" / "RegraConferencia.cs"]
    saida = subprocess.run([str(CSC), "/nologo", "/warnaserror", "/codepage:65001", f"/out:{exe}", *map(str, fontes)],
                           capture_output=True, text=True, errors="replace")
    assert saida.returncode == 0, saida.stdout
    with subprocess.Popen([str(exe)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, encoding="utf-8") as processo:
        def chamar(*campos):
            processo.stdin.write("\t".join(campos) + "\n")
            processo.stdin.flush()
            return processo.stdout.readline().rstrip("\n")
        yield chamar
        processo.stdin.close()
