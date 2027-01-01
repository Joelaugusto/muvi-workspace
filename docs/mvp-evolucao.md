# Evolução funcional do MVP

## Critérios e funcionalidades desta etapa

A evolução mantém o monólito modular, Clean Architecture, DDD, JPA, TDD, autorização por participante, precisão monetária, snapshots e pagamentos simulados. A implementação anterior concentrava-se no primeiro percurso de compra; esta etapa amplia as ferramentas usadas diariamente.

| Critério existente | Evolução |
| --- | --- |
| Anúncios, preços e condições | Gestão das próprias ofertas, edição com controlo de versão, pausa e reactivação |
| Disponibilidade, lotes e reservas | Lotes com código, localização e validade, reposição, ajustes justificados e movimentos auditáveis |
| Propostas e negociação | Preço e condições próprios, contraproposta do comprador, acordo do vendedor, rejeição e retirada |
| Condições acordadas | Pedido criado com o preço e as condições da proposta aceite |
| Entrega e comprovativos | Histórico persistente das transições e conversa privada com anexos por pedido |
| Várias categorias e JSONB validado | Campos específicos por categoria e validação de formato dos atributos |
| Operação e tarefas persistentes | Inspecção de tarefas falhadas e reactivação auditada pelo operador |
| Pessoas e organizações | Painel comercial com compras, vendas, prioridades e acesso por organização |

## Regras adoptadas

- Preserve um vendedor e uma oferta por pedido.
- A proposta cobre a quantidade integral da procura por omissão. O vendedor pode indicar explicitamente um lote parcial com uma quantidade inteira inferior à solicitada. A aceitação cria um único pedido pela quantidade acordada e encerra a procura e as propostas concorrentes. A validade opcional limita a aceitação e a negociação, até ao prazo da procura. O comprador revê o transporte no checkout. A modalidade e o prazo indicados pelo vendedor constam das condições propostas. Os anexos são privados e acessíveis aos participantes autorizados.
- Copie as condições da proposta para o pedido; alterações posteriores da oferta não alteram esse acordo.
- Exija confirmação do vendedor para aceitar uma contraproposta feita pelo comprador.
- Encerre propostas concorrentes quando uma proposta for aceite e não aceite propostas rejeitadas ou retiradas.
- Permita fechar uma procura própria sem apagar propostas ou pedidos existentes.
- Reserve lotes com validade mais próxima primeiro; use data de criação e ID para desempatar.
- Considere a validade até ao fim do dia indicado em Africa/Maputo; exclua lotes expirados de novas reservas.
- Preserve uma reserva existente mesmo que o lote expire durante uma cobrança pendente.
- Impeça ajustes que reduzam o stock abaixo das reservas existentes.
- Exija razão e actor nos ajustes manuais, mantendo um histórico de movimentos.
- Preserve as reservas existentes ao migrar do saldo agregado para lotes.
- Pause apenas novas compras e propostas; preserve o processamento dos pedidos existentes.
- Verifique versão ao editar condições de uma oferta para impedir alterações perdidas.
- Permita VIEWER consultar os novos painéis e históricos; mantenha mutações comerciais reservadas a OWNER/TRADER.
- Preserve mensagens e eventos do pedido; permita anexos privados aos participantes e ao operador.
- Reutilize chaves de idempotência nos envios e rejeite a mesma chave com conteúdo diferente.
- Registe actor e justificação nas reactivações de tarefas; não reactive tarefas já concluídas.
- Mantenha os canais financeiros simulados e a autorização após a recepção, do comprador ou automática pelos prazos documentados.

## Percursos disponíveis

- Abra `/dashboard` para consultar totais de compras e vendas, fundos ainda retidos, prioridades e procuras do participante escolhido.
- Abra `/my-offers` para pesquisar ofertas activas ou pausadas, editar condições, adicionar lotes e corrigir contagens com justificação.
- Abra `/demands` e escolha “As minhas procuras” para consultar também necessidades encerradas. Envie uma proposta com preço e condições próprios, negocie e aceite o acordo para criar o pedido.
- Abra os detalhes em `/orders` para filtrar compras/vendas, consultar transições e enviar mensagens com imagens ou PDF privados.
- Os avisos de pedidos, pagamentos, entregas e mensagens de pedido abrem o detalhe em `/orders?order={id}`. Os links antigos `/orders/{id}` continuam a funcionar. A API verifica o acesso ao pedido mesmo quando ele fica fora da primeira página.
- Abra `/operations` com a role `operator` para consultar pedidos, comprovativos e conversas, decidir disputas e repetir tarefas com falha.

## Contratos HTTP acrescentados

