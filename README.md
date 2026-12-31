# Robô de conferência de reembolso (UiPath)

Um robô lê uma planilha de pedidos de reembolso e põe cada um numa fila. Outro pega da fila, consulta um portal,
compara matrícula, valor e aprovação, e separa o que confere, o que está errado no pedido e o que falhou no sistema.

Tudo é fictício: portal, nomes, matrículas e valores.

> **Situação: robô não testado no UiPath.** Os dois projetos passam no analisador e compilam nas ferramentas oficiais
> (Studio Community 27.0), mas nenhum foi executado ainda. O que falta está no [roteiro](docs/roteiro-etapa-b.md).

## Desenho

```mermaid
flowchart LR
    A[pedidos.xlsx] --> B[Dispatcher] --> C[(Fila<br/>ReembolsosParaConferir)] --> D[Performer<br/>REFramework]
    D <--> E[Portal de Despesas<br/>localhost:8765]
    D --> F[resultado.csv]
    D -- portal fora do ar --> C
```

- [Mapa do processo](docs/mapa-do-processo.md): As-Is, To-Be e tabela de exceções
- [Perguntas de entrevista](docs/entrevista.md)
- [Roteiro para rodar no Studio](docs/roteiro-etapa-b.md)

## Decisões

| Decisão | Motivo |
|---|---|
| Dois robôs, com a fila no meio | a planilha entra uma vez só; se o Performer cair, o que falta continua na fila |
| Número do pedido como referência única da fila | a própria fila recusa o repetido |
| Quem repete é a fila (2 vezes), não o REFramework (`MaxRetryNumber` = 0) | a tentativa fica registrada no Orchestrator, e outro robô poderia continuar |
| Regra de conferência num arquivo C#, e não em blocos "If" | o mesmo arquivo que o robô chama é o que os testes compilam |
| Erro de sistema quando a tela é de outro pedido ou ilegível | comparar com a tela anterior daria um resultado errado com cara de certo |
| O nome do funcionário não vai para a fila | a conferência não usa; dado pessoal só vai aonde é preciso |

## Rodar sem o UiPath

Windows, com Python 3.

```powershell
pip install -r requirements.txt
```

```powershell
python dados/gerador.py
```

```powershell
python portal/portal.py
```

O portal abre em http://localhost:8765. Pesquise `REE-1002` (existe), `REE-1007` (não existe) e `REE-1010` (portal fora do ar).

```powershell
python -m pytest -q
```

## O que foi testado

| Parte | Situação |
|---|---|
| Portal, gerador e regra de conferência | testados: cada linha da planilha termina no desfecho esperado |
| Portal no Chrome, em computador e celular | aberto e conferido na tela |
| Projetos UiPath, fora do Studio | XML, argumentos entre os fluxos, chaves do `Config.xlsx`, campos da fila e expressões VB conferidos por teste |
| Analisador e compilação do UiPath | os dois projetos sem erro; pacotes `.nupkg` gerados |
| Seletores na tela, itens na fila e execução | **não testado** |

Os sete alvos de tela em `Portal/ConsultarPortal.xaml` foram escritos à mão, pelo `id` de cada campo, e não capturados no Studio.
O preenchimento e o clique usam o modo Simulate, que não mexe no mouse nem no teclado.

## Origem e licenças

- O Performer parte do [REFramework oficial da UiPath](https://github.com/UiPath/ReFrameWork) 24.10.3 (MIT, © 2019 UiPath),
  commit `47f19fa`. A licença está em [LICENSE-REFramework.txt](uipath/ReembolsoPerformer/LICENSE-REFramework.txt).
- Mudei no modelo: `Process.xaml`, `InitAllApplications.xaml`, `GetTransactionData.xaml`, `Config.xlsx` e `project.json`.
- Fiz do zero: `Portal/ConsultarPortal.xaml`, `RegraConferencia.cs`, o Dispatcher, o portal, o gerador e os testes.
- O código foi escrito com ajuda de IA (Claude).
- O resto do projeto está sob [MIT](LICENSE).
