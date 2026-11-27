# Compras, logística e relatórios

## Confirmação de transporte por terceiros

- Uma cotação de transportadora permite pedir confirmação da carga. O pedido de confirmação não cria uma compra nem reserva stock. O transportador tem até cinco minutos, limitados pela validade da cotação, para aceitar ou recusar. O comprador pode cancelar o pedido de confirmação antes de o usar.
- O transportador vê mercadoria, quantidade, atributos, medidas declaradas, preço e pontos aproximados. Os dados privados de entrega seguem a regra de acesso após pagamento confirmado.
- A confirmação aceite vale para a cotação, a quantidade, a morada e a versão exactas. É consumida uma única vez na transacção que cria o pedido, que volta a validar preço, disponibilidade e stock. Levantamento e entrega própria mantêm o percurso normal.
- Recusa e expiração permitem escolher outra opção e receber uma nova cotação. O preço do frete é o maior valor entre a tarifa calculada e o frete mínimo do transportador. Categoria e medidas declaradas filtram os resultados antes da paginação. Se faltarem medidas, o transportador pode avaliar a carga antes de aceitar.
- Se a transportadora desistir antes da expedição, o comprador e o vendedor são avisados. O pagamento ainda não iniciado e a expedição ficam bloqueados. Para um pedido pago, o comprador pode abrir uma disputa para pedir reembolso pelo fluxo existente. Uma nova contratação é revista numa nova compra, com a tarifa actual.

## Carrinho

O carrinho da interface é guardado no `localStorage` deste navegador, separado por conta autenticada, com até 20 ofertas e quantidades inteiras. Adicionar define a quantidade escolhida, sem acumular reenvios, reservar stock ou chamar a API do carrinho. O contador e os subtotais estimados são actualizados no navegador. Ofertas de demonstração podem aparecer neste carrinho, mas impedem a finalização até serem removidas. A API continua a validar permissões, ofertas próprias, stock, preço e mínimo quando o comprador inicia o checkout.

Uma alteração posterior de preço que faça o subtotal ou total ultrapassar a precisão monetária impede a confirmação, mantendo os artigos consultáveis e removíveis. O valor afectado é `null` na API e aparece como “Acima do limite” na interface, sem arredondar nem apresentar totais parciais.

Ao iniciar a revisão, a interface sincroniza os artigos locais com o carrinho da API usando as versões devolvidas pelo servidor. A revisão apresenta preços e condições actuais e um identificador dessa revisão. Confirmar exige endereço, versão e revisão actual; mudanças posteriores exigem nova revisão. A confirmação cria um pedido por oferta, preservando snapshots e reservas de 15 minutos, sem efectuar pagamentos. Todas as reservas e pedidos do carrinho são criados na mesma transacção: uma falha conserva o carrinho local e não cria compras parciais. Uma chave de idempotência por confirmação recupera os mesmos pedidos após uma resposta perdida; reutilizar a chave com outro conteúdo entra em conflito. O carrinho local é esvaziado apenas após sucesso. O acesso fica na navbar e na página do carrinho.

## Tornar-se vendedor

Uma conta autenticada sem papel de vendedor pode apresentar o pedido em `/account/seller`, indicando nome comercial, actuação individual/empresa, contacto, localização e descrição da actividade. O pedido pertence sempre à conta autenticada. Existe no máximo um pedido em análise ou activação por conta; reenvios com o mesmo conteúdo são idempotentes. Uma recusa permite novo pedido, conservando os anteriores e o respectivo histórico.

O gestor analisa em `/operations/sellers` e aprova ou recusa com motivo e versão. Não pode decidir o próprio pedido. Aprovação e recusa concorrentes disputam o mesmo bloqueio. Aprovar não concede permissões no próprio pedido HTTP: grava a decisão e uma tarefa de activação na outbox, na mesma transacção. O worker atribui apenas `vendedor` no Keycloak e confirma a activação depois da resposta de sucesso. Timeouts mantêm o estado de activação e o reenvio é seguro; falhas seguem os reintentos e a recuperação auditada existentes. Nenhum pedido permite escolher papéis, criar gestores ou representar outra conta. A API continua a exigir o papel assinado no token e as permissões das empresas.

Dados do pedido e decisões são privados à conta e aos gestores. O histórico mantém actor, motivo, data e versões e é imutável no PostgreSQL. Os vendedores atribuídos anteriormente mantêm acesso. Depois da activação, a conta pode actualizar a sessão pelo BFF ou voltar a entrar para receber o papel; tokens e credenciais administrativas nunca chegam ao JavaScript. Uma conta de serviço Keycloak com permissões finas permite apenas mapear `vendedor`; não recebe `manage-users` ou `realm-admin`.

