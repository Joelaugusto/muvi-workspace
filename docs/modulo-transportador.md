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

## Acompanhamento da mercadoria

Decisões confirmadas pelo utilizador em 14/11/2026 para os ecrãs «Acompanhamento» do canvas (comprador, vendedor, gestor e ligação partilhada).

- **Posição.** Vem do GPS do telemóvel do motorista na vista `/driver`, só entre a recolha e a entrega, com permissão do navegador e aviso visível enquanto partilha. Aceita-se no máximo uma posição por minuto por viagem. O progresso é a distância aproximada em linha recta entre o ponto de recolha e o destino, com o nome da referência provincial mais próxima; não há cálculo de estrada nem de tempo de chegada.
- **Quem vê.** Comprador, vendedor, membros do transportador, motorista atribuído e gestão. A ligação partilhada mostra só o progresso e a referência mais próxima, nunca coordenadas, endereço, preços ou contactos.
- **Ocorrências.** Motorista ou transportador registam atraso (com nova previsão obrigatória), avaria, recusa, dano ou outra ocorrência, com nota. São imutáveis, avisam o comprador e o vendedor e nunca alteram fundos, stock ou o pedido. A previsão actual é a última indicada pelo transportador; a original fica guardada.
- **Prova de recolha.** Na recolha registam-se número inteiro de volumes, nº da guia de remessa, nº do selo e até seis fotografias. As fotografias ficam visíveis ao comprador e ao vendedor e servem de prova numa disputa.
- **Ligação partilhada.** O comprador (ou quem negoceia pela empresa compradora) gera uma ligação privada para quem recebe sem conta. O token tem 256 bits, aparece uma vez e só o hash é guardado. Até cinco ligações activas por pedido; podem ser revogadas e deixam de funcionar quando o pedido é recebido ou cancelado, ou ao fim de 30 dias. O código de entrega só aparece se o comprador o incluir.
- **Avisos.** O comprador escolhe, por pedido, avisos de atraso, de chegada próxima e de entrega (ligados por omissão). São avisos internos; e-mail e SMS seguem as preferências e confirmações existentes. O aviso de chegada é agendado 30 minutos antes da previsão do transportador e volta a ser validado no envio.
- **Vendedor.** Vê as etapas, a prova de recolha e o valor dos produtos a receber; a data de libertação mostrada é uma estimativa pelas janelas de recepção e transferência em vigor, não uma promessa.
- **Gestão.** `/operations/deliveries` lista todas as entregas com transportador, com filtros e contagens calculados na base antes de paginar em grupos de 20. Precisa de atenção: previsão mais de 1 h depois do prazo, ou mais de 2 h em trânsito sem posição. A gestão consulta; não altera fundos nem viagens a partir deste ecrã.
- **Fora desta entrega:** mensagens com o transportador ou a três partes e o botão «Ligar», porque não existe canal nem contacto público do transportador.

## Distâncias por estrada, IVA e comissão

Decisões confirmadas pelo utilizador em 14/11/2026.

- **Distância por estrada.** O preço do frete (tarifa geral, escalões e entrega própria por distância), o limite de distância máxima do transportador e os km do acompanhamento usam a distância aproximada pela estrada entre o ponto de recolha e o destino, calculada por um servidor OSRM próprio com o mapa de Moçambique do OpenStreetMap. As coordenadas não saem da infraestrutura. O km arredonda-se para cima como antes. O raio de recolha (base do transportador até ao ponto de recolha) e a pesquisa por raio do mercado e das procuras continuam em linha recta, porque são filtros aplicados na base antes de paginar.
- **Sem serviço de rotas.** Em produção, sem `MUVI_ROUTING_URL` ou com o OSRM indisponível, as opções de entrega calculadas por distância não são oferecidas e a página de cotações indica-o; o levantamento continua disponível. Nunca se inventa uma distância por estrada. Nos perfis `local` e `test`, sem OSRM configurado, usa-se a linha recta como aproximação de desenvolvimento, identificada como tal.
- **Snapshots.** Cotações e pedidos guardam a distância usada; pedidos e cotações anteriores mantêm a distância em linha recta com que foram revistos.
- **Acompanhamento.** Cada posição guarda a distância por estrada que falta até ao destino, calculada quando é recebida. Se o OSRM falhar nesse momento, a distância restante estima-se pela linha recta na proporção entre a distância da cotação e a linha recta total, e o ecrã identifica a base («por estrada» ou «em linha recta»).
- **IVA e comissão só para vendedores.** O vendedor (e a gestão) vê o valor dos produtos com IVA, a taxa e o valor do IVA, a comissão estimada da Muvi (`MUVI_COMMISSION_RATE`, HALF_UP sobre o valor dos produtos, como na transferência) e o valor a receber. O comprador e o transportador não vêem esta decomposição. A taxa de IVA passa a ficar no snapshot de preço dos pedidos novos; pedidos anteriores e compras por proposta negociada não mostram a decomposição do IVA.
