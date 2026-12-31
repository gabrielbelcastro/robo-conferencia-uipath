# Etapa B: rodar no Studio e no Orchestrator

Rótulos tirados da documentação oficial em 31/12/2026. Não abri essas telas, então algum pode ter mudado.

## Sua parte

### 1. Conta
1. Abra a página de cadastro da Community em https://cloud.uipath.com e escolha **Google**, **Microsoft**, **GitHub** ou e-mail.
2. Leia e aceite os termos. Se não quiser propaganda, desmarque **Email me product news and events**.

A Community é grátis e sem prazo. Os dados ficam na União Europeia.

### 2. Instalador
1. Baixe https://download.uipath.com/connected-installer/latest/community/UiPathPlatform.msi (11,6 MB; o resto ele baixa sozinho).
2. Instale marcando **Studio**, **Robot** e a extensão do **Chrome**. Em **Activities**, marque **Install Activities**.
3. Abra o Studio e entre com a conta do passo 1.

Espaço: 3,4 GB, mais 1 GB durante a instalação, fora os pacotes de atividades. Dá para instalar só no seu usuário, sem
administrador. Se o seu usuário for administrador, ele instala para a máquina toda e o Windows pede confirmação.

### 3. Pasta e fila no Orchestrator
1. **Folders** → **New Folder** → em **Name**, `Reembolsos` → **Create**.
2. Dentro da pasta: **Queues** → **Add Queue** → **Create a new queue**.
3. **Name**: `ReembolsosParaConferir`.
4. Marque **Enforce unique references**.
5. Em **Auto Retry**, ative **Failed items** e ponha **Max # of retries** em `2`.
6. **Add**.

### 4. Mostrar os campos ao robô
Ligue o portal, deixe http://localhost:8765 aberto no Chrome e pesquise `REE-1001`.

```powershell
python C:/Users/PICHAU/projetos/robo-conferencia-uipath/portal/portal.py
```

1. No Studio: **Home** → **Open** → `uipath/ReembolsoPerformer/project.json`.
2. Abra `Portal/ConsultarPortal.xaml`. Há sete blocos marcados com **TODO Indicate**.
3. No primeiro (a janela): **Indicate on screen** e clique no portal. Depois:
   - no endereço (URL), volte para a variável `in_PortalUrl`;
   - em **Edit target**, deixe o título como `*Portal de Despesas`, porque ele muda a cada pedido.
4. Nos outros seis: **Indicate target on screen**, clique no campo que o nome do bloco diz e **Confirm**.
5. Confira se o seletor usa o `id` do campo e não o texto que está nele. O texto muda a cada pedido.
6. Salve.

### 5. Rodar
1. Abra `uipath/ReembolsoDispatcher/project.json`. Em **Data Manager**, preencha os argumentos:
   `in_CaminhoPlanilha` (caminho completo de `dados/pedidos.xlsx`), `in_NomeFila` (`ReembolsosParaConferir`) e
   `in_PastaFila` (`Reembolsos`).
2. **Run**. A fila deve ficar com 12 itens.
3. Feche e abra o portal de novo, para zerar as quedas. Abra o Performer e clique em **Run**.

O resultado sai em `RoboReembolso\resultado.csv`, na pasta do seu usuário. Me avise quando chegar aqui ou travar em qualquer passo.

## Minha parte, depois

1. Analisar e compilar os dois projetos, e corrigir o que o UiPath acusar.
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
