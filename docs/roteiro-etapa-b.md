# Etapa B: rodar no Robot e no Orchestrator

Feita em 31/12/2026. O resultado sai em `RoboReembolso\resultado.csv`, na pasta do usuário.

## Já feito em 31/12/2026

- Studio, Robot e Assistant Community 27.0 instalados só neste usuário.
- Pasta `Reembolsos` e filas `ReembolsosParaConferir` e `ReembolsosRodadaCompleta` criadas, com referência única e duas novas tentativas.
- Alvos de tela preenchidos; os dois projetos analisados e compilados sem erro.
- Primeira rodada, na `ReembolsosParaConferir`: o Dispatcher parou no repetido e foi corrigido; o Performer processou os 12.
- Rodada completa, na `ReembolsosRodadaCompleta`: os dois robôs, já corrigidos, do começo ao fim.

| Pedidos | Desfecho nas duas rodadas |
|---|---|
| 1001, 1002, 1003 | conferido na primeira tentativa |
| 1009 | conferido na segunda |
| 1004 a 1008, 1012 e `REE-10X1` | erro de negócio, sem repetir |
| 1010 | erro de sistema, três tentativas |
| 1001 repetido e linha sem número | só no log do Dispatcher |

O Orchestrator apaga os itens da fila depois de 30 dias. As capturas ficam em [evidencias](evidencias/).

## Falta: abrir no Studio

É o passo que permite explicar o projeto com segurança.

1. No **UiPath Studio**, abra `uipath/ReembolsoPerformer/project.json`.
2. Abra `Framework/Process.xaml` e `Portal/ConsultarPortal.xaml` e siga o caminho de um pedido.
3. Com o portal ligado, rode `Portal/ConsultarPortal.xaml` em **Debug File**, com `in_PortalUrl` = `http://localhost:8765` e
   `in_Numero` = `REE-1001`.
4. Refaça um alvo com **Indicate** e compare com o que está escrito.

Para rodar de novo com a mesma planilha: fila vazia (a referência única recusa os antigos), portal reiniciado (a queda do
1009 só acontece uma vez) e `resultado.csv` antigo guardado em outro nome.

## Refazer em outro computador

1. Instale o UiPath Community com **Studio**, **Robot** e **Install Activities**. A extensão do Chrome não é usada.
2. No Orchestrator: **Tenant** → **Access** → **Folder management** → **New Folder** → `Reembolsos` → **Create**.
3. Na pasta: **Resources** → **Queues** → **Add Queue** → **Create a new queue**. Nome `ReembolsosParaConferir`,
   **Enforce unique references** e **Failed items** marcados, **Max # of retries** em `2`, **Add**.
4. No **UiPath Assistant**, **Sign in** com a conta do Automation Cloud.
5. Ligue o portal e rode o Dispatcher (`in_CaminhoPlanilha`, `in_NomeFila`, `in_PastaFila`) e o Performer.