| Recurso | Operação |
| --- | --- |
| `GET /api/orders/dashboard?participantId=…` | Totais de todos os pedidos e até 200 pedidos recentes; acesso por participante |
| `PATCH /api/offers/{id}` | Preço, mínimo, localização e condições; exija `version` |
| `POST /api/offers/{id}/status` | Pausa/reactivação com `version` |
| `GET /api/offers/{id}/inventory` | Saldo e lotes, incluindo stock expirado separado da disponibilidade |
| `POST /api/offers/{id}/inventory/lots` | Reposição com código, local, validade opcional, quantidade e `Idempotency-Key` |
| `POST /api/offers/{id}/inventory/lots/{lotId}/adjust` | Variação, motivo e `Idempotency-Key`; não consuma reservas |
| `GET /api/offers/{id}/inventory/movements` | Até 200 movimentos recentes |
| `GET /api/catalog/attribute-schemas` | Campos opcionais por categoria e formatos de data/peso |
| `GET /api/demand/mine?participantId=…` | Até 200 procuras próprias abertas/encerradas |
| `POST /api/demand/{id}/proposals` | Proposta com preço e condições opcionais, quantidade parcial autorizada, validade de 1, 7 ou 15 dias, anexo privado e chave de idempotência |
| `POST /api/demand/proposals/{id}/{counter,agree,withdraw,reject}` | Negociação com `version`; contraproposta inclui preço, condições e mensagem |
| `GET /api/demand/proposals/{id}/history` | Histórico privado de revisões |
| `POST /api/demand/{id}/close` | Encerramento pelo comprador |
| `GET /api/orders/{id}/history` | Até 500 eventos/mensagens recentes, ordenados cronologicamente |
| `POST /api/orders/{id}/messages` | Mensagem, anexo privado opcional e `Idempotency-Key` |
| `GET /api/operator/orders/{id}/case` | Pedido, comprovativos e histórico para consulta operacional |
| `GET /api/operator/jobs` | Até 200 tarefas pendentes, prioritariamente as que falharam |
| `POST /api/operator/jobs/{id}/retry` | Motivo obrigatório; preserve registo do operador e tentativas anteriores |

## Persistência e migração

V6 introduz versões de ofertas/propostas, lotes, alocações por pedido, movimentos e históricos. O saldo existente torna-se o lote `INICIAL`, incluindo as reservas não pagas ou com confirmação pendente. Propostas anteriormente aceites usam as condições do pedido existente; propostas ainda pendentes recebem as condições disponíveis no momento da migração.

Pedidos e propostas anteriores recebem um evento `IMPORTED`, com a data de migração. Esse evento não reconstrói acontecimentos anteriores. V7 protege os registos de stock, pedidos, propostas e recuperação de tarefas contra UPDATE/DELETE no PostgreSQL. V8 conserva a identidade do pedido HTTP da proposta para permitir reenvios mesmo depois de alterar o preço da oferta.

Os totais comerciais usam agregações SQL exactas sobre todos os pedidos do participante. Os volumes excluem cancelamentos; fundos retidos excluem transferências concluídas e incluem reembolsos pendentes. As prioridades são derivadas dos últimos 200 pedidos; não são contagens globais de alertas. Campos de catálogo permanecem opcionais. A categoria Outros admite atributos adicionais; produtos antigos continuam legíveis.

## Validação

As novas regras foram escritas com testes de comportamento em falha antes da implementação. A suite cobre autorização, versões, snapshots negociados, idempotência, alocação por validade, expiração durante cobrança pendente, ajustes, históricos privados e recuperação auditada.

Resultados: 51 testes passaram no PostgreSQL, sem falhas nem testes ignorados. O `./mvnw verify` em H2 passou com 49 testes e ignorou apenas as duas verificações específicas dos triggers PostgreSQL. Passaram três testes unitários do frontend, seis percursos Playwright com Keycloak/API/MinIO reais, ESLint, TypeScript, build Webpack, empacotamento do JAR, validação do Compose e verificação de whitespace nos dois repositórios. Os painéis de gestão e comercial foram inspeccionados em desktop e telemóvel. Pagamentos continuam simulados; não foram acrescentados financiamento, contratos recorrentes ou optimização de rotas, funcionalidades posteriores previstas no documento.

A etapa seguinte está documentada em [compras, logística e relatórios](mvp-experiencia.md), incluindo favoritos, endereços, recompra, acompanhamento logístico e relatórios por período.

## Paginação de pedidos na gestão

A gestão consulta todos os pedidos em páginas de 20, por reserva mais recente e ID estável para desempate. O total abrange todos os pedidos, sem o limite anterior de 500. A navegação mantém o detalhe, os snapshots e as permissões exclusivas de gestor/operator. Uma falha conserva a página anterior e permite repetir a consulta. O resumo pode omitir a lista antiga de pedidos para evitar carregar dados duplicados. Disputas e tarefas mantêm os limites identificados existentes.

## Hierarquia do catálogo

`GET /api/catalog/category-tree` disponibiliza as 16 categorias e 81 subcategorias. A classificação opcional passa pelos produtos, ofertas e procuras; a pesquisa combina pai/filho com texto, raio e ordenação na base. As propostas para uma procura com subcategoria exigem uma oferta da mesma subcategoria. Os registos anteriores mantêm filho nulo e ficam visíveis no pai; os snapshots comerciais não são alterados. V21/V22 acrescentam persistência e projecção pública de pesquisa.
