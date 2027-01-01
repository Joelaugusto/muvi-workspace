# Módulo do transportador

O canvas «Módulo do transportador (escritório e app do motorista)» descreve quinze ecrãs. Esta página regista o que entra em cada fase e as decisões confirmadas pelo utilizador em 14/11/2026.

## Fase 1 — escritório e motoristas

Entra:

- Área privada `/carrier` com barra lateral própria: Visão geral, Viagens e detalhe, Frota, Motoristas, Rotas e tarifas, Documentos e Pagamentos.
- Vista do motorista `/driver`, pensada para telemóvel: viagens atribuídas, recolha e entrega com código.
- Verificação de documentos pelo gestor em `/operations/carriers`.

Fica para fases seguintes: oportunidades de frete e cotação competitiva, agenda semanal, avaliações e desempenho, equipa com perfis próprios, localização em tempo real, envio sem rede e avisos automáticos de validade.

## Fase 2 — oportunidades de frete e cotação competitiva

Decisões confirmadas pelo utilizador em 27/11/2026: esta etapa inclui só as oportunidades de frete com cotação competitiva; o transportador propõe qualquer preço; a oportunidade nasce do comprador no checkout; as propostas ficam abertas 24 horas e o comprador escolhe livremente. Agenda semanal, avaliações e desempenho, equipa com perfis, localização em tempo real, envio sem rede e avisos automáticos de validade continuam para depois.

Também confirmados: destinatários fixados na abertura, escolha até 24 horas depois do fecho com 30 minutos para pagar, e propostas revisáveis até à escolha. A regra de «Mudanças entretanto» foi adoptada como proposta, sem objecção.

- **Abrir.** Na revisão da compra, com entrega da plataforma (`PLATFORM`), o comprador pode «Pedir propostas» em vez de pedir confirmação a um só transportador. A oportunidade guarda um snapshot imutável: artigos (oferta, versão, título, quantidade inteira, unidade, categoria), carga, ponto de recolha, destino (endereço e coordenadas) e distância por estrada. Um artigo isolado ou um grupo de transporte partilhado (mesmo vendedor, recolha e destino) abre uma oportunidade. A tarifa automática continua disponível como opção imediata.
- **Quem vê.** os transportadores elegíveis no momento da abertura, pelas mesmas regras das cotações automáticas (aprovados, activos, não suspensos, raio de recolha, distância máxima, categorias e limites de carga), ficam registados na oportunidade e recebem um aviso. Vêem a mercadoria, a quantidade, a carga, o ponto de recolha, o destino arredondado a duas casas decimais, a distância e o prazo, como nos pedidos de confirmação actuais; nunca o comprador, o endereço ou o valor dos produtos.
- **Proposta.** OWNER/TRADER do transportador (ou o próprio) envia um preço em MZN inteiro positivo, sem IVA nem comissão, e as datas previstas de recolha e de entrega. uma proposta activa por transportador; pode substituí-la (nova versão) ou retirá-la enquanto a oportunidade está aberta e não foi escolhida. VIEWER consulta. Gestores não participam. Chave de idempotência em cada envio.
- **Prazos.** As propostas entram durante 24 horas. o comprador pode escolher logo que haja uma proposta e até 24 horas depois do fecho; sem escolha, a oportunidade expira e os transportadores são avisados. O comprador pode cancelar a oportunidade enquanto não escolheu.
- **Escolha.** O comprador vê todas as propostas (preço, datas, nome público e avaliação do transportador quando existir) e escolhe uma. A proposta escolhida torna-se uma cotação CARRIER já confirmada: o preço é o da proposta, a confirmação fica registada como aceite por quem a enviou, e o comprador tem 30 minutos para concluir a compra pelo fluxo existente. Se esse prazo passar, pode voltar a escolher enquanto a janela de escolha estiver aberta. Os outros transportadores são avisados de que não foram escolhidos.
- **Mudanças entretanto.** a escolha usa a versão actual da oferta se o ponto de recolha, a categoria e a unidade não mudaram; o preço dos produtos é sempre revisto no checkout, como hoje. Se a oferta estiver inactiva, sem stock para a quantidade ou com outra origem, a escolha é recusada e o comprador abre nova oportunidade. O transportador tem de continuar aprovado, activo e não suspenso; alterar tarifas ou escalões não invalida uma proposta, porque o preço é o da proposta.
- **Dinheiro.** O pagamento continua `PLATFORM`: o comprador paga produtos e transporte juntos e, depois da recepção e da autorização, do comprador ou automática pelos prazos, o transporte é transferido ao transportador com a operação `TRANSPORT` existente. Num grupo, o preço único divide-se pelos pedidos em proporção ao valor de cada artigo, como no transporte partilhado. Nenhuma proposta reserva stock nem cobra o comprador.
- **Onde aparece.** Comprador: na revisão da compra e no carrinho, com a lista de propostas e o prazo. Transportador: nova secção «Oportunidades» em `/carrier`, com as abertas, as propostas enviadas e o resultado. Avisos internos ao abrir, ao receber proposta, ao escolher, ao não ser escolhido e ao expirar.

