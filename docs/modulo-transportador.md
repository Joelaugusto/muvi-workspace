# Módulo do transportador

O canvas «Módulo do transportador (escritório e app do motorista)» descreve quinze ecrãs. Esta página regista o que entra em cada fase e as decisões confirmadas pelo utilizador em 14/11/2026.

## Fase 1 — escritório e motoristas

Entra:

- Área privada `/carrier` com barra lateral própria: Visão geral, Viagens e detalhe, Frota, Motoristas, Rotas e tarifas, Documentos e Pagamentos.
- Vista do motorista `/driver`, pensada para telemóvel: viagens atribuídas, recolha e entrega com código.
- Verificação de documentos pelo gestor em `/operations/carriers`.

Fica para fases seguintes: oportunidades de frete e cotação competitiva, agenda semanal, avaliações e desempenho, equipa com perfis próprios, localização em tempo real, envio sem rede e avisos automáticos de validade.

## Decisões

- **Preço.** Mantém-se a tarifa automática: base + preço por quilómetro inteiro sobre distância aproximada em linha recta, frete mínimo e confirmação do transportador. O transportador pode definir até dez escalões por peso (por exemplo «Carrinha até 1 500 kg»), cada um com base e preço por km. Uma cotação com peso conhecido usa o escalão mais pequeno que leva a carga; sem peso, ou acima de todos os escalões, usa a tarifa geral. Alterar escalões muda a versão do cadastro, o que obriga a nova cotação e revisão. Não há IVA nem comissão sobre o frete: a comissão continua só nos produtos.
- **Quem gere.** O próprio transportador (pessoa) ou OWNER/TRADER da empresa transportadora gere frota, motoristas, escalões, documentos e atribuições; VIEWER consulta. Não há perfis novos de empresa nesta fase.
- **Motoristas com conta.** O papel de motorista pertence ao Muvi, não ao Keycloak: a conta de serviço continua limitada a mapear `vendedor`. Quem gere o transportador regista o motorista e recebe um código de convite de uso único, válido sete dias, guardado só como hash. O motorista entra com a sua conta pessoal e aceita o código em `/driver/join`. Gestores não podem aceitar convites. Revogar desliga a conta das viagens sem apagar o histórico.
- **O que o motorista vê.** Só as viagens que lhe foram atribuídas, com mercadoria, quantidade, local de recolha, horários e veículo. O endereço e o nome do comprador aparecem só depois do pagamento confirmado, como para o transportador. Não vê preços, pagamentos nem outras viagens.
- **O que o motorista faz.** Regista a recolha (expedição) e a entrega do pedido atribuído e acrescenta eventos de acompanhamento. Não desiste do transporte, não decide fundos e não confirma a recepção pelo comprador.
- **Viagens.** Uma viagem é a reserva CARRIER de um pedido com motorista, veículo, recolha prevista e entrega prevista. Atribuir exige versão, veículo activo do transportador e motorista activo ou convidado; um pedido cancelado, recebido, em disputa ou com desistência não aceita atribuições. Cada pedido tem no máximo uma viagem.
- **Código de entrega.** Depois do pagamento confirmado, o comprador vê no pedido um código de quatro dígitos. Quem entrega pode introduzi-lo ao registar a entrega; o código certo fica como prova («entrega confirmada com código»). Ao quinto erro, o código fica bloqueado e a entrega só pode ser registada sem código. O código **não** confirma a recepção nem autoriza transferências: essas continuam decisões explícitas do comprador.
- **Documentos.** Alvará, seguro de carga, registo comercial, NUIT, inspecção e seguro de cada veículo e carta de cada motorista, com ficheiro privado e validade opcional. O gestor verifica ou recusa com motivo e versão. Substituir cria um novo documento e mantém o anterior no histórico. Nesta fase a validade só gera alertas na interface; não bloqueia cotações.
- **Pagamentos.** A página lista o frete de cada reserva e o estado de pagamento e transferência do pedido, a partir das operações existentes. Não emite facturas nem extractos.

## Contratos da fase 1

Todas as rotas exigem conta comercial (gestores bloqueados), salvo as de `/api/operator/**`, reservadas a `gestor`.

| Rota | Uso |
| --- | --- |
| `GET /api/fleet/carriers` | Transportadores que a conta consulta, com `canManage` |
| `GET /api/fleet/carriers/{id}/overview` | Totais sobre todos os pedidos CARRIER, viagens de hoje e alertas de validade |
| `GET/POST /api/fleet/carriers/{id}/vehicles`, `PUT /api/fleet/vehicles/{id}`, `POST …/archive` | Frota; criação com `Idempotency-Key`, edição e arquivo com `version` |
| `GET/POST /api/fleet/carriers/{id}/drivers`, `PUT /api/fleet/drivers/{id}`, `POST …/invite`, `POST …/revoke` | Motoristas; o código de convite só vem na resposta de criação ou de novo convite |
| `POST /api/fleet/driver/join` | O motorista aceita o código com a sua conta |
| `GET /api/fleet/driver/trips` | Viagens atribuídas ao motorista, em páginas de 20, sem preços |
| `GET /api/fleet/carriers/{id}/trips`, `GET/PUT /api/fleet/trips/{order}` | Viagens (reservas CARRIER) e atribuição com `version` (0 na primeira) |
| `POST /api/fleet/trips/{order}/pickup`, `POST …/delivery` | Recolha e entrega; um código errado devolve 422 com `attemptsLeft` e não regista nada |
| `GET /api/fleet/orders/{order}/delivery-code` | Código do comprador, depois do pagamento confirmado |
| `GET/POST /api/fleet/carriers/{id}/documents` | Documentos privados; o ficheiro tem de pertencer a quem envia |
| `GET /api/operator/carrier-documents`, `PUT …/{id}/decision` | Fila e decisão do gestor com `status`, `reason` e `version` |
| `GET /api/fleet/carriers/{id}/payments` | Frete por reserva e estado de pagamento/transferência |
| `PUT /api/delivery/carriers/{id}/rates` | Escalões por peso, com `Idempotency-Key` e `version` do cadastro |

`/api/accounts/me` devolve `canDrive`. V86 cria `carrier_vehicles`, `carrier_drivers`, `carrier_trips`, `delivery_codes`, `carrier_documents` e `fleet_requests`; V87, exclusiva do PostgreSQL, garante uma matrícula activa e um registo activo por conta em cada transportador.
