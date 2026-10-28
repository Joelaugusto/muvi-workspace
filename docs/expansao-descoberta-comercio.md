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

## Etapa 2 — contrato

Acompanhar uma oferta é uma decisão explícita da conta pessoal, independente dos favoritos. Até 200 acompanhamentos activos, com redução de preço e regresso da disponibilidade configuráveis. Novos acompanhamentos começam no estado actual, sem avisos retroactivos; alterações usam versão e reenvio idêntico recupera a revisão já gravada. Uma descida compara com o último preço público observado; disponibilidade significa oferta activa e stock não expirado suficiente para o mínimo. Avisos observam o estado actual confirmado, evitando anunciar alterações já revertidas antes do processamento. Pausas/suspensões não originam avisos de preço; remover interrompe o acompanhamento.

Vendedores próprios e membros OWNER/TRADER podem configurar por oferta um limite inteiro de stock baixo e um horizonte de validade de 1 a 90 dias. VIEWER e gestores não configuram alertas comerciais. A gestão de empresas é novamente verificada antes do envio. O aviso de stock baixo ocorre ao entrar no limite; volta a ser elegível depois de recuperar stock. Cada lote com saldo recebe um aviso de proximidade da validade por acompanhamento/data de validade, sem duplicação nos reintentos. Lotes expirados são excluídos da disponibilidade; reservas incertas e decisões financeiras mantêm-se.

Preço/estado e movimentos de stock gravam sinais na outbox na mesma transacção. Um varrimento durável por minuto cobre a passagem dos dias e recupera sinais; percorre acompanhamentos em lotes de cem. Bloqueios por acompanhamento e IDs estáveis dos avisos impedem duplicação; a revisão das observações é separada da versão de configuração para não criar conflitos artificiais na interface. Tarefas de alertas têm prioridade inferior às operações financeiras. Avisos internos/externos mantêm os canais e consentimentos existentes.

### Etapa 2 concluída

V53/V54 guardam configurações, moeda e observações separadas. `verify` passou com 241 testes (28 específicos de PostgreSQL ignorados em H2); os 241 passaram no PostgreSQL isolado, sem omissões. Quatro cenários específicos verificam preço exacto, reservas/libertação reais com pedidos, regresso de disponibilidade, stock baixo, validade, permissões, versões/reenvios, privacidade, remoção e observações concorrentes sem duplicação.

Lint, tipos, seis ficheiros unitários e build Webpack passaram. Os seis cenários de navegador de alertas, pesquisas guardadas e variantes passaram em 1440/390 px; os formulários de comprador/vendedor foram inspeccionados visualmente. Acompanhamentos de teste foram interrompidos, ofertas de teste pausadas e pedidos de teste cancelados, preservando os históricos. Nenhuma operação financeira real foi iniciada.

## Etapa 3 — contrato

O Mercado aceita `size`, `color` e `capacity` opcionais, até 24 caracteres por valor, normalizados como as opções publicadas (Unicode NFKC e espaços), com comparação exacta sem distinguir maiúsculas/minúsculas. Combinar opções exige a mesma oferta concreta; não mistura combinações de um produto. Ofertas antigas sem variante continuam visíveis sem esses filtros e são excluídas quando uma opção é exigida. Todos os filtros, disponibilidade, moderação, FTS e ordenação são aplicados na base antes da contagem/paginação.

A interface expõe os três campos nos filtros adicionais, conserva os valores submetidos na continuação e ignora respostas antigas. Guardar uma pesquisa conserva também estas opções. A identidade das pesquisas antigas sem filtros de variante mantém-se para recuperar reenvios idempotentes anteriores à extensão do contrato.

### Etapa 3 concluída

Normalização partilhada entre publicação e pesquisa, índices PostgreSQL V55 e filtros na base antes da contagem/paginação. Pesquisas guardadas conservam as opções e a identidade anterior sem opções. `verify`: 245 testes, 28 próprios de PostgreSQL ignorados em H2; os 245 passaram na base PostgreSQL isolada. Lint/tipos, seis ficheiros unitários, build Webpack e Compose válidos. Dezasseis cenários E2E passaram: filtros adicionais/variantes, paginação, falhas/respostas antigas, pesquisas guardadas e compra de variantes, incluindo 1440/390 px. Capturas desktop/telemóvel inspeccionadas; dados de teste desactivados sem apagar históricos.

## Etapa 4 — contrato