### Contratos da fase 2

Rotas comerciais (gestores bloqueados). As do comprador usam a conta pessoal; as do transportador exigem OWNER/TRADER do transportador (ou o próprio) para escrever.

| Rota | Uso |
| --- | --- |
| `POST /api/delivery/freight` | O comprador abre o pedido de propostas com `lines` (oferta, quantidade inteira, versão, carga), destino e `Idempotency-Key`; um pedido pendente por artigo |
| `GET /api/delivery/freight?offerId=` | Pedido pendente do comprador para a oferta; 204 quando não há |
| `GET /api/delivery/freight/{id}` | Vista do comprador: propostas activas, mais baratas primeiro, e cotações da escolha |
| `POST /api/delivery/freight/{id}/cancel` | Cancela antes de escolher |
| `POST /api/delivery/freight/{id}/choose` | Escolhe `bidId`; cria cotações CARRIER já confirmadas, válidas 30 minutos |
| `GET /api/delivery/freight/opportunities` | Oportunidades recebidas pelos transportadores da conta, em páginas de 20, sem comprador nem endereço |
| `PUT /api/delivery/freight/{id}/bids` | Envia (`version` ausente) ou revê a proposta: `carrierId`, `price` inteiro em MZN, `pickupOn`, `deliverBy`, `Idempotency-Key` |
| `POST /api/delivery/freight/bids/{id}/withdraw` | Retira a proposta com `version`, antes da escolha |

A compra continua por `POST /api/orders` ou pelo checkout do carrinho com a cotação escolhida; usá-la conclui a oportunidade na mesma transacção. Escolha e propostas disputam o lock da oportunidade, por isso o preço cobrado é sempre o da proposta em vigor no momento da escolha. V92 cria `freight_opportunities`, `freight_opportunity_items`, `freight_recipients`, `freight_bids`, `freight_quotes` e `freight_requests`. Avisos: ao transportador ligam a `/carrier/opportunities`; ao comprador, à caixa de compra da oferta (`/offers/{id}?freight={id}#comprar`) ou ao carrinho (`/cart?freight={id}`). A expiração é uma tarefa da outbox agendada para o fim da janela de escolha.

Interface: «Pedir propostas» aparece na revisão da compra com entrega, quando há cotações por estrada para o destino, e mostra as propostas, o prazo e a escolha; o carrinho usa o mesmo controlo por artigo. A página «Oportunidades» do escritório do transportador lista os pedidos recebidos, com envio, alteração e retirada da proposta. O pedido de propostas para um grupo de transporte partilhado já é aceite pela API; o carrinho ainda não o oferece.

## Decisões da fase 1

