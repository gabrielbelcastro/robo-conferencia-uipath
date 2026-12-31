"""Confere os projetos UiPath por fora do Studio: XML, ligações entre arquivos e expressões VB.

Não substitui abrir no Studio. As propriedades das atividades e os alvos de tela só são validados lá.
"""
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from openpyxl import load_workbook

from conftest import CSC, RAIZ

UIPATH = RAIZ / "uipath"
PERFORMER, DISPATCHER = UIPATH / "ReembolsoPerformer", UIPATH / "ReembolsoDispatcher"
XAMLS = sorted(UIPATH.rglob("*.xaml"))
# Os arquivos escritos ou alterados neste repositório; os demais são do REFramework.
NOSSOS = [PERFORMER / "Framework/Process.xaml", PERFORMER / "Framework/InitAllApplications.xaml",
          PERFORMER / "Framework/GetTransactionData.xaml", PERFORMER / "Portal/ConsultarPortal.xaml",
          DISPATCHER / "Main.xaml"]
ATV = "{http://schemas.microsoft.com/netfx/2009/xaml/activities}"
X = "{http://schemas.microsoft.com/winfx/2006/xaml}"
UI = "{http://schemas.uipath.com/workflow/activities}"
IDREF = "{http://schemas.microsoft.com/netfx/2010/xaml/activities/presentation}WorkflowViewState.IdRef"
TIPOS = {"x:String": "String", "x:Int32": "Integer", "x:Object": "Object", "sd:DataTable": "System.Data.DataTable",
         "sd:DataRow": "System.Data.DataRow", "s:Exception": "Exception", "ui:QueueItem": "QueueItem",
         "scg:Dictionary(x:String, x:Object)": "System.Collections.Generic.Dictionary(Of String, Object)"}


def nome(caminho):
    return str(caminho.relative_to(UIPATH))


def membros(caminho):
    """{argumento: (direção, tipo)} declarado no fluxo."""
    saida = {}
    for p in ET.parse(caminho).getroot().iter(X + "Property"):
        direcao, tipo = re.fullmatch(r"(In|Out|InOut)Argument\((.+)\)", p.get("Type")).groups()
        saida[p.get("Name")] = (direcao, tipo)
    return saida


@pytest.mark.parametrize("caminho", XAMLS, ids=nome)
def test_fluxo_bem_formado_e_com_ids_unicos(caminho):
    ids = [e.get(IDREF) for e in ET.parse(caminho).getroot().iter() if e.get(IDREF)]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("caminho", XAMLS, ids=nome)
def test_chamadas_entre_fluxos_batem_com_os_argumentos(caminho):
    projeto = UIPATH / caminho.relative_to(UIPATH).parts[0]
    for chamada in ET.parse(caminho).getroot().iter(UI + "InvokeWorkflowFile"):
        alvo = projeto / chamada.get("WorkflowFileName").replace("\\", "/")
        assert alvo.exists(), alvo
        declarados = membros(alvo)
        for arg in (a for a in chamada.iter() if a.get(X + "Key") and a.tag.endswith("Argument")):
            direcao = arg.tag.removeprefix(ATV).removesuffix("Argument")
            assert declarados[arg.get(X + "Key")] == (direcao, arg.get(X + "TypeArguments"))


def test_atividades_de_tela_guardam_o_que_leem():
    """Sem Version="V5", o NGetText acha o campo e falha ao guardar o texto. Só apareceu rodando."""
    raiz = ET.parse(PERFORMER / "Portal/ConsultarPortal.xaml").getroot()
    tela = [e for e in raiz.iter() if e.tag.rpartition("}")[2] in {"NTypeInto", "NClick", "NGetText"}]
    assert len(tela) == 6 and {e.get("Version") for e in tela} == {"V5"}
    leituras = [e.get("TextString") for e in tela if e.tag.endswith("}NGetText")]
    assert leituras == ["[out_Situacao]", "[out_Matricula]", "[out_Valor]", "[out_Aprovacao]"]


def test_navegador_nao_depende_da_extensao():
    """O modo DevTools existe a partir do pacote 26.10."""
    raiz = ET.parse(PERFORMER / "Portal/ConsultarPortal.xaml").getroot()
    cartao = next(e for e in raiz.iter() if e.tag.endswith("}NApplicationCard"))
    pacotes = json.loads((PERFORMER / "project.json").read_text(encoding="utf-8-sig"))["dependencies"]
    assert cartao.get("WebDriverMode") == "DevToolsHeadless"
    assert pacotes["UiPath.UIAutomation.Activities"] == "[26.10.8]"


