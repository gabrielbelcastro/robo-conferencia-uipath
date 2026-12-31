# Oito perguntas prováveis

Se perguntarem o que já rodou: **"os dois robôs rodaram de ponta a ponta no Robot e no Orchestrator, com 12 pedidos
fictícios"**. Só diga que usou o Studio depois de abrir o projeto nele.

## 1. O que o robô faz?

Confere pedidos de reembolso. Um robô lê a planilha e põe cada pedido numa fila do Orchestrator. O outro pega um pedido
por vez, consulta o portal, compara matrícula, valor e aprovação, e grava o resultado. Ele não aprova nem paga: a decisão
sobre o que não bateu continua com a pessoa.

## 2. Por que dois robôs, e não um só?

O Dispatcher só alimenta a fila e o Performer só processa. Se o Performer cair no pedido 8, os que não começaram
continuam na fila, sem reler a planilha. O 8 fica preso como "In Progress" até o Orchestrator marcar "Abandoned". Também dá para
pôr mais robôs no Performer sem mexer no Dispatcher, desde que o CSV saia da pasta do usuário para um lugar comum.

## 3. O que é o REFramework e o que você mudou nele?

É o modelo oficial da UiPath, uma máquina de estados: iniciar, pegar a transação, processar e encerrar. Já traz log,
captura de tela no erro e a separação das exceções. Mudei o processamento, o início (cria o arquivo de resultado), a
identificação da transação e a configuração. O resto é o original, com a licença dentro do projeto.

## 4. Qual a diferença entre erro de negócio e erro de sistema?

Eu pergunto: tentar de novo pode mudar o resultado? Valor diferente do comprovante não muda, então é erro de negócio: lanço
uma `BusinessRuleException` e não repito. Portal fora do ar pode voltar, então é erro de sistema e o pedido é tentado de novo.
No projeto, o REE-1004 é o primeiro caso e o REE-1009 é o segundo.

## 5. Onde fica a nova tentativa? Por que `MaxRetryNumber` está em 0?

Fica na fila, com o Auto Retry. O REFramework também sabe repetir, mas com fila ele deixa isso para o Orchestrator, e o
`MaxRetryNumber` fica em 0. Assim cada tentativa aparece no histórico da fila. São duas novas tentativas depois da primeira.
Com cinco erros de sistema seguidos, o robô para e o job termina com falha, em vez de insistir com o portal fora do ar.

## 6. E se a planilha tiver o mesmo pedido duas vezes?

A fila exige referência única e a referência é o número do pedido. A segunda inclusão volta com o erro 1016.
O Dispatcher trata só esse erro, registra o aviso e continua. Qualquer outro erro ele deixa subir, para não esconder falha.
Na primeira execução ele parou aqui: procurava o texto em inglês, e a mensagem veio em português. Passei a usar o código.
Consequência: a mesma planilha não roda duas vezes na mesma fila sem apagar os itens antes.

## 7. Como o robô encontra os campos, e o que pode quebrar?

Pelo seletor, que descreve o elemento da tela. Usei os `id` do portal, que não mudam, e escrevi os seletores à mão em
vez de capturar com **Indicate**. O navegador é controlado pelo modo DevTools, que dispensa a extensão do Chrome. O título da aba muda a cada pedido, então ali o seletor precisa de curinga: `*Portal de Despesas`. O perigo maior é ler a tela do pedido anterior:
por isso o robô abre uma janela nova a cada pedido, fecha no fim e confere se a tela traz o número que ele pesquisou. Se não trouxer, é erro de sistema, nunca "conferido".

## 8. Como você testou?

A regra fica num arquivo C# que o robô chama. Os testes compilam esse mesmo arquivo e passam a planilha inteira contra o
portal ligado, inclusive com ele caindo. Nesses testes a fila é imitada em Python. Cinco erros foram plantados de propósito, e os testes acusaram os cinco.
O analisador e o compilador do UiPath também passam nos dois projetos. Depois rodei no Robot com a fila de verdade, e a
execução mostrou três defeitos que nada disso pegou: a mensagem de repetido vinha em português, a extensão do Chrome estava
desligada e o texto lido na tela não era guardado. Corrigi os três e rodei de novo com a fila vazia: os 12 pedidos
terminaram como esperado, o 1009 na segunda tentativa e o 1010 em falha depois de três.

---

**Se perguntarem do código:** foi feito com ajuda de IA, e está escrito no README. Antes da entrevista, abra
`RegraConferencia.cs`, `Process.xaml` e o mapa do processo, e explique cada parte em voz alta sem ler.

**Se perguntarem do "1.234":** pode ser mil duzentos e trinta e quatro ou um vírgula vinte e três. O robô não adivinha
com dinheiro: devolve para a pessoa.