- **Preço.** Mantém-se a tarifa automática: base + preço por quilómetro inteiro sobre distância aproximada pela estrada ([regra](#distâncias-por-estrada-iva-e-comissão)), frete mínimo e confirmação do transportador. O transportador pode definir até dez escalões por peso (por exemplo «Carrinha até 1 500 kg»), cada um com base e preço por km. Uma cotação com peso conhecido usa o escalão mais pequeno que leva a carga; sem peso, ou acima de todos os escalões, usa a tarifa geral. Alterar escalões muda a versão do cadastro, o que obriga a nova cotação e revisão. Não há IVA nem comissão sobre o frete: a comissão continua só nos produtos.
- **Quem gere.** O próprio transportador (pessoa) ou OWNER/TRADER da empresa transportadora gere frota, motoristas, escalões, documentos e atribuições; VIEWER consulta. Não há perfis novos de empresa nesta fase.
- **Motoristas com conta.** O papel de motorista pertence ao Muvi, não ao Keycloak: a conta de serviço continua limitada a mapear `vendedor`. Quem gere o transportador regista o motorista e recebe um código de convite de uso único, válido sete dias, guardado só como hash. O motorista entra com a sua conta pessoal e aceita o código em `/driver/join`. Gestores não podem aceitar convites. Revogar desliga a conta das viagens sem apagar o histórico.
- **O que o motorista vê.** Só as viagens que lhe foram atribuídas, com mercadoria, quantidade, local de recolha, distância, horários e veículo. O endereço e o nome do comprador aparecem só depois do pagamento confirmado, como para o transportador. Não vê preços, pagamentos nem outras viagens.
- **O que o motorista faz.** Regista a recolha (expedição) e a entrega do pedido atribuído e acrescenta eventos de acompanhamento. Não desiste do transporte, não decide fundos e não confirma a recepção pelo comprador.
- **Viagens.** Uma viagem é a reserva CARRIER de um pedido com motorista, veículo, recolha prevista e entrega prevista. Atribuir exige versão, veículo activo do transportador e motorista activo ou convidado; um pedido cancelado, recebido, em disputa ou com desistência não aceita atribuições. Cada pedido tem no máximo uma viagem.
- **Código de entrega.** Depois do pagamento confirmado, o comprador vê no pedido um código de quatro dígitos. Quem entrega pode introduzi-lo ao registar a entrega; o código certo fica como prova («entrega confirmada com código»). Ao quinto erro, o código fica bloqueado e a entrega só pode ser registada sem código. O código **não** confirma a recepção nem autoriza transferências: essas cabem ao comprador ou, sem resposta, aos prazos automáticos.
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
| `GET /api/fleet/driver/trips` | Viagens atribuídas ao motorista, em páginas de 20, com `distanceKm` e sem preços |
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

- **Distância por estrada.** O preço do frete (tarifa geral, escalões e entrega própria por distância), o limite de distância máxima do transportador e os km do acompanhamento usam a distância aproximada pela estrada entre o ponto de recolha e o destino, calculada por um servidor OSRM próprio com o mapa de Moçambique do OpenStreetMap. O cálculo não envia coordenadas para fora da infraestrutura; o mapa do destino, se for aberto, vem de um serviço externo (ver abaixo). O km arredonda-se para cima como antes. O raio de recolha (base do transportador até ao ponto de recolha) e a pesquisa por raio do mercado e das procuras continuam em linha recta, porque são filtros aplicados na base antes de paginar.
- **Sem serviço de rotas.** Em produção, sem `MUVI_ROUTING_URL` ou com o OSRM indisponível, as opções de entrega calculadas por distância não são oferecidas e a página de cotações indica-o; o levantamento continua disponível. Nunca se inventa uma distância por estrada. Nos perfis `local` e `test`, sem OSRM configurado, usa-se a linha recta como aproximação de desenvolvimento, identificada como tal.
- **Quilómetros e valor visíveis.** O comprador vê a distância entre a recolha e o destino junto do preço do transporte ao escolher e confirmar o transporte, nas propostas de frete, no pedido e no acompanhamento. O transportador vê os mesmos valores nas cargas a confirmar, nos convites (`GET /api/orders/transport-offers` inclui `distanceKm`), nas entregas e nas viagens. São os da cotação guardada: não mudam depois da compra. O preço arredonda os quilómetros para cima. O motorista vê só a distância.
- **Destino longe da estrada.** O OSRM encosta qualquer ponto à estrada mais próxima. Se o destino ficar a mais de 2000 m dela (`MUVI_ROUTING_MAX_OFFSET_M`), não há preço por distância, venha o ponto do mapa, do GPS, de uma referência ou de coordenadas escritas: a página de cotações oferece só o levantamento e explica-o, e o transporte partilhado e os pedidos de propostas são recusados com a mesma mensagem. O desvio aceite não se soma aos km cobrados. O acompanhamento não aplica este limite, porque o motorista pode estar fora da estrada.
- **Destino no mapa.** Na revisão da compra (compra directa, carrinho e aceitação de proposta), o cartão «Destino» diz de onde vem o ponto: mapa, dispositivo, centro aproximado de uma referência ou ainda por marcar. «Marcar no mapa» abre uma janela quase do tamanho do ecrã (ecrã inteiro no telemóvel), com o pino fixo ao centro; «Maximizar» ocupa a página toda e «Repor tamanho» volta atrás, sem mudar o ponto. Um toque leva o pino para esse sítio e, enquanto não se vêem as ruas, aproxima o mapa. O mapa usa-se logo que a primeira parte chega; a cotação só muda ao confirmar com «Usar este ponto», disponível a partir do zoom 14 e com a zona à vista carregada. O mapa usa-se por toque, rato ou teclado e, se falhar, a compra segue pela referência.
- **Localização do dispositivo.** Escolher «Usar localização actual» obtém-na logo, com a autorização do navegador e o GPS em alta precisão: fica a melhor posição, assim que a margem é de 20 m ou menos, ou 5 segundos depois da primeira resposta. O ecrã diz a margem de erro e, acima de 100 m, avisa que o dispositivo só indica a zona e pede o local certo. O mapa abre com o pino na posição do dispositivo quando ainda não há ponto nem referência; havendo, respeita-os e só vai à posição com «A minha localização». Uma posição vaga abre o mapa mais afastado, sem deixar confirmar até aproximar, e mexer no mapa anula a posição que ainda não chegou. O navegador só dá a localização em HTTPS ou em `localhost`.
- **Ponto do endereço.** Cada endereço guardado pode ter um ponto privado, marcado em `/account/addresses` ou na compra com «Guardar este ponto no endereço». Editar o nome, o contacto ou as instruções conserva-o; mudar província, cidade ou endereço retira-o, com aviso.
- **Serviço de mapas.** `MUVI_MAP_STYLE_URL` (no frontend, `MAP_STYLE_URL`) indica o estilo MapLibre, só por HTTPS; vazio esconde o mapa. Com o OpenFreeMap (`https://tiles.openfreemap.org/styles/liberty`, gratuito, sem chave nem garantia de serviço), o navegador envia-lhe o endereço IP e a zona aberta (a do dispositivo, se o mapa abrir nela), só depois de o comprador abrir o mapa, e o ecrã avisa antes. A morada escrita, a conta e o pedido não são enviados.
- **Coordenadas dos pedidos.** Ficam na cotação guardada e não são devolvidas em nenhuma resposta de pedidos.
- **Snapshots.** Cotações e pedidos guardam a distância usada; pedidos e cotações anteriores mantêm a distância em linha recta com que foram revistos.
- **Acompanhamento.** Cada posição guarda a distância por estrada que falta até ao destino, calculada quando é recebida. Se o OSRM falhar nesse momento, a distância restante estima-se pela linha recta na proporção entre a distância da cotação e a linha recta total, e o ecrã identifica a base («por estrada» ou «em linha recta»).
- **IVA e comissão só para vendedores.** O vendedor (e a gestão) vê o valor dos produtos com IVA, a taxa e o valor do IVA, a comissão estimada da Muvi (`MUVI_COMMISSION_RATE`, HALF_UP sobre o valor dos produtos, como na transferência) e o valor a receber. O comprador e o transportador não vêem esta decomposição. A taxa de IVA passa a ficar no snapshot de preço dos pedidos novos; pedidos anteriores e compras por proposta negociada não mostram a decomposição do IVA.
