# Evolução comercial — seis etapas

Pedido do utilizador: implementar as seis prioridades e criar commits entre etapas.

1. Privacidade das avaliações antigas — concluída. Manter o contrato de lista, removendo identificadores privados; testar leitura pública.
2. Moderação — anúncios e vendedores, motivo, contestação e histórico; preservar pedidos e fundos existentes.
3. Entrega no checkout — levantamento/entrega, custo visível e snapshot financeiro exacto; política de tarifa em clarificação.
4. Devoluções e trocas — pedido, evidências, resposta e gestão; política em clarificação, sem novas transferências automáticas.
5. Conversa antes da compra — conversa privada ligada à oferta, participantes autorizados, mensagens e notificações duráveis.
6. Evolução das avaliações — resposta do vendedor e denúncia de comentários, preservando a avaliação original e privacidade.

Cada etapa inclui testes das regras, validação apropriada, documentação e commits nos repositórios afectados antes da etapa seguinte. Integrações externas continuam configuráveis e desligadas por omissão. Não acrescentar variantes, pesquisas guardadas ou integrações reais a este pedido.

Etapa 1: teste de regressão confirmou a exposição e passou após a correcção. Verify e PostgreSQL isolado passaram com 170 testes; consulta pública real pelo BFF confirmou apenas os quatro campos públicos. Frontend conserva o contrato consumido.

Actualização da etapa 3: o utilizador pediu tarifa por distância personalizável, preço próprio do vendedor e transportadores cadastrados na plataforma para escolha do cliente. A escolha e o preço devem ser revistos pelo comprador e guardados no pedido. Devoluções/trocas foram confirmadas sem reembolsos automáticos.
