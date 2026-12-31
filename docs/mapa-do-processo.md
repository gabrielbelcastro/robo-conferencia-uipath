# Mapa do processo: conferência de reembolso

Processo fictício. Não há tempo gasto nem ganho medido aqui, porque não houve operação real.

## As-Is: como é hoje, na mão

```mermaid
flowchart TD
    A([Chega a planilha de pedidos]) --> B[Analista abre a planilha]
    B --> C[Copia o número do pedido]
    C --> D[Pesquisa no Portal de Despesas]
    D --> E{Portal abriu?}
    E -- Não --> F[Deixa para depois<br/>e tenta lembrar]
    F --> D
    E -- Sim --> G[Compara no olho matrícula,<br/>valor e aprovação]
    G --> H{Tudo confere?}
    H -- Sim --> I[Marca a linha como conferida]
    H -- Não --> J[Escreve a observação<br/>do seu jeito]
    I --> K{Tem mais linha?}
    J --> K
    K -- Sim --> C
    K -- Não --> L([Envia a planilha ao financeiro])
```

Onde dói:

- o mesmo pedido pode aparecer duas vezes na planilha e ser pago duas vezes;
- "deixa para depois" depende da memória de quem confere;
- cada pessoa escreve a divergência de um jeito, e ninguém consegue contar os motivos;
- diferença de centavos passa no olho.

## To-Be: com o robô

```mermaid
flowchart TD
    subgraph D [Dispatcher]
        A([Planilha de pedidos]) --> B{Tem número?}
        B -- Não --> B1[Avisa a linha no log]
        B -- Sim --> C{Número já está na fila?}
        C -- Sim --> C1[Avisa que é repetido]
        C -- Não --> Q[(Fila do Orchestrator)]
    end
    subgraph P [Performer, sobre o REFramework]
        Q --> E{Dados do pedido válidos?}
        E -- Não --> N[Erro de negócio]
        E -- Sim --> G[Consulta o Portal de Despesas]
        G --> H{Portal respondeu?}
        H -- Não --> S[Erro de sistema]
        S --> T{Já tentou 3 vezes?}
        T -- Não --> Q
        T -- Sim --> X[Falha na fila<br/>com o caminho da captura]
        H -- Sim --> I{Matrícula, valor<br/>e aprovação conferem?}
        I -- Não --> N
        I -- Sim --> OK[Conferido]
        N --> R[(resultado.csv)]
        OK --> R
    end
    N --> U([Analista trata só as divergências])
    B1 --> U
    C1 --> U
    X --> V([Suporte verifica o portal])
```

O analista deixa de conferir tudo e passa a decidir só o que não bateu. As divergências ficam no `resultado.csv`; repetido e
linha sem número, por enquanto, só no log do Dispatcher. O robô não aprova nem paga.

## Exceções

| Código | Quando acontece | Tipo | Tenta de novo? | Quem trata |
|---|---|---|---|---|
| `NUMERO_INVALIDO` | número fora do formato REE-0000 | negócio | não | analista |
| `MATRICULA_VAZIA` | planilha sem a matrícula | negócio | não | analista |
| `VALOR_INVALIDO` | valor zerado, negativo ou ambíguo, como "1.234" | negócio | não | analista |
| `NAO_ENCONTRADO` | o portal não tem o pedido | negócio | não | analista |
| `MATRICULA_DIVERGENTE` | a matrícula do portal é outra | negócio | não | analista |
| `VALOR_DIVERGENTE` | o comprovante tem outro valor | negócio | não | analista |
| `NAO_APROVADO` | o gestor não aprovou | negócio | não | analista |
| portal fora do ar | a tela não chegou ou veio ilegível | sistema | sim, 2 vezes depois da primeira | suporte |
| linha sem número | nada para pesquisar | nem entra na fila | não | analista |
| pedido repetido | a fila recusa a referência igual | nem entra na fila | não | analista |

A separação segue uma pergunta: **tentar de novo pode mudar o resultado?** Se sim, é erro de sistema. Se não, é erro de negócio.