def test_chaves_do_config_existem():
    livro = load_workbook(PERFORMER / "Data/Config.xlsx")
    config = {l[0]: l[1] for aba in ("Settings", "Constants")
              for l in livro[aba].iter_rows(min_row=2, values_only=True) if l[0]}
    usadas = {c for x in PERFORMER.rglob("*.xaml")
              for c in re.findall(r'[Cc]onfig\((?:&quot;|")(\w+)(?:&quot;|")\)', x.read_text(encoding="utf-8"))}
    assert {"PortalUrl", "ArquivoResultado", "OrchestratorQueueName"} <= usadas <= set(config)
    assert str(config["MaxRetryNumber"]) == "0", "com fila, quem repete é o Orchestrator"
    assert config["ShouldMarkJobAsFaulted"] is True, "fila errada não pode terminar como sucesso"
    # 1009 cai uma vez e 1010 três: quatro erros seguidos são esperados, cinco é portal fora do ar
    assert config["MaxConsecutiveSystemExceptions"] == 5


def test_dispatcher_grava_os_campos_que_o_performer_le():
    dispatcher = ET.parse(DISPATCHER / "Main.xaml").getroot()
    gravados = {a.get(X + "Key") for a in dispatcher.find(f".//{UI}AddQueueItem.ItemInformation")}
    lidos = set(re.findall(r'SpecificContent\("(\w+)"\)', (PERFORMER / "Framework/Process.xaml").read_text("utf-8")))
    assert gravados == lidos == {"Numero", "Matricula", "Valor"}


@pytest.mark.parametrize("projeto", [PERFORMER, DISPATCHER], ids=lambda p: p.name)
def test_entrada_do_projeto_bate_com_o_main(projeto):
    dados = json.loads((projeto / "project.json").read_text(encoding="utf-8"))
    assert dados["name"] == projeto.name
    assert {i["name"] for i in dados["entryPoints"][0]["input"]} == set(membros(projeto / "Main.xaml"))


def expressoes(caminho):
    """Declarações e uma linha de VB por expressão, com o tipo que o XAML promete."""
    raiz = ET.parse(caminho).getroot()
    nomes = {n: t for n, (_, t) in membros(caminho).items()}
    for e in raiz.iter():
        if e.tag in (ATV + "Variable", ATV + "DelegateInArgument"):
            nomes[e.get("Name")] = e.get(X + "TypeArguments")
    miolo = lambda s: s[1:-1] if s and s.startswith("[") and s.endswith("]") else None
    linhas = []
    for e in raiz.iter():
        if e.tag == ATV + "Assign":
            para, valor = (miolo(e.find(f"{ATV}Assign.{p}")[0].text) for p in ("To", "Value"))
            linhas.append(f"{para} = {valor}")
        elif e.tag == ATV + "InArgument" and miolo(e.text):
            linhas.append(f"Dim v{len(linhas)} As {TIPOS[e.get(X + 'TypeArguments')]} = {miolo(e.text)}")
        for atributo, bruto in e.attrib.items():
            if miolo(bruto):
                tipo = {"Condition": "Boolean", "Exception": "Exception"}.get(atributo, "Object")
                linhas.append(f"Dim v{len(linhas)} As {tipo} = {miolo(bruto)}")
    return [f"Dim {n} As {TIPOS[t]} = Nothing" for n, t in nomes.items()], linhas


def test_expressoes_vb_compilam(tmp_path):
    vbc = CSC.with_name("vbc.exe")
    if not vbc.exists():
        pytest.skip("precisa do vbc.exe do .NET Framework (Windows)")
    dll = tmp_path / "regra.dll"
    subprocess.run([str(CSC), "/nologo", "/codepage:65001", "/target:library", f"/out:{dll}",
                    str(PERFORMER / "RegraConferencia.cs")], check=True, capture_output=True)
    codigo = ["Imports System, System.Data, System.Linq, Microsoft.VisualBasic, ReembolsoPerformer",
              "Class QueueItem",
              "Public SpecificContent As System.Collections.Generic.Dictionary(Of String, Object)",
              "Public Reference As String", "Public RetryNo As Integer", "End Class",
              "Class BusinessRuleException", "Inherits Exception",
              "Sub New(m As String)", "MyBase.New(m)", "End Sub", "End Class", "Module Fluxos"]
    total = 0
    for i, caminho in enumerate(NOSSOS):
        nomes, linhas = expressoes(caminho)
        total += len(linhas)
        codigo += [f"Sub F{i}() ' {nome(caminho)}", *nomes, *linhas, "End Sub"]
    fonte = tmp_path / "fluxos.vb"
    fonte.write_text("\n".join([*codigo, "End Module"]), encoding="utf-8-sig")
    saida = subprocess.run([str(vbc), "/nologo", "/optionstrict+", "/target:library", "/nowarn", f"/reference:{dll}",
                            f"/out:{tmp_path / 'fluxos.dll'}", str(fonte)], capture_output=True, text=True, errors="replace")
    assert saida.returncode == 0, saida.stdout
    assert total > 40