A configuração local usa os recursos Users (`map-roles`) e Roles (`map-role` limitado ao ID de `vendedor`), conforme as [permissões administrativas finas do Keycloak](https://www.keycloak.org/docs/26.7.0/server_admin/index.html#_fine_grained_permissions). `scripts/configure-seller-onboarding.py` prepara o cliente de serviço e as permissões sem recriar contas; a credencial fica no `.env` do servidor. V13 cria os pedidos e o histórico; V14 protege o histórico e impede mais de um pedido actual por conta no PostgreSQL.

A validação desta etapa passou em `./mvnw verify` e nos 89 testes em PostgreSQL novo e isolado, com ambas as localizações Flyway. Passaram também `pnpm check`, os seis testes unitários, o build Webpack e os 50 cenários de navegador com API/Keycloak reais. O novo percurso cobre registo, privacidade, recusa, novo pedido, aprovação, activação e renovação da sessão, mantendo comprador sem conceder gestor. A conta de serviço não tem papéis `realm-management` e recebeu 403 ao tentar listar utilizadores e clientes. A interface foi inspeccionada em desktop e telemóvel, com verificação de ausência de overflow; Compose, formatação e `git diff --check` passaram nos três repositórios.

## Avaliar o vendedor na página pública

Na página do vendedor, “Avaliar vendedor” permite escolher uma compra concluída, atribuir de 1 a 5 estrelas e escrever um comentário obrigatório até 1.000 caracteres. A consulta de compras é privada, paginada em grupos de dez e inclui o histórico de empresas em que a conta tem permissão de negociação, sem depender dos pedidos recentes. Visitantes e gestores apenas consultam as avaliações públicas. Uma compra permite uma avaliação do vendedor, independente da avaliação do produto; reenvio idêntico é seguro e conteúdo diferente devolve conflito. A publicação actualiza a lista e a média sem sair da página. O formulário dos pedidos continua disponível. As avaliações publicadas são imutáveis, também no PostgreSQL, e a leitura pública omite identificadores privados das compras.

## Fotos e avaliações de produtos

Cada produto pode ter até oito fotografias públicas, ordenadas, com a primeira como imagem principal. O vendedor pode remover ou escolher a principal antes de publicar. Cada ficheiro mantém os formatos PNG/JPEG/WebP, o limite de 5 MB e a verificação de propriedade. `imageUrl` continua a identificar a principal para clientes e produtos antigos; `imageUrls` contém a galeria. A lista é parte do conteúdo idempotente do produto. A galeria pública permite seleccionar miniaturas e ampliar as imagens sem alterar as condições dos pedidos.

O produto pode também ter até 30 vídeos por link do YouTube, Facebook, Instagram ou TikTok, validados e normalizados na API, editáveis com a versão do produto e reproduzidos no detalhe da oferta só depois do clique. Consulte [as decisões dos vídeos](videos-produto.md).

A avaliação do produto é independente da avaliação histórica do vendedor. Um comprador com permissão de negociação no participante pode publicar uma avaliação de 1 a 5 estrelas e comentário obrigatório até 1.000 caracteres por pedido concluído. Não é possível avaliar pedidos abertos/cancelados, representar outro comprador ou alterar uma avaliação publicada. Um reenvio com o mesmo conteúdo devolve o registo existente; conteúdo diferente entra em conflito. A associação ao produto vem da oferta do pedido e é verificada pela API. A leitura pública apresenta apenas classificação, comentário, data e compra verificada, com média e contagens de todas as avaliações do produto e comentários paginados. Referências privadas ao pedido, comprador e actor não são publicadas. As avaliações do vendedor existentes não são convertidas em avaliações de produto.

Na página do produto, a conta autenticada pode abrir “Avaliar produto”, escolher uma compra concluída e publicar estrelas/comentário no próprio local. A lista privada abrange todas as ofertas do mesmo produto, incluindo compras antigas e compras históricas de organizações em que a conta tem permissão de negociação; é paginada em grupos de dez, sem depender dos 200 pedidos recentes. Compras já avaliadas mostram a avaliação imutável. Sem compra elegível, a interface explica o requisito, sem permitir avaliações não verificadas. A publicação actualiza a lista pública e a classificação do produto. O formulário nos pedidos continua disponível.

Foram validados 83 testes no PostgreSQL isolado, incluindo as novas migrations, concorrência, autorização e imutabilidade das avaliações. Os percursos de navegador incluem publicação/galeria pública em desktop e telemóvel e compra concluída, avaliação, persistência e apresentação no produto. Os 49 cenários foram validados; o cenário de negociação/conversa que atingiu o limite global na execução completa passou na repetição isolada.

Esta etapa acrescenta favoritos e comparação, endereços por participante, acompanhamento logístico e relatórios comerciais por período. Preserve os critérios de `muvi-arquitectura.md`, `mvp-evolucao.md` e `agents.md`.

## Regras adoptadas antes da implementação

- Novas compras pertencem sempre à conta autenticada. O checkout e a publicação de procura não permitem escolher outro comprador. A API rejeita a criação de pedidos ou procuras para outra conta ou organização, mesmo quando o utilizador é proprietário ou negociador. A mesma restrição aplica-se ao aceitar propostas. Pedidos e procuras históricos conservam os participantes originais; consultar e processar pedidos existentes mantém as permissões já acordadas.

- Por decisão do utilizador, novas quantidades de compra, procura, mínimos de oferta, stock e ajustes aceitam apenas números inteiros. Valores como `1.005` são rejeitados, sem arredondamento. Representações equivalentes de inteiros, como `1.000`, continuam válidas na API. Preços mantêm os cêntimos. Os valores fraccionários históricos continuam legíveis e os pedidos existentes mantêm os seus snapshots e transições.

- Guarde favoritos na conta pessoal, com operações idempotentes e um máximo de 200 ofertas. Mostre os preços e a disponibilidade actuais, incluindo ofertas entretanto pausadas. Compare até quatro ofertas, identificando as unidades para evitar comparações enganadoras.
- Mantenha endereços privados da pessoa ou organização. Permita consulta a VIEWER e alterações a OWNER/TRADER. Use versões e chaves de idempotência, mantenha no máximo um endereço principal e arquive sem apagar.
- Preencha o endereço no checkout para revisão; conserve uma cópia no pedido. Alterar ou arquivar o endereço guardado não altere pedidos existentes.
- Facilite a recompra abrindo a oferta actual para nova confirmação de quantidade, preço, condições e endereço. Não reutilize o preço de uma compra anterior nem crie cobranças ao clicar em “Comprar novamente”.
- Permita ao vendedor agendar uma janela de entrega futura depois do pagamento confirmado, com transportador e referência de acompanhamento. Exija versão, janela válida e autorização; notifique o comprador.
- Registe eventos logísticos com actor, local, nota, instante e chave de idempotência. Permita preparação antes de expedir; permita recolha/trânsito/aproximação apenas após expedição. Preserve o histórico e impeça retrocesso de etapas.
- Não transforme acompanhamento logístico em confirmação de recepção ou autorização financeira. Mantenha essas decisões explícitas do comprador.
- Autorize participantes e operadores a consultar logística; bloqueie alterações durante disputa, após reembolso ou depois da recepção.
- Calcule relatórios por data de criação do pedido no fuso Africa/Maputo, até 366 dias inclusivos. Para pedidos existentes, utilize o instante da reserva menos os 15 minutos fixos definidos na criação.
- Apresente o estado actual dos pedidos seleccionados pelo período; não apresente o resultado como um saldo financeiro histórico ou factura fiscal.
- Calcule os totais sobre todos os pedidos do período, pagine detalhes e exporte até 5.000 linhas sem truncagem silenciosa. Exclua cancelamentos dos volumes e transferências concluídas dos fundos retidos.
- Proteja o CSV contra fórmulas de folha de cálculo em campos de texto e preserve os valores decimais exactos. Identifique a simulação de pagamentos.

## Interface entregue

As rotas da interface usam inglês, incluindo `/offers/[id]`, `/sell`, `/demands`, `/orders`, `/dashboard`, `/favorites`, `/reports`, `/my-offers`, `/operations`, `/how-it-works` e `/account` com `addresses`, `organizations` e `notifications`. Os textos continuam em português. As rotas anteriores recebem redireccionamentos permanentes (308), preservando IDs e query. Os links novos usam `order`, `offer`, `repurchase` e `quantity`; a leitura dos parâmetros antigos conserva pedidos, gestão de ofertas e recompra nos links guardados.

| Percurso | Comportamento |
| --- | --- |
| Mercado e detalhe da oferta | Coração para guardar/remover favoritos da conta autenticada |
| `/favorites` | Pesquisa, ofertas actuais e comparação de até quatro opções |
| `/account/addresses` | Criar, editar, definir principal e arquivar endereços pessoais ou da empresa |
| Compra e aceitação de proposta | Escolher endereço guardado, rever e conservar uma cópia no pedido |
| `/orders` | “Comprar novamente” abre a oferta actual; logística apresenta janela, transportador, referência e cronologia |
| `/reports` | Escolher participante e período, consultar totais e páginas de pedidos, descarregar CSV |
| `/dashboard` | Acesso aos relatórios comerciais |
| `/operations` | Consultar o agendamento e os eventos logísticos no caso do pedido |

A interface conserva a paleta dos logótipos, os decimais exactos, labels acessíveis, erros e navegação móvel. A comparação e as tabelas de relatórios deslocam-se horizontalmente dentro do painel no telemóvel.

A grelha do mercado segue a apresentação compacta de marketplaces como o [Alibaba](https://www.alibaba.com/): aproveita até 1680 px de largura, com seis colunas a partir de 1600 px, cinco a partir de 1280 px, quatro a partir de 1000 px, três a partir de 700 px e duas abaixo desse limite. A imagem quadrada mostra o produto completo; o título ocupa até duas linhas e o preço mantém destaque. Categoria, mínimo, disponibilidade, vendedor e localização continuam visíveis. O cartão é um link único para a oferta, com favoritos como controlo separado.

O mercado carrega a página seguinte automaticamente ao aproximar-se do fim dos cartões e acrescenta as ofertas à lista sem repetir IDs ou deslocar o utilizador para o início. A API mantém a paginação de 12 ofertas. Cada carregamento conserva a pesquisa submetida, categoria, localização e ordenação; escrever no campo sem pesquisar não altera as páginas seguintes. Mudar filtros reinicia a lista e cancela/ignora respostas antigas. Existe um único pedido de continuação em curso. Uma falha mantém os cartões e exige nova tentativa explícita, sem reintentos automáticos contínuos. O progresso e o fim da lista são anunciados; pode desactivar o carregamento automático para alcançar o rodapé ou usar “Carregar mais ofertas”, incluindo em navegadores sem IntersectionObserver.

A conta apresenta uma secção de cada vez: perfil em `/account`, endereços em `/account/addresses`, organizações e membros em `/account/organizations` e avisos em `/account/notifications`. A navegação é lateral em desktop e compacta no telemóvel. O identificador da conta e o formulário de criação de organização expandem-se apenas quando solicitados. Os links antigos para `/conta#enderecos` continuam a abrir os endereços.

A navbar mantém apenas Mercado, Procura e o ícone da conta à direita, em desktop e telemóvel. Ao clicar, abre um cartão com identidade, papéis e atalhos para Pedidos, Painel, Favoritos, Relatórios e A minha conta. Vendedores têm publicação/gestão das próprias ofertas; gestores têm Gestão. O cartão fecha por Escape, clique fora, botão ou navegação, preserva teclado e foco e limita a altura ao espaço disponível. Sem sessão confirmada, apresenta apenas entrada/registo e Como funciona. Pedidos, favoritos, painéis, gestão, publicação e controlos comerciais ficam ocultos, incluindo os atalhos das páginas e do menu da navbar com pesquisa. A consulta de ofertas, procuras, preços, stock, condições e avaliações mantém-se pública. O detalhe da oferta apresenta entrada/registo; as quantidades e opções de compra surgem apenas para compradores autenticados elegíveis. As páginas privadas abertas por ligação directa continuam a pedir autenticação, e a API conserva todas as verificações de acesso. Após o login, os controlos seguem os papéis e permissões existentes, incluindo o processamento de negócios históricos.

Em `/demands`, a publicação tem uma acção principal no cabeçalho e as procuras usam a largura e a grelha de cartões do mercado: duas colunas no telemóvel e até seis em ecrãs grandes. A inicial do título identifica cada cartão, com categoria/estado, descrição, quantidade, localização, prazo e acesso às propostas. Abrir as propostas expande o cartão na largura da grelha para negociar e consultar a descrição completa. A pesquisa de texto/localização ignora acentos e combina com categoria e ordenação por prazo ou título, apenas sobre a lista recebida da API; as contagens indicam essa lista. Existem mensagens distintas para ausência de procuras e ausência de resultados dos filtros. Actualizações falhadas conservam a lista e permitem nova tentativa. O âmbito de procuras próprias e das organizações, os papéis e a negociação existentes são preservados; o redesenho não altera contratos da API nem transições comerciais.

A pesquisa de procuras passa para a navbar quando a posição original sai do ecrã, com o mesmo mecanismo do mercado. As duas páginas usam o mesmo componente de pesquisa e os tokens dos controlos da aplicação: fundo branco, sem borda nem anel exterior azul, altura de 48 px e botão navy apenas com lupa (44 × 44 px), também na navbar. O foco usa fundo suave no campo e o indicador de teclado do botão. O nome “Pesquisar” permanece para leitores de ecrã; Enter e clique continuam a submeter. Conserva espaço, texto, foco, selecção e filtros. Escrever na navbar mantém o rascunho e a posição da página; Enter ou “Pesquisar” aplica o texto sobre a lista recebida e alinha os resultados abaixo do cabeçalho, preservando categoria, âmbito, participante e ordenação. Ao voltar acima ou sair da página, o formulário e a navbar regressam às respectivas posições. Dois cenários de navegador, em desktop e telemóvel, verificam a mudança de posição, foco, ausência de deslocamento ao escrever, submissão, filtros, acesso ao menu e limpeza ao navegar.

A barra de pesquisa mantém a posição original na apresentação inicial do mercado. Quando desaparece ao rolar, o formulário passa para dentro da navbar, na mesma linha em desktop e numa segunda linha no telemóvel; regressa à posição original quando esta volta a ficar visível. Existe um único campo, que conserva o texto e o foco e submete uma nova pesquisa com a categoria, localização e ordenação actuais. O espaço original é preservado para evitar saltos da página. Escrever na navbar mantém a posição da página; submeter por Enter ou pelo botão alinha os resultados abaixo da navbar. Mercado, Procura e o ícone da conta mantêm-se visíveis com a pesquisa na navbar; conta e publicação ficam no cartão. O alinhamento dos resultados considera a segunda linha no telemóvel, sem deslocar a página ao escrever. Ao sair do mercado, a navbar regressa à apresentação normal.

As páginas de autenticação do Keycloak usam o tema Muvi: logótipos originais, paleta da aplicação, português e apresentação adaptada ao telemóvel. Login, registo, recuperação e erros conservam os formulários nativos; o fluxo continua Authorization Code com PKCE e cookies HttpOnly. O tema e as instruções de activação estão em `infra/keycloak/themes/muvi/README.md`. O envio de emails de recuperação depende da configuração SMTP existente.

Depois de concluir o login, o utilizador regressa à página interna onde iniciou a entrada, incluindo query e âncora. Sem origem válida, mantém-se a página inicial adequada ao papel. O perfil continua acessível em “A minha conta”.

O perfil abre em modo de consulta. “Editar perfil” apresenta os campos; “Cancelar” descarta as alterações locais e “Guardar perfil” regressa à consulta após guardar. Uma falha ao guardar mantém o formulário e os dados introduzidos.

O detalhe da oferta apresenta primeiro a imagem, o vendedor, o preço e a disponibilidade. A quantidade inteira actualiza o subtotal dos produtos com aritmética exacta, preservando os cêntimos do preço. “Comprar agora” abre a revisão do endereço para a conta autenticada; apenas “Criar pedido” reserva stock. Fechar a revisão não cria pedidos. A compra conserva a mesma chave de idempotência quando se repete um envio sem alterações. A barra inferior do telemóvel permite abrir a revisão sem percorrer a página. Descrição, atributos e condições têm secções próprias. As avaliações do vendedor apresentam três comentários de cada vez e a média das até 100 avaliações recentes devolvidas pela API; não são apresentadas como avaliações exclusivas do produto. Os pagamentos mantêm a identificação de simulação.

## Contratos HTTP

Todas as rotas abaixo exigem autenticação; permissões são verificadas no backend. O frontend utiliza o BFF e cookies HttpOnly. Não envie um actor arbitrário para gerir favoritos: estes pertencem ao utilizador autenticado.

| Método e rota da API | Contrato |
| --- | --- |
| `GET /api/cart` | Carrinho pessoal: `version`, artigos/ofertas actuais, `total`, `review` e `canCheckout` |
| `PUT /api/cart/items/{offerId}` | `quantity` inteira e `version`; define a quantidade absoluta, exige comprador |
| `DELETE /api/cart/items/{offerId}?version=…` | Remove artigo pessoal; reenvio de remoção já concluída continua válido |
| `POST /api/cart/checkout` | `Idempotency-Key`, `version`, `review`, `deliveryAddress`; resposta 201 com `id`, IDs de `orders` e `total` |
| `GET /api/offers/favorites` | Lista pessoal com `offer` actual e `savedAt` |
| `PUT /api/offers/favorites/{offerId}` | Guardar; reenvios não duplicam |
| `DELETE /api/offers/favorites/{offerId}` | Remover; reenvios continuam válidos |
| `GET /api/accounts/addresses?participantId=…` | Endereços activos autorizados; omitir participante usa conta pessoal |
| `POST /api/accounts/addresses` | `Idempotency-Key`; participante, nome, destinatário, telefone, província, cidade, detalhes, instruções e principal |
| `PATCH /api/accounts/addresses/{id}` | Campos do endereço e `version` esperada |
| `POST /api/accounts/addresses/{id}/primary` | Definir principal com `version` |
| `POST /api/accounts/addresses/{id}/archive` | Arquivar com `version`; novo arquivo do mesmo endereço não altera pedidos |
| `GET /api/delivery/orders/{id}/plan` | Agendamento actual ou `null` |
| `POST /api/delivery/orders/{id}/plan` | `carrier`, `trackingReference`, `windowStart`, `windowEnd`, `note`, `version`; instantes ISO com offset |
| `GET /api/delivery/orders/{id}/tracking` | Cronologia logística privada |
| `POST /api/delivery/orders/{id}/tracking` | `Idempotency-Key`, `stage`, `location`, `note` |
| `GET /api/orders/reports?from=YYYY-MM-DD&to=YYYY-MM-DD&participantId=…&page=0` | Indicador `simulation` e `data` com resumo exacto, até 50 pedidos, paginação e período |
| `GET /api/orders/reports/export?from=…&to=…&participantId=…` | CSV UTF-8, BOM, separador ponto e vírgula e `Content-Disposition: attachment` |

Etapas de acompanhamento: `PREPARING`, `COLLECTED`, `IN_TRANSIT`, `ARRIVING`. A interface apresenta as designações em português. O agendamento inicial envia `version: 0`; a primeira gravação devolve versão 1. Alterações concorrentes com versão antiga recebem conflito. O formulário conserva a versão que o vendedor consultou ao começar a editar, mesmo com actualização periódica da cronologia.

Endereços devolvem `formatted`, pronto para revisão no checkout. O limite é de 50 endereços activos por participante. Preços, quantidades e valores monetários continuam a ser strings JSON, incluindo os totais do relatório.

## Persistência e consistência

V15 acrescenta carrinhos, artigos e confirmações; V16 protege as confirmações contra edição/remoção no PostgreSQL. A conta serializa alterações e reenvios; as ofertas são bloqueadas por ID em ordem estável antes de confirmar a revisão. A criação de pedidos, reservas, outbox, confirmação idempotente e limpeza do carrinho partilham a mesma transacção.

V9 cria `favorite_offers`, `saved_addresses`, `delivery_plans` e `delivery_tracking`. V10, apenas para PostgreSQL, acrescenta índice único parcial para o endereço principal activo e protege os eventos logísticos contra edição e remoção. As migrations anteriores mantêm-se intactas.

Mutações de endereços bloqueiam o participante; mutações logísticas bloqueiam o pedido, partilhando a fronteira de concorrência das transições financeiras. Agendamento e acompanhamento gravam histórico e notificações na outbox na mesma transacção.

Relatórios utilizam uma transacção `REPEATABLE_READ` para manter o resumo e os detalhes na mesma visão dos dados. A exportação recusa mais de 5.000 pedidos em vez de entregar um ficheiro incompleto. Todos os campos são delimitados e as células com início de fórmula recebem protecção. Nenhum endereço privado é incluído no CSV.

## Validação realizada

A página de pedidos deixou de mostrar o bloco “Pedidos de” e o botão geral “Actualizar”. Conserva os filtros, as actualizações após acções e a consulta autorizada por `participantId`; painel, relatórios e movimentos de stock mantêm o contexto da organização nos links. A apresentação foi revista em desktop e telemóvel. Passaram `pnpm check`, os seis testes unitários, build Webpack, formatação, Compose e `git diff --check`. Os três percursos focados de compra completa, relatório/recompra e publicação por empresa passaram com limite de execução de 180 segundos. A execução geral foi interrompida após timeouts no carrinho e favoritos; a repetição alargada também encontrou timeouts de autenticação/navegação, pelo que a suite completa não foi considerada validada nesta etapa. A API e as regras comerciais não foram alteradas.

O carrinho acrescenta oito cenários de integração para privacidade, quantidades, versões, limite, preços alterados, stock, idempotência concorrente, excesso de precisão e imutabilidade. A suite passou com 97 testes no PostgreSQL isolado e com 91 testes concluídos e seis verificações específicas do PostgreSQL omitidas no H2. O percurso de navegador passou com conta nova, persistência após recarregar, remoção, actualização de quantidades, bloqueio durante actualização, revisão de preço alterado e recuperação de uma confirmação cuja resposta se perdeu, sem duplicar pedidos. Carrinho e revisão foram inspeccionados em desktop e telemóvel; quantias mantêm precisão exacta e nenhum pagamento é efectuado pelo checkout.

Passaram os 53 cenários E2E na execução completa, `pnpm check`, os seis testes unitários, build Webpack, formatação, Compose e `git diff --check` nos três repositórios. A API local aplicou V15/V16 com sucesso; aplicação, ofertas pelo BFF e health da API responderam HTTP 200. O carrinho sem autenticação devolveu 401. Os serviços locais da app/API permaneceram activos e a base PostgreSQL criada exclusivamente para os testes foi removida depois da validação.

A pesquisa compacta de 48 px, com botão de lupa e nome acessível “Pesquisar”, foi inspeccionada na página e na navbar em desktop e telemóvel. Passaram os 12 cenários existentes de mercado/procuras, `pnpm check`, os seis testes unitários, build Webpack, formatação, Compose e `git diff --check`. Não foram alterados contratos ou regras da API.

A apresentação sem bordas ou anel exterior azul foi revista com o campo focado em desktop e telemóvel. Os quatro cenários de pesquisa na navbar passaram, assim como check, testes unitários e build Webpack. O campo conserva uma indicação de foco com fundo suave, e o botão mantém o foco de teclado.

O cartão da conta acrescenta dois cenários, em desktop e telemóvel, para abertura por teclado sem navegar, dados/atalhos autorizados, Escape com reposição do foco, clique fora, navegação, limite de altura/largura a 320 px e logout. Os 52 cenários foram validados: 51 passaram na execução completa e o detalhe da oferta passou isoladamente depois de limitar a paginação à secção de avaliações do vendedor, distinguindo-a dos botões do produto. Passaram `pnpm check`, os seis testes unitários, build Webpack, ESLint das últimas alterações, Compose e `git diff --check` nos três repositórios. Navbar, cartão e pesquisa fixa foram inspeccionados em desktop e telemóvel. A API e as regras comerciais não mudaram nesta etapa; a aplicação e as ofertas pelo BFF responderam HTTP 200.

O redesenho de procuras acrescenta dois cenários de navegador, em desktop e telemóvel, para pesquisa sem acentos, categoria, ordenação, limpeza de filtros e recuperação de actualizações falhadas sem perder os cartões. Os 44 cenários E2E foram validados: 43 passaram na execução geral e o cenário de conta passou ao repetir após corrigir a porta da API local. Passaram também `pnpm check`, os seis testes unitários, `pnpm build:webpack`, a formatação, o Compose e `git diff --check` nos três repositórios. A API permaneceu sem alterações; `./mvnw verify` passou e os 77 testes passaram na base PostgreSQL isolada com ambas as localizações Flyway. A apresentação foi revista em desktop e telemóvel.

A rolagem infinita acrescenta seis testes de navegador: desktop e telemóvel, deduplicação/fim da lista, erro com nova tentativa explícita e pausa, alteração de filtros durante carregamento, continuação sem IntersectionObserver e preservação da posição junto ao rodapé. Os 20 percursos de navegador passaram, assim como `pnpm check`, os seis testes unitários e `pnpm build:webpack`. Verificou-se também a continuação com ofertas reais da API. O backend e o contrato de paginação não foram alterados nesta etapa.

- Escreveram-se primeiro oito testes de comportamento; a execução inicial registou sete falhas nas funcionalidades ainda ausentes. Depois da implementação, os oito passaram.
- A suite completa contém agora 62 testes: todos passaram no PostgreSQL isolado, incluindo as protecções de V10 e os testes anteriores de concorrência e transições financeiras.
- `./mvnw verify` passou com H2: 59 testes executados com sucesso e três verificações específicas de PostgreSQL omitidas nesse motor.
- `pnpm check`, os três testes unitários de precisão decimal e `pnpm build:webpack` passaram.
- Os nove percursos Playwright passaram com Keycloak, API, PostgreSQL e MinIO reais; cobranças e transferências continuam simuladas.
- Os novos testes de navegador verificam privacidade e comparação com preço alterado, snapshot de endereço após arquivo, CSV descarregado, recompra com preço actual, agendamento e acompanhamento sem recepção automática.
- Verificaram-se layouts em desktop e telemóvel, ausência de overflow da página, configuração Compose e `git diff --check` nos dois projectos.

Os pagamentos externos e os fornecedores de email/SMS mantêm-se por integrar. Esta expansão conserva o simulador autorizado e as notificações internas duráveis.

## Acesso exclusivo de gestão

Por decisão do utilizador, gestor (incluindo operator legado) tem precedência sobre comprador/vendedor. Mesmo com papéis acumulados ou negociação numa empresa, não pode comprar, publicar procuras, aceitar propostas, usar o carrinho ou actuar comercialmente. A API bloqueia as rotas privadas comerciais; a interface oculta atalhos e controlos e bloqueia URLs directos. Continuam disponíveis a gestão, o perfil, notificações, comprovativos autorizados e consulta pública. Negócios anteriores, reservas, carrinhos e históricos são preservados; nenhuma restrição substitui decisões financeiras do comprador. Consulte as regras de papéis em mvp-implementacao.md.

## Entrada do gestor

Sem destino interno válido, gestores entram directamente em `/operations` depois do login; se iniciarem sessão noutra página autorizada, regressam a essa página. Abrir a raiz ou as procuras numa sessão de gestor encaminha também para operações, incluindo após renovação da sessão pelo BFF. A navbar apresenta Operações e Vendedores, e o logótipo regressa às operações. O painel destaca disputas e permite saltar para registos financeiros, recuperação de tarefas e pedidos. Visitantes, compradores e vendedores mantêm a página inicial do mercado. A decisão de encaminhamento após login usa a sessão validada pela API, sem expor tokens ao navegador ou alterar permissões.

## Idiomas da interface

A interface e o login disponibilizam português (por omissão), inglês, francês, mandarim em escrita simplificada, árabe, hindi e turco. A escolha fica num cookie de preferência durante um ano, disponível antes do login, com validação de origem e lista fechada de idiomas. As rotas em inglês, categorias/estados enviados à API e permissões mantêm-se. Traduções pertencem a catálogos versionados; conteúdo escrito por utilizadores, snapshots e identificadores não são traduzidos. O árabe usa direcção RTL. Valores são apresentados no idioma escolhido sem converter moeda nem perder precisão decimal; MZN/MT e Africa/Maputo mantêm-se. Apenas o catálogo seleccionado é enviado ao cliente. O idioma acompanha a entrada no Keycloak sem alterar autenticação ou papéis.

A selecção de idioma aparece no cartão da conta e, com bandeira e código do idioma, nas barras do vendedor e da gestão; conserva a página e o estado dos formulários. O cookie `muvi_locale` é HttpOnly, SameSite=Lax, válido por um ano, com origem verificada e sete valores permitidos. Login recebe `ui_locales`; não há alteração de papéis ou de contas. Catálogos são carregados por pedido, sem variável global de idioma. Traduções de notificações reconhecem apenas os envelopes do sistema e deixam intactos títulos e motivos. Erros sem entrada específica recebem uma mensagem localizada segundo o estado HTTP; a API e os registos financeiros/CSV conservam os seus contratos. O árabe utiliza RTL com credenciais e entradas numéricas legíveis.

A validação desta etapa incluiu `pnpm check`, os testes unitários e o build Webpack, cinco testes novos de idiomas e revisão em 320 px/desktop dos seis idiomas. Os 103 testes da API passaram no PostgreSQL isolado, sem omissões; `./mvnw verify` passou com seis verificações específicas de PostgreSQL omitidas no H2. A suite de navegador executou 62 percursos: 61 passaram de imediato; detectou-se e corrigiu-se um espaço perdido no marcador de endereço principal, e o percurso de endereço/snapshot/CSV/recompra passou na repetição após arquivar apenas os dois endereços deixados pelas tentativas de teste. Confirmaram-se também as avaliações, os valores canónicos dos formulários e a apresentação dos logins árabe/hindi. A base isolada foi removida; as regras e o código da API mantêm-se.

## Pesquisa por raio e distância

Mercado e procuras permitem pesquisar em todo o país ou num raio de 5 a 2.000 km de um ponto escolhido: localização actual, mediante permissão do navegador, ou referência pública numa província. Incluem-se as dez províncias e a Cidade de Maputo, separada da Província de Maputo. As referências são pontos aproximados das cidades indicadas, não o território inteiro da província. A distância é em linha recta (esfera com raio médio 6.371,0088 km), não percurso rodoviário nem prazo/custo de entrega. O raio atravessa limites provinciais.

Ofertas e procuras conservam `location` e acrescentam `geo` opcional (`province`, `latitude`, `longitude`, `precision`: `REFERENCE` ou `APPROXIMATE`). Coordenadas são públicas e aproximadas; a localização do visitante só é usada na pesquisa corrente, sem gravação na conta. Publicar permite escolher referência ou coordenadas aproximadas. Sem coordenadas, o anúncio continua disponível na pesquisa nacional e fica excluído do raio; nunca se inventa um ponto a partir de um bairro desconhecido. A migration V17 associa apenas nomes exactos de cidades conhecidas às referências aproximadas e não altera endereços privados ou snapshots de pedidos.

`GET /api/offers/locations` publica o catálogo de referências das onze unidades provinciais. `GET /api/offers` e `GET /api/demand` aceitam conjuntamente `latitude`, `longitude`, `radiusKm`; valores incompletos, não finitos ou fora dos limites recebem 400. O mercado aceita `sort=distance` apenas com origem. O filtro geográfico aplica-se antes da contagem/paginação das ofertas e antes do limite de 200 procuras públicas. Mantêm-se os filtros antigos, permissões, idempotência e versões; alterações de preço/estado e encerramento preservam o ponto. As contagens das procuras continuam relativas à lista recebida.

Na página inicial, `GET /api/offers?includeTotals=false` devolve `content`, `page`, `size` e `hasNext`. A consulta lê uma oferta extra para determinar se há mais resultados, sem executar a contagem global. `GET /api/offers/classifications` devolve pares de categoria e subcategoria com pelo menos uma oferta pública, para mostrar os atalhos disponíveis sem consultar cada categoria. A paginação com totais continua disponível para os clientes da API que a usam.

As coordenadas das capitais de referência seguem o [INE, Anuário Estatístico 2024, quadro 1.2.2](https://ine.gov.mz/documents/20119/366649/ANUARIO%20ESTAT%C3%8DSTICO_%202024.pdf/b138faa5-ff0f-839c-6bd8-0c234c1b7a9b?download=true&t=1760443453700&version=1.0). A referência aproximada de Matola segue o [Projecto de Mobilidade Urbana, QGAS, caracterização da Matola](https://movemaputo.gov.mz/wp-content/uploads/2023/10/Quadro-de-Gestao-Ambiental-e-Social-QGAS.pdf). Não há serviço externo de geocodificação nem cobertura de todos os bairros/distritos nesta etapa.

Nas mutações, `clearGeo: true` remove explicitamente o ponto público; omitir este campo mantém compatibilidade com clientes anteriores. Na edição, omitir `geo` conserva o ponto quando o texto de localização não mudou. Coordenadas `APPROXIMATE` são arredondadas para duas casas decimais no domínio. A pesquisa da origem não altera o ponto do anúncio.


A pesquisa por proximidade foi validada com 109 testes da API no PostgreSQL isolado, sem omissões, incluindo contagem/paginação por raio, limites de coordenadas, referências nas onze unidades provinciais, preservação do ponto em alterações/encerramento e idempotência. `./mvnw verify` passou também em H2, com as seis verificações específicas de PostgreSQL omitidas. Passaram os 14 testes unitários do frontend, check e build Webpack. A suite completa de navegador passou com 67 cenários; três cenários adicionais de repetição confirmaram a limpeza do raio/ordenação e a recuperação após recusa de localização. A interface foi revista em desktop, telemóvel e árabe RTL, incluindo coordenadas manuais e publicação móvel sem overflow. V17 foi aplicada no ambiente local; a base de testes isolada foi removida e os serviços locais foram preservados activos. Não há cálculo de trajectos, preços ou prazos de transporte a partir destas distâncias.


## Regressar à página depois de entrar

Iniciar sessão numa página regressa ao mesmo percurso interno, com query e âncora, após autenticação concluída. Aplica-se ao cartão da conta, ofertas, áreas privadas e reentrada de vendedor. O destino `returnTo` é validado no servidor e guardado durante dez minutos num cookie HttpOnly associado ao `state` da tentativa PKCE; é consumido e apagado no callback, incluindo falhas. Apenas percursos de páginas locais são aceites: URLs externas, caminhos de API/autenticação, barras invertidas, controlos e percursos codificados ambíguos são rejeitados. O login sem destino válido mantém o destino por omissão: `/operations` para gestores validados pela API e `/` para os restantes. Os controlos de acesso de cada página continuam obrigatórios; gestores que regressem à raiz ou procuras continuam a ser encaminhados para operações. Não se reenvia nenhuma compra nem se publica conteúdo automaticamente depois de entrar. O destino conserva os parâmetros existentes no link; rascunhos de formulários não são guardados neste cookie.


A validação do regresso após login incluiu os testes unitários de destinos internos, Referer e associação ao state, `pnpm check` e build Webpack. Os sete novos cenários de navegador passaram em desktop/telemóvel, oferta com query/âncora, cartão da conta, área privada, gestão, destinos inválidos e cookies adulterados. Foram validados 74 cenários: 73 passaram na execução completa; o teste de recompra com rota antiga ainda esperava a página inicial e foi actualizado para exigir o regresso directo à oferta e a preservação da quantidade. Os 15 cenários de rotas passaram na repetição. A API e os seus contratos comerciais não foram alterados nesta etapa; os serviços locais continuam activos.

## Pesquisa de texto completo

Mercado e procuras usam Full-Text Search do PostgreSQL, com índice GIN e configuração portuguesa que remove acentos antes de reduzir flexões. A pesquisa exige todos os termos úteis, independentemente da ordem; pontuação é texto, não SQL nem operadores de pesquisa. Uma entrada vazia permite explorar tudo; uma entrada composta apenas por pontuação ou palavras ignoradas pelo dicionário não devolve resultados. O limite é 200 caracteres. A tolerância a erros é descrita abaixo; não inclui tradução ou pesquisa semântica; não há análise linguística específica para os outros idiomas nem segmentação chinesa.

O título tem peso maior que categoria/localização, descrição e condições. A ordenação por omissão é relevância quando existe texto, com desempate estável por data/prazo e ID; sem texto conserva a ordem anterior. Preço, distância, prazo e título continuam disponíveis explicitamente. Texto, categoria, estado/prazo, participante e raio são aplicados na base antes de contar/paginar ofertas (12) ou limitar procuras (200). As procuras próprias mantêm autorização e estados históricos. Os índices são preenchidos na migração e actualizados transaccionalmente por triggers ao publicar ou alterar os textos de ofertas/produtos/procuras. Não indexam mensagens, contas, endereços privados ou pedidos.

A pesquisa de procuras mantém o rascunho na navbar até submissão; fora da navbar, usa uma pequena espera ao escrever. Respostas antigas são canceladas e uma falha conserva a última lista válida. A ordenação também ocorre antes do limite. H2 mantém apenas uma alternativa de palavras para a suite portátil; as garantias de flexões, acentos, relevância e índices são verificadas em PostgreSQL isolado.

Referências técnicas: [controlo e relevância](https://www.postgresql.org/docs/17/textsearch-controls.html), [unaccent](https://www.postgresql.org/docs/17/unaccent.html) e [índices GIN](https://www.postgresql.org/docs/17/textsearch-indexes.html).

## Tolerância a erros de escrita

A pesquisa do Mercado e das Procuras combina FTS com aproximação de palavras, sem exigir uma frase exacta. Todos os termos úteis continuam obrigatórios: cada um corresponde pelo dicionário português ou por uma palavra próxima do anúncio. Uma pesquisa completamente alheia pode continuar sem resultados; não se apresentam anúncios sem relação só para preencher a lista. Acentos, pontuação e stopwords mantêm a política anterior.

A aproximação aceita uma inserção, remoção ou substituição em palavras de quatro/cinco caracteres, incluindo troca de duas letras adjacentes; de seis a 64 caracteres aceita até duas edições. Termos até três caracteres, acima de 64 ou com mais de 255 bytes continuam pela correspondência FTS, evitando correcções demasiado vagas ou custos excessivos. Os candidatos são encontrados com `pg_trgm` e confirmados por distância de edição (`fuzzystrmatch`), sobre palavras públicas normalizadas sem acentos e as suas flexões portuguesas. Assim, “vazo” também encontra “vasos”. A configuração de trigramas é local à transacção e não altera outras ligações da base.

A ordem por relevância coloca primeiro correspondências completas FTS, depois as aproximadas por proximidade das palavras, favorecendo o título. Preço, distância, prazo e título continuam a respeitar a escolha explícita. Os filtros de categoria, raio, estado/prazo e participante são aplicados antes da contagem/paginação/limite, incluindo resultados aproximados. As projecções e índices são preenchidos e actualizados transaccionalmente nas migrations V19–V20, preservando V18. Não há tradução, sinónimos automáticos nem pesquisa semântica.

Referências: [pg_trgm](https://www.postgresql.org/docs/17/pgtrgm.html) e [fuzzystrmatch](https://www.postgresql.org/docs/17/fuzzystrmatch.html).

## Categorias e subcategorias

O catálogo cresce de seis para dezasseis categorias, preservando os valores existentes Agricultura, Alimentação, Casa e decoração, Animais, Materiais e Outros. Acrescenta Electrónica, Moda e acessórios, Veículos e peças, Beleza e cuidados pessoais, Desporto e lazer, Bebé e criança, Livros e papelaria, Indústria e equipamentos, Ferramentas e bricolage e Serviços. Cada categoria dispõe de subcategorias próprias, com código estável em inglês e apresentação traduzida nos sete idiomas. A API é a fonte do catálogo; o endpoint plano anterior mantém compatibilidade e uma nova árvore pública alimenta os selectores.

Produtos e procuras aceitam `subcategory` opcional, que deve pertencer à categoria indicada. Publicar pela app permite escolhê-la; mudar de categoria limpa a escolha dependente. Registos antigos mantêm subcategoria nula, sem inferência automática, alteração de preço/stock ou perda de visibilidade na categoria geral. A identidade idempotente do produto inclui a subcategoria. Os atributos opcionais existentes mantêm os seus schemas; as novas categorias usam marca, modelo e origem opcionais.

Mercado e procuras permitem filtrar por categoria e subcategoria; a categoria geral inclui todos os seus filhos e anúncios antigos sem classificação. Filtrar por subcategoria exige uma categoria válida e aplica-se na base antes da contagem/paginação/limite, combinando texto aproximado, raio e ordenação. A mudança de filtro cancela respostas antigas e reinicia a paginação; páginas seguintes conservam os dois filtros. Os nomes públicos das subcategorias integram a pesquisa FTS/aproximada.

Uma procura com subcategoria só aceita propostas de ofertas nessa mesma subcategoria, preservando também categoria, unidade, quantidade e permissões. Procuras anteriores sem subcategoria mantêm a regra de categoria/unidade. Encerrar uma procura conserva a classificação. Não são recriados nem alterados pedidos, propostas, snapshots ou produtos históricos.

## Publicação de procuras

O botão «Publicar uma procura» abre `/demands/new` para a conta com papel de comprador. O formulário reúne os dados do pedido, o local de entrega e até oito fotografias de referência em PNG, JPEG ou WebP, com 5 MB por ficheiro. As fotografias podem ser pré-visualizadas, removidas e reordenadas antes do envio. São públicas e aparecem na galeria do detalhe da procura. Os rascunhos continuam locais ao navegador e guardam os campos do formulário. As fotografias têm de ser seleccionadas novamente ao recuperar um rascunho.

O comprador pode escrever o local de entrega, escolher uma referência provincial ou usar a localização do dispositivo após escolher a província. O navegador pede permissão e o anúncio usa um ponto público aproximado a duas casas decimais. Quando o dispositivo não fornece a posição, a referência escolhida continua disponível. Uma publicação confirmada abre o detalhe da procura.

`POST /api/files` com `demandImage=true` carrega uma fotografia pública para o comprador autenticado. `POST /api/demand` aceita `imageUrls` ordenadas e valida que cada imagem pública pertence ao comprador. A migração V63 conserva as procuras anteriores com uma lista de fotografias vazia. A chave `Idempotency-Key` devolve a mesma procura num reenvio equivalente e rejeita conteúdo diferente.

## Exploração de produtos relacionados

A página da oferta apresenta no fim, depois das avaliações, outros produtos da mesma categoria, em páginas de doze com rolagem infinita, com prioridade para a mesma subcategoria. Uma oferta elegível por produto, escolhida por publicação mais recente e ID, evita repetições e exclui o produto aberto. Ofertas pausadas, suspensas ou de vendedores suspensos e lotes sem disponibilidade para o mínimo não entram na selecção; reservas e validade em Africa/Maputo são consideradas antes do limite. Não se misturam categorias para preencher a grelha. Produtos antigos sem subcategoria usam a categoria.

A consulta pública `GET /api/offers/{id}/related?page=0` devolve uma página com contagem global e os mesmos dados dos cards do mercado e não guarda histórico do visitante. A secção reutiliza cards, favoritos autorizados e grelha responsiva do mercado (duas colunas no telemóvel). A primeira página é lida no servidor sem bloquear o detalhe; as seguintes passam pelo BFF e são acrescentadas sem repetir produtos nem deslocar a lista anterior. A aproximação do fim da grelha carrega a página seguinte; mantém botão manual, opção de desactivar o automatismo e fim explícito. Falhas conservam os produtos existentes e exigem nova tentativa, sem reintentos automáticos; sair da oferta cancela/ignora respostas pendentes. Sem resultados não aparece a secção e, em falhas, apresenta mensagem e acesso ao mercado. Disponível nos sete idiomas.

## Variantes de produto

As variantes de produto permitem tamanho, cor e capacidade com preço e stock próprios por combinação/vendedor, escolhidos na página da oferta e identificados no carrinho/pedido. Consulte [o contrato e as regras de variantes](variantes-produto.md).

## SEO e partilha pública

Ofertas e vendedores têm título, descrição, URL canónico sem parâmetros de compra e metadados Open Graph/Twitter próprios, produzidos no servidor também para crawlers sem JavaScript. A origem vem exclusivamente de `APP_ORIGIN`, nunca do Host recebido nem do endereço interno da API. Os textos dos utilizadores são preservados; mensagens de indisponibilidade e apresentação por omissão acompanham os sete idiomas. Identificadores inexistentes devolvem 404; uma falha da API apresenta indisponibilidade com noindex e sem inventar dados estruturados.

As imagens de partilha são PNG de 1200×630 em `/og/offer/{id}` e `/og/seller/{id}`, com marca, título e informação pública. A oferta usa a fotografia principal quando disponível e preço exacto por unidade; o vendedor usa nome/apresentação e área de atendimento, sem inventar logótipo ou fotografia pessoal. A imagem genérica fica em `/og`. Só são lidas fotografias da plataforma, sem autenticação ou URLs externos indicados pelo utilizador; contactos e comprovativos privados não são fontes de imagem. As imagens usam a apresentação portuguesa por omissão e cache pública de cinco minutos.

O JSON-LD de produto apresenta preço exacto/moeda, unidade, mínimo e disponibilidade suficiente para esse mínimo, com estatísticas de avaliações do produto quando existentes. A página do vendedor usa ProfilePage e o tipo público Person/Organization da conta ou empresa; não usa avaliações do vendedor como avaliações do produto. O JSON é escapado antes de entrar no script. Não são incluídos contactos, registos legais, compradores, pedidos ou outros dados privados. Ofertas pausadas/suspensas e vendedores suspensos ficam noindex e sem novos dados estruturados; a consulta histórica continua disponível.

`/sitemap.xml` é um índice para `/sitemaps/static.xml` e `/sitemaps/{page}.xml`. A API pública `/api/catalog/sitemap?page=0` descobre todas as ofertas activas não suspensas e vendedores com apresentação explícita, oferta pública ou avaliação histórica, excluindo vendedores suspensos antes da contagem/paginação. Inclui ofertas sem stock (o produto continua público, com disponibilidade real) e não enumera contas sem actividade pública. Devolve apenas caminhos, em páginas de mil, com contagem global e ordem estável; não depende das primeiras páginas do mercado. O índice respeita o limite de 50.000 ficheiros e recusa excesso explicitamente; falhas devolvem 503 sem substituir silenciosamente o catálogo por um sitemap vazio. Não se inventam datas de alteração nem URLs de idiomas que só existem por cookie.

A indexação está desligada por omissão: `SEO_INDEXING_ENABLED=false` no frontend, ou `MUVI_SEO_INDEXING_ENABLED=false` no Compose. Activar explicitamente apenas no domínio público final, mantendo APP_ORIGIN correcto; locais, staging e dados de simulação ficam noindex. robots.txt publica o sitemap, exclui áreas privadas e, quando activo, permite os ficheiros públicos usados nas fotografias. As áreas privadas herdam noindex, preservando sempre autenticação e autorização. A publicação e submissão a motores de pesquisa são etapas de operação posteriores; metadados não garantem indexação ou resultados enriquecidos.

## Seta de regresso

Cada página mostra uma seta “Voltar” à esquerda do seu título principal, na mesma linha: `PageHeading`, o cabeçalho da gestão e os títulos próprios (oferta, procura, proposta, vendedor, módulos do vendedor, conversas, erro e página inexistente). As barras de navegação não têm seta. As entradas e destinos principais (`/`, `/demands`, `/operations`, `/seller` e as páginas abertas pelas barras laterais da gestão e do vendedor, como Pagamentos retidos, Moderação, Contratos e Escrow ou Definições da empresa) não a mostram; os detalhes, como um caso de moderação, mantêm-na, e os antigos links de texto “Voltar às procuras” e “Voltar à moderação” foram substituídos pela seta. A seta substitui o botão do navegador quando a PWA está instalada. Um rastreador no layout raiz guarda, na `sessionStorage` do separador, até 50 URLs internos visitados; se a página anterior pertence à Muvi, a seta usa o histórico do navegador e conserva filtros e posição. Ao entrar por um link externo, num novo separador ou no regresso do Keycloak, a pilha recomeça e a seta abre a página pai existente (por exemplo, `/demands/{id}/propose` → `/demands/{id}`, `/operations/moderation/offers/{id}` → `/operations/moderation`, `/offers/{id}` → `/`), sem nunca levar o utilizador para fora da app. A área de toque tem 40 px, o nome acessível é “Voltar” e a seta é espelhada em árabe (RTL).

## Gestão em ecrãs pequenos

Até 900 px, a barra lateral da gestão deixa de ser uma faixa horizontal e abre num painel lateral pelo botão de menu, como a navbar pública: mostra os grupos Por decidir, Mercado e Plataforma com os contadores, a Equipa de gestão e o idioma no fim. O painel recebe o foco, mantém o Tab dentro dele, bloqueia o scroll da página e fecha com Escape, toque no fundo, navegação ou ao alargar o ecrã; em árabe abre do lado direito. A barra superior fica com o logótipo, os avisos e as iniciais da conta numa linha e a pesquisa na linha seguinte. As tabelas fazem scroll dentro do próprio painel, sem alargar a página.

Enquanto a sessão carrega, as páginas privadas mostram apenas o logótipo e o indicador de carregamento, sem navbar pública nem rodapé, para que um gestor ou vendedor não veja a barra pública antes da sua.
