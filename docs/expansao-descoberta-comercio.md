# Expansão de descoberta e comércio

Execução autorizada em oito etapas, por esta ordem. Cada etapa exige implementação, testes de comportamento, validação de integração/interface, documentação e commits nos repositórios afectados antes de iniciar a seguinte.

1. Pesquisas guardadas e avisos de novas ofertas/procuras, incluindo compatibilidade com produtos do vendedor.
2. Acompanhamento de preços/disponibilidade e alertas privados de stock baixo/validade para vendedores.
3. Filtros públicos por tamanho, cor e capacidade, antes da contagem/paginação.
4. Importação CSV de produtos, variantes e stock, com pré-visualização validada e confirmação explícita.
5. Indicadores de visualizações, contactos, carrinho, compras, pesquisas sem resultados e abandono.
6. Escalões de preço por quantidade com revisão explícita e preservação de snapshots.
7. PDF privado de resumo/condições e preparação/entrega dos pedidos existentes.
8. PWA instalável, recuperação de rascunhos e consulta de conteúdo público previamente carregado; decisões comerciais exigem ligação e revisão actual.

## Etapa 1 — contrato

As pesquisas são privadas da conta pessoal, até 50 não removidas, com nome, alvo OFFERS/DEMANDS, filtros, estado activo/pausado, versão e instante de activação. Criar exige comprador para ofertas ou vendedor para procuras, chave idempotente sobre todo o conteúdo e bloqueio da conta. Gestores não gerem subscrições comerciais. Pausar, retomar e remover exigem versão; retomar começa nos anúncios publicados depois dessa activação. Remover conserva um recibo inactivo para impedir recriação por reenvio antigo. A pesquisa conserva os filtros efectivos submetidos; nomes, critérios e localização de pesquisa não são públicos.

Novas publicações gravam tarefas de descoberta na mesma transacção. O worker percorre subscrições em lotes de cem, com continuação durável e deduplicação por pesquisa/anúncio. Não avisa sobre anúncios anteriores à activação, anúncios próprios, pausados/suspensos, procuras encerradas/expiradas, nem sobre subscrições pausadas/removidas. Reutiliza FTS/aproximação e filtros no PostgreSQL sobre o anúncio concreto, sem depender dos 200 resultados recentes. A opção de compatibilidade para vendedores exige uma oferta activa autorizada com categoria/unidade/subcategoria compatíveis e stock suficiente para a quantidade mínima. Volta a verificar permissões de empresa e restrições antes de criar o aviso.

Avisos internos têm ligação ao anúncio; email/SMS continuam sujeitos ao opt-in e contacto confirmado existentes, sem activar fornecedores. Criar um aviso nunca publica propostas nem reserva stock ou inicia compras. Todas as interfaces novas têm seis idiomas e RTL.

### Etapa 1 concluída

V52 aplicada sem recriar dados. `verify` passou com 236 testes (28 específicos de PostgreSQL ignorados em H2); depois, o teste adicional de continuação passou com os sete cenários específicos. A suite PostgreSQL final passou com os 237 testes, sem omissões, numa base nova removida após sucesso. Foram verificadas privacidade, papéis, versões, pausa/retoma/remoção, idempotência, filtros exactos, compatibilidade, revogação de negociação e envio para 105 subscrições com limite de 50 por conta. A prioridade da fila financeira foi preservada na regressão completa.

Frontend: lint, tipos, seis ficheiros de testes unitários e build Webpack passaram. Passaram os 15 cenários de navegador de pesquisas guardadas, procuras, papéis e idiomas; interface inspeccionada em 1440/390 px. Avisos ligam às ofertas e ao novo detalhe público de procura. Serviços locais existentes e fornecedores desligados foram preservados.
