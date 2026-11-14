# Proposta: transporte único para artigos do mesmo vendedor no carrinho

Estado: **implementada (opção B)**, com as decisões em aberto resolvidas pelos valores propostos: agrupar só a mesma origem e o mesmo destino, repartir o preço em proporção ao valor de cada artigo, permitir cancelar um pedido do grupo (o transportador mantém a sua parte) e não mostrar a poupança ao transportador. Ver «Transporte partilhado» em `mvp-implementacao.md`.

## Problema

Um carrinho com vários artigos do mesmo vendedor gera um pedido por oferta, e cada pedido tem a sua cotação de transporte, a sua confirmação do transportador e a sua cobrança. Com a tarifa por distância (`baseFee + perKm × km`), o comprador paga a taxa base uma vez por artigo, mesmo quando todos saem do mesmo sítio para o mesmo destino e o transportador faz uma só viagem.

O pagamento do carrinho já é conjunto (`POST /api/payments/orders/capture-all`). O que continua separado é o preço do transporte.

## O que o código impõe

- Uma cotação (`ShippingQuoteView`) pertence a **uma oferta**, a uma quantidade e a uma carga. O pedido guarda o seu snapshot imutável.
- Quando o transporte é da plataforma, cada pedido cobra o seu `fee` e, ao libertar, paga o transporte ao transportador **por pedido** (operação `TRANSPORT` própria, com ledger próprio).
- O transportador **confirma cada cotação** (`TransportConfirmation`) antes de o pedido existir. É o acordo dele: aceitou fazer aquela carga por aquele preço.
- As ofertas do mesmo vendedor podem ter origens diferentes (`pickupLocation`), e cada transportador tem limites de peso e dimensão (`CarrierLimits`).

Consequência: reduzir o preço do transporte sem nova confirmação pagaria ao transportador menos do que ele aceitou. Por isso não o fiz em silêncio.

## Opções

**A. Deixar como está.** Sem custo. O comprador paga a taxa base repetida.

**B. Cotação combinada com confirmação do transportador (recomendada).** O comprador pede uma cotação para o grupo; o transportador confirma a carga combinada; o preço único é repartido pelos pedidos.

**C. Desconto por artigos adicionais na tarifa.** Cada transportador define na sua tarifa um valor para artigos extra do mesmo grupo, e a confirmação continua por artigo. Evita um fluxo novo, mas muda o cadastro das tarifas e fica menos transparente.

## Desenho da opção B

### Quando há agrupamento

Só se agrupam linhas do carrinho com todos estes critérios iguais:
mesmo vendedor, mesmo ponto de recolha (`pickupLocation`), mesmo destino (endereço e coordenadas) e método de transporte da plataforma (`PLATFORM`).

Linhas que não cumprem ficam com cotação individual, como hoje. Entrega própria do vendedor e levantamento não entram.

### Cotação de grupo

`POST /api/delivery/quotes/group` recebe a lista de ofertas e quantidades do grupo e o destino. Devolve, por transportador elegível, **um** preço calculado com:

- distância: a do ponto de recolha ao destino, uma única vez;
- carga: soma dos pesos; para a dimensão, o máximo. Se algum artigo não tiver peso e o transportador exigir limites, o grupo não é elegível para esse transportador;
- tarifa: `FIXED` e `DISTANCE` cobram uma vez; `QUANTITY` cobra pela quantidade total;
- o `minimumFee` do transportador aplica-se ao total, e os limites de `CarrierLimits` ao conjunto.

O resultado nunca é superior à soma das cotações individuais desse transportador. Se for igual, não se oferece o agrupamento.

### Confirmação

A cotação de grupo tem uma `TransportConfirmation` única (a mesma máquina de estados: pendente, aceite, recusada, expirada, usada). O transportador vê a carga combinada e o preço antes de aceitar. Nada muda para quem recusa: o comprador volta às cotações individuais.

### Pedidos e dinheiro

Criam-se os pedidos como hoje, um por oferta, mas cada um recebe um snapshot de transporte derivado da cotação de grupo, com `fee` igual à sua parte do preço único.

Repartição: o preço do grupo repartido na proporção do preço individual de cada artigo, com arredondamento a dois decimais e o resto de cêntimos atribuído ao primeiro pedido, para que a soma seja exactamente o preço do grupo. Cada pedido mantém o seu transportador como destinatário e a sua operação `TRANSPORT`, por isso o ledger, a libertação e os reembolsos continuam a funcionar sem alteração. A soma das partes é igual ao preço confirmado, e o transportador recebe o que aceitou.

O snapshot guarda o identificador do grupo (`transportGroupId`), útil para relatórios e para a interface mostrar «transporte partilhado».

### Casos de borda

- **Um artigo do grupo fica indisponível ou sai do carrinho:** a cotação de grupo deixa de ser válida; o comprador pede outra. Não se recalcula em silêncio.
- **Transportador desiste depois do pagamento:** aplica-se o fluxo actual (vendedor assume ou convida outro, ou reembolso), mas por pedido. O vendedor pode precisar de agir em todos os pedidos do grupo; a interface deve oferecer essa acção em bloco.
- **Cancelamento ou reembolso de um só pedido do grupo:** o preço do transportador não se refaz. Fica com a parte desse pedido, como já fica hoje com cada pedido individual. Se isto for inaceitável, a alternativa é só permitir cancelar o grupo inteiro.
- **Expiração:** a reserva de 15 minutos continua por pedido. A cotação de grupo expira com a primeira reserva.
- **Devoluções:** o transporte já pago não se devolve nas devoluções parciais, como hoje.

## Alterações previstas

Backend (módulo `delivery` e `orders`):

- cotação de grupo e a sua confirmação (nova tabela de grupos ou campo `group_id` nas cotações e confirmações);
- extensão do checkout do carrinho: `transportQuotes` aceita a cotação de grupo para várias ofertas; o `Orders` cria os pedidos com a parte do preço;
- migração para o identificador do grupo;
- relatórios de transporte agrupados por `transportGroupId`.

Frontend:

- no carrinho, onde hoje se escolhe um transporte por artigo, mostrar o agrupamento possível e a poupança («Transporte partilhado: poupa X MT»);
- no painel do transportador, mostrar o convite de carga combinada;
- sete idiomas para as frases novas.

Testes: repartição exacta dos cêntimos, recusa do transportador, limites de peso combinados, grupo invalidado por um artigo, pagamento e libertação com o ledger equilibrado, e o fluxo de desistência por pedido.

## Esforço e risco

Médio a grande: duas áreas do backend, uma migração, mudança no checkout do carrinho e duas interfaces. O risco principal é financeiro (a repartição e o ledger), mitigado por manter uma operação `TRANSPORT` por pedido. Não mexe no pagamento conjunto nem no ledger existente.

## Decisões necessárias

1. **Opção B ou C?** B é mais transparente e respeita a confirmação; C é mais simples mas muda o cadastro das tarifas.
2. **Critério de agrupamento:** o proposto exige mesma origem e mesmo destino. Aceita-se agrupar origens diferentes na mesma cidade?
3. **Repartição:** proporcional ao preço do artigo (proposto), ou igual por pedido?
4. **Cancelar um pedido do grupo:** permitir (o transportador mantém a parte) ou obrigar a cancelar o grupo todo?
5. **Poupança visível ao transportador:** mostrar-lhe quanto o comprador poupa, ou só a carga e o preço que recebe?
