# Emails de pedidos e código de acompanhamento

Decisões confirmadas pelo utilizador em 28/11/2026.

## Código de acompanhamento

- Cada pedido recebe na criação um código público `MV-XXXX-XXXX-XXXX`: doze caracteres Crockford base32 (sem I, L, O, U), 60 bits aleatórios de `SecureRandom`. Os pedidos anteriores recebem-no na migração V94 (PostgreSQL), com bytes aleatórios de `gen_random_uuid()`. O código é único e imutável (trigger em PostgreSQL).
- Quem tiver o código consulta `/track?code=…` sem conta. A leitura aceita minúsculas, espaços, hífenes, o prefixo opcional `MV` e lê O/I/L como 0/1/1.
- **O que mostra:** título, quantidade e unidade do pedido, a etapa (a aguardar pagamento, em preparação, expedido, recebido, cancelado), o modo de entrega, o nome do transportador, a previsão e o atraso da viagem enquanto está em curso, e os instantes das etapas: criação, pagamento confirmado, expedição, entrega pelo transportador, recepção, cancelamento/recusa/expiração, reembolso total ou parcial confirmado (sem valores) e as etapas logísticas.
- Um reembolso pedido numa disputa não muda a etapa pública enquanto não for confirmado, porque pode terminar parcial, com o pedido recebido. Um reembolso pendente sem disputa (cancelamento ou recusa depois do pagamento) já mostra «cancelado».
- **O que nunca mostra:** preços, totais, estados financeiros detalhados, disputas, endereço, nomes do comprador ou do vendedor, contactos, notas, locais escritos pelos participantes, posições GPS ou o código de entrega.
- `GET /api/public/order-tracking/{code}` é público, `no-store` e `noindex`, com limite próprio de 30 consultas por minuto por cliente; um código inexistente devolve 404. A página usa `referrer: no-referrer`.
- O código aparece no detalhe do pedido para os participantes (`trackingCode` em `GET /api/orders/{id}`). A ligação partilhada `/track/{token}` do acompanhamento com transportador mantém-se.

## Emails de pedidos

- Comprador, vendedor e transportador (atribuído ou convidado) recebem um email em cada aviso de pedido, pagamento, entrega e viagem. Os avisos internos não mudam. Os avisos de viagem ligam a `/orders/{id}/tracking`.
- **Ligados por omissão.** É uma excepção à regra opt-in do email: cada conta pode desligá-los em `/notifications/settings` (`GET/PUT /api/notifications/order-emails`, com `version`). Desligados, a conta também não recebe o email genérico desses avisos. O SMS continua opt-in.
- **Endereço:** o email de avisos confirmado e activo da conta; sem ele, o email da conta no Keycloak (claim `email`, guardado em privado em `accounts.email` quando `email_verified` não é falso). Um token que dá o email como não verificado, sem email ou com um endereço inválido apaga o guardado; um token sem os claims `email`/`email_verified` mantém-no. Sem endereço, não há email.
- **Conteúdo:** o texto do aviso, o título do pedido, o código, a ligação `/track?code=…`, a ligação ao pedido e como desligar. O transportador apenas convidado recebe o email sem o código nem a ligação `/track`, porque ainda pode recusar e o código é imutável; recebe-os quando a entrega lhe é atribuída. O assunto tem até 150 caracteres, cortado sem partir caracteres. Sem preços, endereço nem contactos. Assunto «Muvi — {aviso}».
- Cada email é uma tarefa `ORDER_EMAIL` da outbox, criada com o aviso. No envio voltam a verificar-se o canal, a preferência, o endereço e a participação; o endereço não fica na outbox nem nos logs. Como os outros emails, o SMTP pode duplicar após uma aceitação incerta.
- Avisos ao transportador sobre um pedido usam `CARRIER_ORDER_NOTICE`; os `NOTIFY` antigos ainda na fila continuam a ser entregues sem email.
- O email só é enviado com `MUVI_EMAIL_ENABLED=true`. As ligações usam `MUVI_APP_ORIGIN`; sem origem, o email segue sem ligações.
