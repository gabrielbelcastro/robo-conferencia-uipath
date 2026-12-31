# Etapa B: rodar no Studio e no Orchestrator

O que falta para o robô rodar de verdade. O resultado sai em `RoboReembolso\resultado.csv`, na pasta do usuário.

## Já feito em 31/12/2026

- Studio, Robot e Assistant Community 27.0 instalados só neste usuário.
- Pasta `Reembolsos` e fila `ReembolsosParaConferir` criadas, com referência única e duas novas tentativas.
- Alvos de tela preenchidos; os dois projetos analisados e compilados sem erro.
- Robô conectado à conta, e Dispatcher executado: 12 itens na fila, o 1001 repetido e a linha sem número só no log.

## Sua parte

**Extensão do Chrome**, no perfil em que o robô vai abrir o portal: em `chrome://extensions`, ligue
**UiPath Browser Automation 26.10** e aceite as permissões. O Chrome a deixa desligada até você confirmar.

## Minha parte, depois

1. Ligar o portal e rodar o Performer, com os argumentos `in_OrchestratorQueueName` e `in_OrchestratorQueueFolder`.
2. Comparar `resultado.csv` e a fila com o esperado:

   | Pedidos | Esperado |
   |---|---|
   | 1001, 1002, 1003 | conferido na primeira tentativa |
   | 1009 | conferido na segunda |
   | 1004 a 1008, 1012 e `REE-10X1` | erro de negócio, sem repetir |
   | 1010 | erro de sistema, três tentativas |
   | 1001 repetido e linha sem número | só no log do Dispatcher |

3. Guardar as capturas da fila e do Studio e trocar o aviso do README pelo que rodou.

Para rodar de novo com a mesma planilha, apague os itens da fila antes: a referência única recusa os antigos.

## Refazer em outro computador

1. Instale o UiPath Community com **Studio**, **Robot**, a extensão do **Chrome** e **Install Activities**.
2. No Orchestrator: **Tenant** → **Access** → **Folder management** → **New Folder** → `Reembolsos` → **Create**.
3. Na pasta: **Resources** → **Queues** → **Add Queue** → **Create a new queue**. Nome `ReembolsosParaConferir`,
   **Enforce unique references** e **Failed items** marcados, **Max # of retries** em `2`, **Add**.
4. No **UiPath Assistant**, **Sign in** com a conta do Automation Cloud. Depois siga a **Sua parte** acima.
5. Ligue o portal e rode o Dispatcher (`in_CaminhoPlanilha`, `in_NomeFila`, `in_PastaFila`) e o Performer.