Importação privada por vendedor pessoal, até 200 registos e 512 KiB UTF-8, separador vírgula, aspas RFC 4180 e cabeçalhos fechados. Um modelo descarregável identifica as colunas. `CREATE` agrupa novas ofertas pelo `product_key`, com dados de produto/condições iguais e até 50 combinações únicas; uma oferta simples usa uma única linha sem opções. `RESTOCK` adiciona um lote identificado a uma oferta existente própria ou de empresa com permissão de negociação, com quantidade positiva, local e validade opcional. Não substitui saldos nem reservas existentes.

A pré-visualização normaliza valores e apresenta erros por registo/coluna, sem alterar produtos ou stock. Confirmação exige ID privado, fingerprint e versão da pré-visualização imutável de 24 horas; qualquer erro impede todo o lote. Revalida papel, propriedade, restrições e conflitos de lotes, bloqueia conta/ofertas por ordem estável e grava tudo numa transacção. A confirmação é idempotente por pré-visualização, incluindo após resposta perdida; mantém recibo com IDs criados e movimentos existentes. Limite de vinte pré-visualizações pendentes por conta; elimina pendentes expiradas ao criar outra. Pedidos, fundos e reservas não são alterados.

Referências de fluxo: [CSV da Shopify](https://help.shopify.com/en/manual/products/import-export/using-csv); leitura RFC 4180 com [Apache Commons CSV 1.14.1](https://commons.apache.org/proper/commons-csv/), sem executar células nem obter URLs de ficheiros remotos.

Pré-visualizações pendentes podem ser descartadas pelo próprio autor; recibos confirmados não são removidos. CREATE tem semântica de criação: uma nova pré-visualização confirmada cria novos produtos, mesmo que o ficheiro seja igual. Reposições usam RESTOCK e código único de lote.

### Etapa 4 concluída

V56 conserva pré-visualizações e recibos privados; Commons CSV 1.14.1 lê aspas, vírgulas, BOM e cabeçalhos com validação. Cinco cenários de integração cobrem ausência de efeitos na pré-visualização, atomicidade, precisão, permissões, isolamento, reposições/confirmacões concorrentes, conflitos posteriores, chaves, limites, ficheiros ambíguos e descarte. `verify`: 250 testes, 28 PostgreSQL ignorados em H2; os 250 passaram no PostgreSQL isolado. Lint/tipos, seis ficheiros unitários, build Webpack e Compose passaram. Os dois percursos CSV desktop/telemóvel passaram, incluindo modelo, erro por coluna, descarte, recuperação, confirmação e reposição; os dois percursos de variantes também passaram. Capturas finais com preço/mínimo e tabela móvel inspeccionadas. Ofertas de teste foram pausadas.

## Etapa 5 — contrato

Indicadores privados por oferta e vendedor/empresa autorizado, incluindo ofertas pausadas, com paginação de vinte e período de até 90 dias em Africa/Maputo. Visualizações são observações aproximadas do navegador, deduplicadas por identificador aleatório diário/oferta; não guardam IP, contactos nem identidade da conta. Contactos contam conversas iniciadas; adições ao carrinho contam novas entradas efectivas, excluindo reenvios e alterações de quantidade. Pedidos e compras pagas usam os históricos comerciais confirmados do servidor, preservando reembolsos e snapshots. Os contadores representam acontecimentos do período, sem inferir uma taxa de conversão entre populações diferentes.

Abandono mostra adições sem pedido nas 24 horas seguintes (apenas depois de completar essa janela) e pedidos expirados sem pagamento confirmado. Não infere intenção nem cancela operações. Visualizações/carrinhos começam na activação da instrumentação; o painel indica esse instante. Pesquisas sem resultados são registadas pela pesquisa pública efectiva na primeira página, sem localização/conta, apenas texto normalizado composto por letras/espaços até 100 caracteres e categoria canónica; omite números, emails e outros caracteres. O painel apresenta apenas grupos com pelo menos três observações. Observações públicas e episódios de carrinho conservam-se até 90 dias; históricos comerciais não são removidos.

### Etapa 5 concluída

V57 guarda observações deduplicadas, pesquisas agregadas, episódios efectivos de carrinho e o início da instrumentação, com retenção própria de 90 dias. Seis testes de integração verificam privacidade, visitas próprias/pausas, concorrência, paginação global, variantes parciais, pesquisas sem contactos, limites/retenção e funil real com conversas, carrinhos, pagamento simulado e relógio controlado para completar 24 horas. `verify`: 256 testes, 28 PostgreSQL ignorados em H2; os 256 passaram no PostgreSQL isolado. Lint/tipos, seis ficheiros unitários, build Webpack e Compose válidos. Os dois percursos completos dos indicadores passaram em desktop/telemóvel, incluindo cookie HttpOnly, DNT e recusa de vendedor alheio; sete regressões de variantes/i18n passaram. Capturas finais inspeccionadas; títulos longos quebram sem alargar a página. Instrumentação não inicia pagamentos nem altera snapshots ou históricos comerciais.

## Etapa 6 — contrato

Cada oferta/variante pode ter até dez escalões de preço em MZN. Quantidades inteiras estritamente crescentes acima do mínimo da oferta; preços positivos exactos e estritamente decrescentes abaixo do preço base. O último escalão atingido aplica o preço unitário a todas as unidades dessa oferta, sem somar variantes nem produtos. Sem escalões mantém-se o preço base. Gestão exige vendedor/negociador autorizado, versão, bloqueio da oferta e reenvio idêntico da revisão anterior; alterações incompatíveis de preço base/mínimo são recusadas até ajustar os escalões explicitamente.

A oferta pública apresenta a tabela e o preço da quantidade escolhida. A revisão antes da compra obtém preço/condições actuais e uma identidade da oferta, configuração, comprador e quantidade; alterações posteriores exigem nova revisão. Compras directas com escalões exigem essa revisão. O carrinho integra o preço aplicado na revisão já existente e conserva confirmação integral/idempotente. Propostas mantêm preços negociados; quando o preço de uma nova proposta é omitido, usa o escalão actual da quantidade, conservando o snapshot a partir daí.

Pedidos novos conservam preço exacto, quantidade e snapshot imutável do preço base, mínimo do escalão aplicado e versão de configuração. Mudanças posteriores não alteram compras, reservas, cobranças ou condições negociadas. Ofertas e pedidos antigos continuam legíveis; a API antiga sem revisão permanece compatível apenas quando não há escalões. Não inicia pagamentos automaticamente.

Modelo de aplicação por quantidade: [preços por volume da Shopify](https://help.shopify.com/en/manual/b2b/catalogs/quantity-pricing).

### Etapa 6 concluída

V58 guarda configurações/snapshots e V59 impede alterações ao snapshot no PostgreSQL. Seis cenários de integração e dois de domínio verificam preços exactos sobre todas as unidades, limites/moeda, propriedade, versões/reenvios, alterações concorrentes, revisão desactualizada, checkout atómico/idempotente, propostas preservadas e imutabilidade no PostgreSQL. `verify`: 264 testes, 29 próprios de PostgreSQL ignorados em H2; os 264 passaram no PostgreSQL isolado. Lint/tipos, sete ficheiros unitários (incluindo quantidades acima de 2^53), build Webpack e Compose válidos. Os dois percursos de volume em 1440/390 px e quatro regressões de variantes/transporte passaram. Capturas do resumo revisto inspeccionadas; os pedidos de teste foram cancelados e apenas os seus artigos removidos dos carrinhos, preservando dados existentes.

## Etapa 7 — contrato

Dois PDF privados por pedido: `summary` com resumo/condições comerciais e `preparation` com guia de preparação/entrega. Participantes e membros com consulta autorizada podem descarregar; gestores usam apenas a rota operacional. UUID conhecido não concede acesso. As respostas são anexos application/pdf com cache privado desactivado, sem ficheiros públicos nem URLs de uploads.

Valores, produto/variante, unidade, quantidade, endereço, condições, transporte e escalão aplicado vêm exclusivamente dos snapshots do pedido; nomes de participantes usam os registos actuais com IDs estáveis. O estado e a data de emissão identificam a consulta actual, sem inventar recepção, pagamento ou expedição. A guia não altera logística/fundos e adapta as instruções ao estado. Pedidos antigos sem transporte/escalão continuam disponíveis. Seis idiomas para rótulos, MZN e Africa/Maputo; conteúdo dos utilizadores mantém-se.

Renderização Java com Apache FOP 2.12 e fontes Noto incluídas/licenciadas, suporte a escrita árabe/indiana e CJK, paginação e fontes incorporadas. Recursos apenas do classpath, XML escapado e resolução externa bloqueada; não consulta produtos actuais nem executa URLs dos campos. Os PDF são gerados após autorização, sem guardar cópias públicas. Validação inclui extracção e inspecção visual com Poppler.

### Etapa 7 concluída

API com duas descargas privadas por pedido e rotas separadas para participantes/gestão. Fontes Noto licenciadas incorporadas, rótulos nos seis idiomas, selecção explícita por escrita e RTL; os documentos conservam valores exactos e os snapshots, sem consultar o catálogo actual. Cinco testes novos cobrem isolamento, gestão, idiomas fechados, alterações posteriores, paginação de condições extensas, caracteres mistos e valores acima de 2^53. `verify`: 269 testes, 29 PostgreSQL ignorados em H2; os 269 passaram no PostgreSQL isolado. Lint/tipos, sete ficheiros unitários, build Webpack e Compose passaram. As duas descargas em 1440/390 px e sete regressões de volume/i18n passaram; PDFs renderizados com Poppler e capturas de desktop/telemóvel inspeccionadas. Pedidos de teste cancelados e ofertas pausadas.

## Etapa 8 — contrato

PWA instalável por manifesto/ícones e service worker no mesmo domínio, com HTTPS em produção (localhost para desenvolvimento). A instalação é iniciada pelo utilizador; oferece instruções quando o navegador não expõe um diálogo de instalação. Mantém navegação normal e seis idiomas/RTL.

Sem ligação, uma página pública própria permite consultar cópias de até quarenta ofertas/procuras abertas anteriormente, por sete dias, com data de carregamento e indicação explícita de desactualização. Apenas campos públicos seleccionados; obtém-os por GET anónimo, sem cookies/tokens. Não guarda HTML autenticado, pesquisas, localização do visitante, documentos, mensagens ou APIs privadas. Cache estático limitado à página offline e aos seus recursos. Remoção explícita das cópias públicas e limpeza de versões antigas. Nunca enfileira nem repete mutações, compras ou pagamentos; exige ligação, revisão e confirmação existentes.

Rascunhos de publicação de oferta/variantes e procura guardam campos de texto neste navegador, por conta autenticada e até sete dias. Excluem ficheiros, cookies e tokens, respeitam limites e falhas/quota do armazenamento; fotografias precisam de nova selecção. Recuperação explícita e sem publicar automaticamente, com nova validação do servidor. Logout limpa rascunhos e mudar de conta remove os das restantes contas. Um envio de resultado desconhecido fica identificado para consulta dos anúncios antes de descartar/recomeçar; não é reenviado automaticamente após recarregar. Compras, pagamentos e negociações não usam rascunhos locais.

Referência: [base de PWA](https://web.dev/learn/pwa/getting-started), guia de PWA incluído no Next.js 16.3.8. Sem background sync de operações comerciais.

A recuperação conserva categoria, localização e combinações de variantes. Uma empresa sem permissão actual exige nova escolha explícita do vendedor; não passa implicitamente para a conta pessoal. Logout cancela gravações pendentes no separador actual e nos restantes.

### Etapa 8 concluída

Manifesto/ícones de instalação, worker com obtenção anónima e cache público limitado, página offline independente e rascunhos privados de ofertas/variantes e procuras. Testes de comportamento começaram com falhas de isolamento/limites e detectaram regravação após logout e a empresa indisponível; as correcções cancelam gravações pendentes em todos os separadores e exigem nova escolha de vendedor.

Lint/tipos, dez ficheiros unitários e build Webpack passaram. Os 31 percursos E2E finais passaram: seis cenários PWA/rascunhos (1440/390 px, seis idiomas/RTL, cache anónimo sem identidades privadas, conteúdo escapado, navegação privada offline sem cache, ausência de compras/pagamentos, recuperação de variantes/localização/categoria, resultado desconhecido sem reenvio, logout entre separadores, quota e instalação sem diálogo, empresa indisponível), mais regressões de procura, publicação/variantes, preços por volume, transporte, documentos, identidade e navegação. Capturas finais de desktop/telemóvel e RTL inspeccionadas. Compose válido. Esta etapa só altera o frontend; a API conserva a suite de 269 testes e a validação PostgreSQL da etapa 7.

As oito etapas estão concluídas, com commits separados nos repositórios afectados. Fontes, snapshots, permissões, reservas, idempotência e decisões financeiras existentes preservados. Compras e pagamentos continuam a exigir ligação/revisão/confirmacão; não foram activados novos fornecedores externos.
