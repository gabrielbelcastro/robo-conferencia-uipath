# Robô de conferência de reembolso (UiPath)

Um robô lê uma planilha de pedidos de reembolso e põe cada um numa fila. Outro pega da fila, consulta um portal,
compara matrícula, valor e aprovação, e separa o que confere, o que está errado no pedido e o que falhou no sistema.

Tudo é fictício: portal, nomes, matrículas e valores.

> **Situação em 31/12/2026: rodou de ponta a ponta** no UiPath Robot e no Orchestrator. O Dispatcher pôs 12 pedidos na
> fila e recusou o repetido; o Performer consultou o portal e deu a cada um o desfecho esperado. As rodadas completas
> foram pela linha de comando do Robot; no Studio, os dois projetos abriram sem erro e uma consulta foi depurada.

## Desenho

```mermaid
flowchart LR
    A[pedidos.xlsx] --> B[Dispatcher] --> C[(Fila<br/>ReembolsosParaConferir)] --> D[Performer<br/>REFramework]
    D <--> E[Portal de Despesas<br/>localhost:8765]
    D --> F[resultado.csv]
    D -- portal fora do ar --> C
```

- [Mapa do processo](docs/mapa-do-processo.md): As-Is, To-Be e tabela de exceções
- [Perguntas sobre o projeto](docs/perguntas.md)
- [Roteiro para rodar no UiPath](docs/roteiro-etapa-b.md)

## Decisões

| Decisão | Motivo |
|---|---|
| Dois robôs, com a fila no meio | a planilha entra uma vez só; se o Performer cair, o que não começou continua na fila |
| Número do pedido como referência única da fila | a própria fila recusa o repetido |
| Quem repete é a fila (2 vezes), não o REFramework (`MaxRetryNumber` = 0) | a tentativa fica registrada no Orchestrator |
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
| Portal, gerador e regra de conferência | testados: cada linha da planilha termina no desfecho esperado, com a fila imitada em Python |
| Portal no Chrome, em computador e celular | aberto e conferido na tela |
| Projetos UiPath, fora do Studio | XML, argumentos entre os fluxos, chaves do `Config.xlsx`, campos da fila e expressões VB conferidos por teste |
| Analisador e compilação do UiPath | os dois projetos sem erro; pacotes `.nupkg` gerados |
| Dispatcher no Robot e no Orchestrator | rodou com a fila vazia: 12 enfileirados, 1 repetido, 1 sem número |
| Performer no Robot e no Orchestrator | rodou duas vezes, uma em cada fila: [15 transações](docs/evidencias/fila-apos-performer.jpg) e o mesmo [resultado.csv](docs/evidencias/resultado.csv) |
| Abrir e analisar no Studio | os dois sem erro; [4 avisos no Performer](docs/evidencias/studio-analise-consultar-portal.jpg) e 2 no Dispatcher, todos de boa prática |
| Depurar `ConsultarPortal.xaml` no Studio | terminou sem erro em 8 segundos; o portal recebeu a pesquisa do `REE-1001` |
| Capturar alvos de tela com o Indicate | **não feito** |

Nas duas rodadas do Performer: 4 pedidos conferidos, 7 erros de negócio e 1 erro de sistema. O `REE-1009` caiu na primeira
tentativa e passou na segunda; o `REE-1010` falhou nas três.

Os alvos de tela em `Portal/ConsultarPortal.xaml` foram escritos à mão, e não capturados no Studio: seis pelo `id` do campo e a
janela pelo título.

### O que só apareceu rodando

- **Repetido em português.** O Dispatcher procurava "Duplicate Reference", e o UiPath respondeu "Referência Duplicada".
  Agora reconhece o código do erro, 1016, que não muda com o idioma.
- **Extensão do Chrome desligada.** O navegador a instala desligada até alguém aceitar as permissões. O Performer passou a usar
  o modo DevTools do pacote UIAutomation 26.10, que abre um Chrome próprio, sem janela e sem extensão.
- **Texto lido e não guardado.** O robô achava o campo e falhava ao guardar o valor: faltava `Version="V5"` na atividade
  Get Text. O compilador não acusou.

O preenchimento e o clique usam o modo Simulate, que não mexe no mouse nem no teclado.

## Limites conhecidos

- Se o Performer cair no meio de um pedido, esse item fica "In Progress" e só vira "Abandoned" cerca de um dia depois.
- O resultado é gravado antes do status da fila. Se o Orchestrator falhar entre os dois, o pedido pode sair duas vezes no CSV.
- Portal fora do ar custa cerca de 35 segundos por tentativa: é o tempo que a leitura espera antes de desistir.
- O CSV fica na pasta do usuário. Com mais de um robô, ele precisaria ir para um lugar comum.
- Erro de sistema aparece só na fila, e pedido repetido ou sem número, só no log do Dispatcher.

## Origem e licenças

- O Performer parte do [REFramework oficial da UiPath](https://github.com/UiPath/ReFrameWork) 24.10.3 (MIT, © 2019 UiPath),
  commit `47f19fa`. A licença está em [LICENSE-REFramework.txt](uipath/ReembolsoPerformer/LICENSE-REFramework.txt).
- Mudei no modelo: `Process.xaml`, `InitAllApplications.xaml`, `GetTransactionData.xaml`, `Config.xlsx` e `project.json`.
- Fiz do zero: `Portal/ConsultarPortal.xaml`, `RegraConferencia.cs`, o Dispatcher, o portal, o gerador e os testes.
- O código foi escrito com ajuda de IA (Claude).
- O resto do projeto está sob [MIT](LICENSE).
