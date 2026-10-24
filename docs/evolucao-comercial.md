# Evolução comercial — seis etapas

Pedido do utilizador: implementar as seis prioridades e criar commits entre etapas.

1. Privacidade das avaliações antigas — concluída. Manter o contrato de lista, removendo identificadores privados; testar leitura pública.
2. Moderação — concluída. Anúncios e vendedores, motivo, contestação e histórico; pedidos e fundos existentes preservados.
3. Entrega no checkout — levantamento/entrega, custo visível e snapshot financeiro exacto; política de tarifa em clarificação.
4. Devoluções e trocas — pedido, evidências, resposta e gestão; política em clarificação, sem novas transferências automáticas.
5. Conversa antes da compra — conversa privada ligada à oferta, participantes autorizados, mensagens e notificações duráveis.
6. Evolução das avaliações — resposta do vendedor e denúncia de comentários, preservando a avaliação original e privacidade.

Cada etapa inclui testes das regras, validação apropriada, documentação e commits nos repositórios afectados antes da etapa seguinte. Integrações externas continuam configuráveis e desligadas por omissão. Não acrescentar variantes, pesquisas guardadas ou integrações reais a este pedido.

Etapa 1: teste de regressão confirmou a exposição e passou após a correcção. Verify e PostgreSQL isolado passaram com 170 testes; consulta pública real pelo BFF confirmou apenas os quatro campos públicos. Frontend conserva o contrato consumido.

Actualização da etapa 3: o utilizador pediu tarifa por distância personalizável, preço próprio do vendedor e transportadores cadastrados na plataforma para escolha do cliente. A escolha e o preço devem ser revistos pelo comprador e guardados no pedido. Devoluções/trocas foram confirmadas sem reembolsos automáticos.

## Regras de moderação

Suspensões são decisões explícitas do gestor com motivo, versão e idempotência; o gestor não decide sobre a sua própria actividade. A suspensão de vendedor bloqueia novas publicações e todas as suas ofertas; a de anúncio bloqueia só esse anúncio. A pesquisa exclui suspensos antes de contar/paginar; os links directos mostram indisponibilidade. Pausas voluntárias mantêm-se após repor moderação. Pedidos existentes, mensagens, entregas, recepção e decisões financeiras continuam com os participantes originais. A decisão disputa os locks das ofertas com novas compras. O próprio vendedor ou OWNER da empresa pode contestar uma suspensão; membros autorizados podem consultar o histórico privado. Uma contestação fica pendente até decisão fundamentada do gestor. Não altera fundos, stock ou contas Keycloak.

Etapa 2: 173 testes passaram no PostgreSQL isolado, incluindo concorrência, imutabilidade e preservação de pedidos. Verify, lint/tipos, testes unitários, build Webpack e oito cenários de navegador passaram; moderação inspeccionada em 1440/390 px. Rotas `/operations/moderation` e `/account/moderation`; seis idiomas.
