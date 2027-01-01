# Instruções para trabalhar no Muvi

## Leia o contexto e preserve o workspace

- Leia `docs/muvi-arquitectura.md`, `docs/mvp-implementacao.md`, `docs/mvp-evolucao.md`, `docs/mvp-experiencia.md` e os READMEs antes de alterar funcionalidades.
- Trate `muvi/` e `muvi-api/` como repositórios Git independentes; execute comandos Git dentro do projecto correcto.
- Versione documentação, assets, Compose, scripts e o tema Keycloak no repositório da raiz. Preserve os dois projectos como repositórios independentes, ignorados na raiz, sem os adicionar como gitlinks ou submódulos.
- Preserve alterações existentes, testes de domínio, configurações locais e dados do utilizador.
- Use exemplos versionados para configuração; mantenha credenciais, tokens, uploads, dependências e builds fora do Git.
- Mantenha o alcance do MVP: contas, empresas, catálogo, ofertas, stock, procura, pedidos, pagamento simulado, entrega, disputas, reputação e avisos.
- Documente decisões comerciais novas antes de automatizar transições ou alterar condições acordadas.

## Aplique Clean Architecture e DDD no backend

- Use Java 25, Spring Boot, JPA, PostgreSQL e Flyway.
- Organize cada módulo em `api`, `application`, `domain` e `infrastructure`, conforme a responsabilidade.
- Mantenha domínio e casos de uso independentes de Spring, JPA, HTTP e adapters.
- Coloque invariantes, objectos de valor e transições de agregados no domínio.
- Faça controllers dependerem de contratos de aplicação; implemente persistência e integrações em adapters de infraestrutura.
- Comunique entre módulos pelas portas de `application`; não importe controllers, repositórios ou entidades JPA de outro módulo.
- Preserve `accounts`, `catalog`, `offers`, `inventory`, `demand`, `orders`, `payments`, `delivery`, `disputes`, `reputation` e `notifications`.
- Separe produto, oferta, stock, procura e pedido.
- Associe novas compras e procuras à conta autenticada ou a uma empresa em que o actor é OWNER/TRADER. A API valida o participante na criação e na aceitação de propostas; preserve participantes e permissões de pedidos históricos.
- Mantenha um vendedor e uma oferta por pedido até existir uma alteração explícita desta regra.
- Preserve snapshots de título, unidade, preço, quantidade, endereço e condições.
- Adicione migrations novas; não reescreva migrations já aplicadas.
- Mantenha `ddl-auto: validate` e `open-in-view: false`.
- Preserve o teste de fronteiras arquitecturais e rejeite dependências que o façam falhar.

## Desenvolva regras com TDD

- Escreva um teste de comportamento que falhe antes de implementar ou alterar uma regra de domínio.
- Implemente a regra para fazer o teste passar e refactore mantendo a suite verde.
- Preserve os testes existentes; acrescente cobertura para regressões financeiras e de autorização.
- Teste idempotência, concorrência, isolamento dos participantes e transições inválidas.
- Teste reservas concorrentes e disputa versus libertação com transacções independentes.
- Verifique locks, NUMERIC, JSONB, migrations e imutabilidade também no PostgreSQL.
- Use uma base de testes isolada; não execute testes de integração na base de demonstração ou produção.
- Não acrescente testes que apenas reproduzam detalhes internos ou alterações visuais triviais.

## Preserve dinheiro, stock e tarefas duráveis

- Use `Money`, `BigDecimal` e NUMERIC para valores financeiros; não use `double` ou `float`.
- Associe sempre moeda ao valor e rejeite misturas de moedas.
- Rejeite preços com fracções de cêntimo e quantidades fora dos limites de precisão.
- Exija quantidades inteiras nas novas compras, procuras, mínimos de oferta, reposições e ajustes de stock. Rejeite fracções sem arredondar; preserve leitura e processamento de valores históricos, preços com cêntimos e atributos decimais como peso.
- Arredonde totais calculados e comissões com HALF_UP; rejeite pedidos cujo total seja zero.
- Serialize decimais como strings JSON e preserve a precisão no frontend.
- Reserve stock durante 15 minutos e liberte reservas expiradas sem pagamento apenas uma vez.
- Preserve reservas de cobranças pendentes de confirmação; consulte o parceiro antes de decidir o seu resultado.
- Use bloqueios de linha e versões para impedir stock negativo e actualizações concorrentes incompatíveis.
- Faça disputa e autorização de transferência disputarem o mesmo lock do pedido.
- Exija recepção e autorização antes de solicitar transferência. Ambas são decisões do comprador; só os prazos automáticos documentados em `docs/mvp-implementacao.md` as substituem, sem disputa, devolução ou troca em curso.
- Não acrescente nem altere libertações, cancelamentos ou reembolsos automáticos por tempo sem documentar primeiro a política comercial. Nunca apresente a autorização do comprador como a única forma de libertar o pagamento.
- Nenhum prazo automático pode deixar a parte que cumpriu sem o artigo e sem o dinheiro: o silêncio de quem deve agir passa à gestão ou favorece a outra parte.
- Preserve chaves de idempotência e rejeite a reutilização de uma chave com conteúdo diferente.
- Use uma referência estável por pedido e tipo de operação financeira.
- Conserve timeouts como pendentes e reconcilie antes de repetir uma operação externa.
- Mantenha partidas dobradas equilibradas; corrija movimentos por reversão, sem editar ou apagar linhas financeiras.
- Registe actor, instantes, referência externa e decisão nas operações auditáveis.
- Grave tarefas na outbox na mesma transacção da alteração comercial.
- Preserve reintentos, atraso crescente e recuperação das operações pendentes.
- Execute pagamentos simulados apenas nos perfis `local` e `test`; exiba claramente a simulação na interface.
- Configure comissão por `MUVI_COMMISSION_RATE`, mantendo zero por omissão.
- Não apresente o simulador como movimentação real de fundos.

## Aplique a gestão comercial ampliada

- Preserve preços e condições das propostas independentemente de alterações posteriores da oferta.
- Exija confirmação do vendedor para aceitar contrapropostas e mantenha versões nas alterações de negociação.
- Bloqueie a procura antes de alterar propostas ou aceitar um fornecedor; volte a ler a proposta depois de adquirir o lock.
- Encerre propostas concorrentes ao aceitar uma proposta; rejeite aceitação de propostas retiradas, recusadas ou ainda em contraproposta.
- Preserve a identidade do pedido HTTP da proposta para reconhecer reenvios mesmo quando os valores por omissão da oferta mudarem.
- Pause novas compras e propostas sem interromper pedidos existentes.
- Exija a versão esperada ao editar ou pausar uma oferta.
- Organize stock em lotes e aloque cada reserva ao pedido correspondente.
- Reserve por validade mais próxima, depois por data de criação e ID; exclua lotes expirados em Africa/Maputo.
- Preserve reservas de pagamentos incertos mesmo se o lote expirar entretanto.
- Exija motivo e actor para ajustes; impeça reduções abaixo das reservas e rejeite excesso de precisão no saldo agregado.
- Migre saldos e reservas anteriores para o lote inicial sem apagar dados nem recriar acontecimentos históricos.
- Preserve movimentos, revisões de propostas, mensagens e auditoria de reintentos contra edição ou remoção.
- Autorize mensagens e anexos apenas aos participantes e operadores; impeça VIEWER de enviar mensagens comerciais.
- Calcule totais do painel sobre todos os pedidos do participante; identifique listas recentes limitadas.
- Exclua pagamentos já transferidos dos fundos retidos; preserve valores de reembolso ainda pendentes.
- Valide campos e formatos dos atributos por categoria; mantenha-os opcionais e preserve leitura de produtos antigos.
- Exija motivo em reintentos manuais e rejeite repetição de tarefas concluídas.

## Preserve compras, logística e relatórios

- Guarde o carrinho na conta pessoal autenticada, com até 20 ofertas e quantidades inteiras; adicionar define a quantidade sem acumular reenvios nem reservar stock. Exija comprador para adicionar e confirmar; permita consultar/remover artigos depois de perder esse papel. Use a versão do carrinho nas alterações, rejeite ofertas próprias e preserve artigos indisponíveis para revisão/remoção.
- Exija revisão explícita dos preços/condições actuais e endereço antes do checkout do carrinho. Bloqueie a conta e as ofertas por ordem estável, crie um pedido por oferta numa única transacção e esvazie apenas após sucesso. Preserve idempotência da confirmação, reservas de 15 minutos e outbox, sem efectuar pagamentos. Mudanças posteriores exigem nova revisão; falhas não podem criar compras parciais.
- Guarde favoritos na conta pessoal e preserve idempotência natural ao guardar ou remover; limite-os a 200 ofertas.
- Compare até quatro ofertas e apresente preços, disponibilidade, unidades e condições actuais, incluindo ofertas pausadas.
- Mantenha endereços privados por participante; permita VIEWER consultar e OWNER/TRADER gerir.
- Exija versões e chaves de idempotência nos endereços; limite a 50 activos e preserve no máximo um principal por participante.
- Arquive endereços sem apagar dados e preserve o snapshot de endereço nos pedidos existentes.
- Exija revisão explícita ao reutilizar endereços e abra a oferta actual ao recomprar; não cobre nem reutilize preços antigos automaticamente.
- Autorize o vendedor a agendar e acompanhar apenas pedidos abertos, com fundos confirmados, sem disputa e ainda não recebidos.
- Exija versão no agendamento, hora futura e janela válida; interprete as horas introduzidas em Africa/Maputo.
- Grave actor, local, nota e instante nos eventos logísticos; preserve idempotência, outbox e histórico imutável.
- Impeça retrocesso de etapas e exija expedição antes de registar recolha, transporte ou aproximação.
- Mantenha a confirmação de recepção e a autorização financeira como decisões do comprador, substituídas apenas pelos prazos automáticos documentados; provas e códigos de entrega nunca as confirmam.
- Autorize a consulta logística aos participantes e operadores.
- Filtre relatórios pela data de criação em Africa/Maputo e limite o período a 366 dias inclusivos.
- Calcule totais sobre todos os pedidos do período, pagine os detalhes em grupos de 50 e exporte no máximo 5.000 pedidos sem truncagem silenciosa.
- Preserve decimais exactos, proteja o CSV contra fórmulas e identifique a simulação.
- Apresente os estados actuais dos pedidos e distinga o relatório comercial de um saldo histórico ou factura.

## Verifique identidade, permissões e ficheiros

- Autentique com Keycloak e valide assinatura, issuer, subject, expiração e audience `muvi-api`.
- Mantenha permissões comerciais no Muvi e verifique-as em cada recurso.
- Permita OWNER gerir membros e negociar, TRADER negociar e VIEWER consultar.
- Impeça VIEWER de criar pedidos, cobrar, confirmar operações simuladas ou autorizar transferências.
- Use os papéis comerciais acumuláveis `comprador` e `vendedor` e o papel exclusivo `gestor` do Keycloak. Exija comprador para iniciar compras/procuras e aceitar propostas; exija vendedor para publicar produtos/ofertas/propostas, alterar ofertas e gerir stock. Preserve o processamento dos pedidos e negociações existentes pelas permissões dos participantes.
- Trate gestor como acesso exclusivo de gestão, com precedência sobre comprador/vendedor e sobre permissões de empresa, incluindo o legado operator. Bloqueie rotas comerciais privadas e capacidades canBuy/canSell; mantenha consulta pública, perfil, notificações, comprovativos autorizados e gestão. Não apague nem recrie negócios históricos ao restringir o acesso.
- Trate pessoas e empresas como vendedores sob as mesmas regras; mantenha também as permissões OWNER/TRADER/VIEWER da empresa.
- Reserve as decisões de disputa e o painel operacional a `gestor`, preservando `operator` como compatibilidade. A gestão não permite representar outro comprador ou ignorar decisões financeiras explícitas.
- Devolva os papéis e capacidades em `/api/accounts/me`, adapte menus/formulários e impeça promoção de papéis pelo próprio utilizador. Use `scripts/configure-keycloak-roles.py` para configurar o realm existente sem recriar contas.
- Para tornar uma conta vendedora pela app, exija pedido próprio, decisão com motivo e versão por outro gestor e activação durável no Keycloak pela outbox. Não conceda papéis no pedido de inscrição nem através do JWT antigo; actualize a sessão pelo BFF depois da activação. Limite a conta de serviço a mapear `vendedor`, sem papéis administrativos amplos, e preserve histórico privado e imutável de pedidos/decisões. Guarde o e-mail do token (claim `email`) no pedido, em privado, e envie por tarefa própria da outbox (`SELLER_DECISION_EMAIL`) a decisão com o feedback, sem depender das preferências de avisos; sem e-mail ou com o canal desligado, não envie nem repita.
- Mantenha na navbar Mercado, Procura e o ícone da conta à direita para visitantes/compradores/vendedores; para gestores, mostre Operações e Vendedores, com o logótipo a abrir `/operations`. Ao clicar no ícone, abra um cartão com identidade, papéis e atalhos autorizados (Carrinho, Pedidos, Painel, Favoritos, Relatórios, conta, venda e gestão); sem sessão confirmada, mostre apenas entrada/registo e Como funciona no cartão. Feche por Escape, clique fora e navegação, preservando teclado e foco. Oculte pedidos, publicação, favoritos, painéis, gestão e controlos comerciais nas páginas públicas; depois do login, respeite os papéis e as permissões existentes. Preserve consulta pública de ofertas/procuras, entrada nas áreas privadas por autenticação e autorização obrigatória na API.
- Mantenha Authorization Code com PKCE, state e cookies HttpOnly no frontend.
- Mantenha a entrada com Google como forma principal de login, em primeiro e com mais destaque na app e no tema Keycloak, e email/palavra-passe como alternativa. O Google é fornecedor do Keycloak (docs/login-google.md), sem OAuth directo na app nem tokens Google guardados. O BFF só passa `kc_idp_hint` de uma lista fechada de fornecedores activos; contas Google recebem apenas o papel por omissão e ligar a uma conta existente exige a verificação do Keycloak.
- Depois do login, regresse à página interna de origem com query/âncora, mediante destino validado e associado ao state PKCE num cookie HttpOnly temporário. Sem destino válido, use `/operations` para gestores validados pela API e `/` nos restantes casos. Preserve as restrições de cada página, rejeite destinos externos ou de API e apague o destino no callback, incluindo falhas.
- Faça o navegador utilizar o BFF; não exponha access tokens ou refresh tokens ao JavaScript do cliente.
- Valide Origin nas mutações do BFF e limite as rotas encaminhadas.
- Mantenha os scopes básicos de identidade e roles associados ao cliente Keycloak.
- Preserve o tema de login Muvi em `infra/keycloak/themes/muvi`, os formulários e scripts de autenticação herdados e o português. Ao actualizar o Keycloak, compare `login/template.ftl` com a versão base. Use `scripts/configure-keycloak-theme.py` para activar o tema num realm local existente, sem reimportar ou recriar contas.
- Preserve ficheiros privados no armazenamento e sirva-os mediante autorização.
- Permita até oito fotografias ordenadas por produto, com a primeira como principal. Preserve `imageUrl` como compatibilidade e valide propriedade, formato e tamanho de todas as imagens da galeria.
- Vídeos de produto são links para vídeos públicos do YouTube, Facebook, Instagram ou TikTok, até 30 por produto, pela ordem do dono, editáveis com a versão do produto (docs/videos-produto.md). Valide no domínio sem acesso à rede: só HTTPS, hosts da lista fechada, sem credenciais nem porta, identificador por padrão estrito, URL canónico sem rastreio e sem repetidos; recuse links curtos. `videoUrls` omisso na edição preserva os vídeos e `[]` remove-os. No detalhe da oferta, carregue o leitor oficial só depois do clique, em iframe com sandbox e apenas das origens de `frame-src`, sem scripts nem miniaturas de terceiros, e mantenha sempre a ligação para a plataforma.
- Mantenha avaliações de produto independentes das avaliações do vendedor. Exija compra concluída e permissão do comprador, uma avaliação imutável por pedido, reenvio idempotente e rejeição de conteúdo diferente. Calcule estatísticas sobre todas as avaliações do produto e não exponha IDs privados na consulta pública.
- Na página do produto, mostre apenas as avaliações do produto; a reputação do vendedor fica na página pública do vendedor, e o botão “Avaliar vendedor” abre `/sellers/{id}?review=1#avaliar-vendedor` com o formulário aberto. Permita avaliar uma compra concluída sem sair da oferta. Consulte compras elegíveis em páginas de dez, incluindo todas as ofertas do produto e organizações históricas autorizadas; não derive elegibilidade dos 200 pedidos recentes. Preserve a privacidade e actualize a lista/classificação após publicar.
- Autorize comprovativos apenas ao proprietário, aos membros dos participantes e aos operadores.
- Marque imagens públicas de produtos explicitamente e valide a propriedade ao associá-las.
- Valide tamanho, formato e nome dos uploads.
- Não registe credenciais, tokens ou conteúdo privado nos logs.
- Declare as rotas públicas individualmente e mantenha a autorização dos recursos privados. A API e o BFF devolvem 429 com `Retry-After` ao atingir os limites.
- Descodifique imagens antes de as publicar, aplique a quota por conta e exija a verificação ClamAV no perfil de produção.
- Aceite confirmações externas apenas com assinatura válida e correspondência à operação durável. Faça chamadas ao gateway fora da transacção e aplique o resultado com o lock do pedido.

## Preserve a marca e as convenções do frontend

- Use Next.js, React, TypeScript e pnpm nas versões declaradas pelo projecto.
- Leia os guias relevantes em `muvi/node_modules/next/dist/docs/` antes de alterar APIs ou convenções do Next.js.
- Preserve o bloco de instruções gerado pelo Next.js em `muvi/AGENTS.md`.
- Utilize os logótipos de `assets/` e as cópias em `muvi/public/brand/`.
- Use os tokens de `app/globals.css` baseados em navy `#052551`, blue `#009FFD`, cyan `#00BDF0`, green `#8FE835` e teal `#008D80`.
- Defina tamanhos de letra apenas com a escala `--text-*` de `app/globals.css` (12 px no mínimo); não acrescente tamanhos fixos em px ou rem.
- Mantenha a pesquisa do mercado e das procuras no componente partilhado `SearchBar`, com os tokens dos controlos da aplicação, fundo branco, altura compacta de 48 px, botão navy com apenas uma lupa e nome acessível “Pesquisar”, sem borda nem anel exterior azul, tanto na página como na navbar. Mostre campo e botão numa só cápsula (`--search-radius`) com fundo cinzento suave, campo transparente e botão redondo de 40 px dentro, à direita, para a reconhecer como área editável, incluindo na navbar; preserve o foco visível com fundo azul suave em toda a cápsula e o indicador de teclado do botão.
- **Sistema visual do design «Mercado Muvi»** (`muvi/app/design.css`, `muvi/components/dx.tsx`): as páginas Pedidos, Painel, Notificações, Mensagens, Relatórios, Devoluções, Favoritos e as da conta (Endereços, Organizações, Moderação, Reclamações, Vender, Página do vendedor, Ser transportador) usam `<main class="dx">` e as classes `dx-*`, com valores copiados do design e par claro/escuro (`light-dark`) em tokens `--dx-*`. Nesses ecrãs a navbar, o rodapé e o menu lateral da conta seguem o design (largura `--page-width`, de 1240 px, alvos de 44 px, pesquisa com contorno, rodapé em azul-escuro com pílula de demonstração, menu da conta por grupos: Perfil, Comprar, Vender e transportar, Apoio). O título e a frase de cada secção da conta vêm de `components/account-heading.tsx`. O cartão de listagem de Favoritos já não usa `ImageShadow`. Novas páginas seguem estas classes; textos novos entram nos seis catálogos. O mercado (`/`) ainda não foi migrado para o design.
- Anime só mudanças com significado. O hover usa `--transition-hover` e apenas em `@media (hover: hover)`; `--duration-reveal` (450 ms) serve para revelar conteúdo, nunca botões nem campos. `prefers-reduced-motion` anula tudo.
- Use o mesmo fundo, canto e botão de fechar em todos os diálogos (`--overlay`, `--radius-dialog`, `.dialog-close`) e `useAnchoredPopover` nos painéis presos a um botão.
- Desenhe setas e símbolos em SVG (`ActionLabel`, `Stars`, `UiIcon`), porque a fonte Inter não os tem. Nos testes, procure botões e ligações pelo nome sem seta.
- Mostre quantidades com a unidade por extenso, no idioma escolhido, e as etapas dos pedidos com `stageLabel`.
- Aplique a pesquisa escrita na navbar (`useHoldNavbarSearch`) e os filtros escolhidos (`useEarlyChoices`) antes de a lista estar pronta, e conserve o destino próprio do formulário (`action` e `q`), que funciona sem JavaScript.
- Consulte «Padrões de interface e interacção» em `muvi/AGENTS.md` para as regras completas.
- Mantenha textos em português de Moçambique, moeda MZN/MT e datas no fuso Africa/Maputo.
- Use rotas e parâmetros de navegação em inglês; mantenha os textos da interface em português. Actualize os links, callbacks, testes e documentação ao mudar percursos; preserve links antigos por redireccionamentos permanentes e leitura dos parâmetros anteriores.
- Preserve navegação móvel, labels, foco visível, estados de carregamento e mensagens de erro.
- Mostre a seta de regresso (`BackTitle`/`BackButton`) à esquerda do título principal de cada página, na mesma linha, e não nas barras de navegação. Não a mostre em `/`, `/demands`, `/operations`, `/seller` nem nos destinos das barras laterais da gestão e do vendedor (`operationsSections` e `sellerSections` em `lib/back-navigation.ts`, alinhados com `components/gestor-shell.tsx` e `app/seller/[module]/page.tsx`); as páginas de detalhe mantêm-na. Volte à página anterior só quando ela pertence à app neste separador; sem histórico interno (link externo, novo separador, regresso do login), abra a página pai existente (`lib/back-navigation.ts`) e nunca saia da Muvi. Não repita links de texto “Voltar a…” junto da seta. Mantenha 40 px de área de toque, nome acessível “Voltar” e a seta espelhada em RTL.
- Na página de pedidos, apresente os filtros directamente, sem o bloco “Pedidos de” e sem o botão geral “Actualizar”. Use a conta autenticada por omissão e preserve consulta autorizada de organizações pelo parâmetro `participantId`, assim como as actualizações após acções e os links de detalhe.
- Gere ligações de avisos de pedido, pagamento, entrega e mensagens de pedido como `/orders?order={id}`. Preserve `/orders/{id}` nos avisos e links antigos e consulte o pedido pela API autorizada quando não estiver na primeira página.
- Na página de procuras, use a mesma largura do mercado, com duas colunas no telemóvel e cartões de pelo menos 270 px nos ecrãs maiores (até quatro colunas, cinco a partir de 1600 px), porque cada cartão mostra quantidade, prazo com aviso de urgência e “Enviar proposta”; expanda a negociação na largura da grelha. Aplique pesquisa FTS, filtros e ordenação no backend antes da contagem e paginação pública em grupos de 24. Preserve o limite de 200 das listas legadas e a pesquisa de localização sem distinção de acentos. Indique o total público e ofereça continuação manual, mantenha âmbito/participantes e negociação autorizados, e conserve os cartões quando falhar uma actualização.
- Preserve a grelha compacta do mercado, com até cinco colunas em ecrãs grandes e duas no telemóvel; acima de 700 px, cada cartão tem pelo menos 230 px e o número de colunas ajusta-se à largura. Mantenha preços completos, imagem sem corte e favoritos como controlo independente do link do cartão.
- Os filtros do mercado ficam visíveis no primeiro render a partir de 961 px e os das procuras a partir de 701 px (por CSS, no diálogo ainda sem `open`, que o navegador só abre depois de hidratar), para a lista não saltar. A partir de 1600 px o contentor do mercado e das procuras cresce para 1560 px e a grelha tem cinco colunas ao lado dos filtros; abaixo disso mantém-se o contentor de 1360 px e quatro colunas.
- Enquanto a sessão é confirmada na entrada do mercado e das procuras (`MarketEntry`), mostre o esqueleto da página seguinte (`MarketEntrySkeleton`, com as classes e a altura dos blocos da página verdadeira, para nada mudar de sítio quando ela chega), nunca só uma mensagem. A sombra dos cartões (`ImageShadow`) só pede a fotografia quando o cartão está a 200 px do ecrã, para não anular o carregamento diferido das imagens.
- **Quem procura e quem vende**: as cores vêm das duas pessoas do símbolo. Laranja (`--demand-*`) é sempre um pedido de compra e azul (`--offer-*`) é sempre uma oferta; não use laranja para decorar nem para avisos. O texto usa `--demand-ink`/`--offer-ink`, e `--demand-fill` leva sempre texto `--on-demand`.
- **Sombras**: `--shadow-card` (contorno, contacto e distância) substitui a linha dos cartões e dos painéis, `--shadow-raised` é o cartão levantado e `--shadow-action`/`--shadow-action-hover` são da acção principal. Não junte linha e sombra no mesmo cartão nem ponha sombra num painel dentro de outro; não escreva sombras novas à mão.
- **Entrada do mercado** (`MarketHero`, `lib/market-front.ts`): junta pedidos abertos a ofertas reais da mesma subcategoria e com o mesmo produto no nome (`lib/market-pairs.ts`); sem pares, fica só o texto. Os pares passam a cada 7 s, param com o rato, o foco, o separador escondido e o botão de pausa, e não passam com `prefers-reduced-motion`. Com pesquisa ou categoria no endereço é só uma faixa. Mostre apenas números e anúncios que a API devolve. A barra lateral dos filtros abre com o atributo `open`, nunca com `show()`, que dá foco ao primeiro campo e faz a página descer.
- **Cartões**: a lista de ofertas, procuras, sugestões e transportadores usa `ImageShadow` (`components/image-shadow.tsx`, `.image-shadow` em `app/globals.css`), com uma cópia desfocada da fotografia por baixo do cartão (ou, sem fotografia, a cor da categoria) e o cartão levanta-se 4 px ao passar o rato; é decorativa, sem `pointer-events`, e `prefers-reduced-motion` anula o movimento. Painéis, formulários, tabelas e cartões de gestão ficam sem o efeito e usam só a sombra em camadas (`--shadow-card`). Novos cartões de listagem envolvem-se com `ImageShadow`; não repita a técnica com `overflow: hidden` no cartão, que corta a sombra.
- A pesquisa de ofertas/procuras tolera acentos, erros simples e outras línguas da interface através de um glossário curado e versionado que expande a pesquisa para termos portugueses; nunca traduz anúncios. Consulte docs/pesquisa-multilingue.md.
- Na rolagem infinita do mercado, acrescente páginas sem duplicar ofertas, preserve filtros submetidos e ignore respostas antigas ao mudar a pesquisa. Mantenha continuação manual, opção de desactivar carregamento automático e nova tentativa explícita após falhas.
- Nas procuras, a pesquisa existe só na navbar (nome acessível “Pesquisar procuras”), ligada ao estado da lista; não repita um campo de pesquisa na página. Preserve a posição original da pesquisa ao entrar no mercado no desktop; até 700 px o hero do mercado não repete a pesquisa e usa-se a da navbar. Quando desaparecer ao rolar, integre o formulário dentro da navbar e reponha-o ao voltar acima. Reutilize o mecanismo partilhado das duas páginas. Preserve o espaço original, o texto, o foco e os filtros, em desktop e telemóvel; escrever não deve deslocar a página, e submeter por Enter ou pelo botão deve alinhar os resultados abaixo da navbar. Mantenha Mercado, Procura e o ícone da conta visíveis a partir de 1024 px. Até 1023 px (tablet e telemóvel), agrupe a navegação principal e o idioma num painel lateral aberto pelo botão de menu (hamburger), que recebe o foco ao abrir e fecha com Escape, toque no fundo ou navegação; mantenha visíveis o logótipo, o carrinho, os avisos e a conta com áreas de toque de pelo menos 40 px, mantenha a pesquisa na mesma linha com pelo menos 240 px entre 701 e 1023 px e numa segunda linha da navbar até 700 px, e ajuste o alinhamento dos resultados. Conta e publicação ficam no cartão da conta. Reponha a navbar ao sair dessas páginas.
- Na gestão, a barra lateral fica fixa a partir de 901 px. Até 900 px, abra-a num painel lateral pelo botão de menu (hamburger), com os grupos completos e o idioma no fim; o painel recebe o foco, prende o Tab, bloqueia o scroll da página, fecha com Escape, toque no fundo, navegação ou ao voltar ao desktop, e respeita RTL. Mantenha na barra o logótipo com GESTÃO, os avisos e a conta (só com iniciais) numa linha e a pesquisa por baixo, com áreas de toque de 44 px. As tabelas fazem scroll dentro do próprio painel, sem alargar a página.
- Enquanto a conta carrega (`AccountLoading`), mostre só o ecrã de carregamento, sem navbar pública nem rodapé: ainda não se sabe se a página usa a barra pública, a da gestão ou a do vendedor.
- Carregue dados comerciais da API; mostre indisponibilidade sem inventar ofertas, saldos ou estados.
- Guarde chaves de idempotência durante reintentos do mesmo envio.
- Preserve valores monetários como strings e formate-os sem conversão para `Number`.
- Use Server Components para leitura pública e componentes cliente para interacções.
- Mantenha URLs e credenciais de servidor fora de variáveis `NEXT_PUBLIC_`.

## Valide antes de concluir

- Execute `./mvnw verify` em `muvi-api/` com JDK 25.
- Execute a suite com PostgreSQL isolado e ambas as localizações Flyway indicadas no README.
- Execute `pnpm check` e `pnpm test` em `muvi/`.
- Execute `pnpm build:webpack` para reproduzir o build validado neste ambiente.
- Execute `pnpm test:e2e` com API, Keycloak, PostgreSQL e MinIO activos após alterações nos percursos comerciais.
- Configure `PLAYWRIGHT_CHROMIUM_PATH` quando utilizar um Chrome já instalado.
- Valide o Compose com `docker compose -f compose.yaml -f compose.proxy.yaml --profile app config --quiet`.
- Inspeccione a interface em desktop e telemóvel quando alterar layout ou identidade visual.
- Execute `git diff --check` em cada repositório.
- Preserve uma cópia estável do JAR em execução enquanto produzir novos builds.
- Relate verificações realizadas, decisões adoptadas e limitações concretas da entrega.
- Ao deixar o frontend local em execução para o utilizador, prefira o serviço `muvi-web-local.service` do systemd do utilizador descrito no README, independente do terminal. Preserve Node.js 24 no PATH, use Webpack se o Turbopack falhar e confirme HTTP 200 na aplicação e nas ofertas através do BFF.
- Actualize documentação e estas instruções quando alterar contratos, regras ou comandos de execução.

- A página inicial do gestor é `/operations`; ao abrir `/` ou `/demands` com sessão de gestor, encaminhe para operações sem mostrar o mercado. Valide a capacidade com a API, mantenha tokens no servidor e preserve a renovação pelo BFF. Dê destaque às disputas e atalhos para registos, tarefas e pedidos, com acesso às reclamações implementadas e sem inventar dados.

- Na gestão, pagine todos os pedidos na API em grupos de 20, com ordem estável e contagem global. Preserve o detalhe e a página nas actualizações, ignore respostas antigas e conserve a lista após falhas. Evite carregar simultaneamente a lista antiga de 500 pedidos no resumo.

## Idiomas da interface

A interface e o login disponibilizam português (por omissão), inglês, francês, mandarim em escrita simplificada, árabe, hindi e turco. A escolha fica num cookie de preferência durante um ano, disponível antes do login, com validação de origem e lista fechada de idiomas. As rotas em inglês, categorias/estados enviados à API e permissões mantêm-se. Traduções pertencem a catálogos versionados; conteúdo escrito por utilizadores, snapshots e identificadores não são traduzidos. O árabe usa direcção RTL. Valores são apresentados no idioma escolhido sem converter moeda nem perder precisão decimal; MZN/MT e Africa/Maputo mantêm-se. Apenas o catálogo seleccionado é enviado ao cliente. O idioma acompanha a entrada no Keycloak sem alterar autenticação ou papéis.

- Nos novos textos de interface use `useI18n()` no cliente e `getI18n()` no servidor, mantendo paridade e placeholders nos seis catálogos adicionais. Conserve valores canónicos de opções e chaves de atributos; traduza apenas a apresentação. Preserve espaços entre fragmentos e a precisão/escala apresentada nos formatos numéricos.

- Na pesquisa por raio, use localização actual apenas com permissão ou referência escolhida nas onze unidades provinciais. Mostre distância aproximada em linha recta; filtre no backend antes da paginação/limite, preserve anúncios sem coordenadas na pesquisa nacional e não infira pontos de locais desconhecidos. Preserve `geo` em alterações de estado/preço e não guarde a origem da pesquisa na conta.

- Preserve FTS PostgreSQL em ofertas/procuras: até 200 caracteres, todos os termos úteis, configuração portuguesa sem acentos e maior peso no título. Aplique texto/categoria/raio/ordenação antes de contar, paginar ou limitar; relevância por omissão com texto, ID como desempate. Mantenha projecções públicas transaccionais e testes PostgreSQL isolados; H2 é apenas alternativa portátil.

- Preserve tolerância a erros sobre as palavras públicas dos anúncios: FTS completo primeiro na relevância, candidatos `pg_trgm` confirmados por edições limitadas e flexões portuguesas; todos os termos úteis continuam obrigatórios. Não aproxime termos de até três caracteres ou acima dos limites documentados. Mantenha filtros antes da contagem/limite, índices transaccionais e configuração de trigramas local à transacção.

- Preserve o catálogo público hierárquico de 16 categorias e 81 subcategorias, definido na API. `subcategory` é opcional e deve pertencer à categoria; mudar o pai limpa o filho na interface. Filtre na base antes de contar/paginar/limitar, inclua o nome público da subcategoria no FTS e mantenha registos antigos com subcategoria nula visíveis na categoria geral. Uma procura classificada só aceita ofertas da mesma subcategoria; procuras antigas conservam a compatibilidade por categoria/unidade.

- Na edição de produto, exija autor vendedor e versão; preserve unidade, snapshots e fingerprint da criação. Aceite reenvio idêntico da revisão imediatamente anterior, rejeite conflitos e valide propriedade das novas imagens. Actualize todas as ofertas na pesquisa sem alterar preços/stock.

- Nos filtros de ofertas, preserve preços exactos inclusivos em MZN, disponibilidade não expirada após reservas e até cinco atributos canónicos da categoria. Aplique todas as condições antes de contar/paginar; sincronize a projecção de atributos na criação/edição e limpe os atributos dependentes ao mudar de categoria.

- Preserve a página pública do vendedor com ofertas activas paginadas e avaliações agregadas sobre todo o histórico. Publique só apresentação explícita/nome comercial e área de atendimento; não exponha contactos nem IDs privados das compras. Edição exige vendedor próprio ou OWNER da empresa e versão; TRADER/VIEWER não editam a apresentação.

- Reclamações são privadas do autor e da gestão, com listas de vinte, versões e histórico imutável. Exija motivo nas decisões, rejeite decisão sobre caso próprio e preserve idempotência de criação/mensagens/decisões. A denúncia não altera automaticamente fundos, stock ou anúncios.

- Email/SMS são opt-in, desligados por omissão, com contactos privados confirmados por códigos cifrados de dez minutos/cinco tentativas. Preserve avisos internos e envie externamente por tarefas separadas, voltando a validar preferência e participação. Não exponha contactos/códigos na outbox/logs; SMTP pode duplicar após aceitação incerta.

- Emails de pedidos e código de acompanhamento (docs/acompanhamento-pedidos.md): cada pedido tem um código público imutável `MV-XXXX-XXXX-XXXX` (60 bits) consultável em `/track?code=` e `GET /api/public/order-tracking/{code}` (no-store, noindex, 30/min), só com título, quantidade, etapa, transportador, previsão e instantes; nunca preços, estados financeiros, endereço, nomes, contactos, notas ou posições. Comprador, vendedor e transportador recebem por omissão emails dos avisos de pedido/pagamento/entrega/viagem (excepção ao opt-in), desligáveis por conta com versão; vão para o email de avisos confirmado ou, sem ele, para o email verificado do Keycloak, por tarefa `ORDER_EMAIL` que revalida canal, preferência, endereço e participação.

- Pagamentos externos usam ponte configurável, HTTPS e IDs duráveis, com pedidos imutáveis. Respostas incertas ficam pendentes; nunca converta referências de outro parceiro. Preserve o simulador apenas em local/test e derive simulation/paymentsAvailable do adapter. Backups são privados e a recuperação automática só cria bases muvi_restore_*; métricas exigem token dedicado e rede interna.

- Na página pública do vendedor, permita avaliar uma compra concluída com estrelas e comentário até 1.000 caracteres. Consulte compras privadas em páginas de dez, incluindo organizações históricas com permissão de negociação, sem depender dos pedidos recentes. Preserve uma avaliação imutável por pedido, reenvio idêntico, conflito para conteúdo diferente, bloqueio de gestores, privacidade pública e independência das avaliações do produto.

- Moderação tem decisão com motivo/versão/idempotência, histórico imutável e contestação privada. Suspensões bloqueiam novas ofertas/propostas/compras e são filtradas antes da paginação; pedidos existentes continuam processáveis. Preserve a pausa voluntária ao repor actividade e a precedência do gestor.

- Transportadores têm cadastro próprio/OWNER, aprovação do gestor e tarifa base + preço/km inteiro por distância aproximada pela estrada (OSRM próprio; raio de recolha em linha recta), com limites de cobertura. Sem serviço de rotas em produção, não ofereça opções por distância; só `local`/`test` aproximam pela linha recta. O vendedor pode definir entrega própria fixa ou por distância e levantamento gratuito. Exija cotação privada revista, endereço/versões válidos e snapshot imutável em pedidos/carrinho/propostas; alterações requerem nova revisão. Novas cotações usam PLATFORM: cobre produtos e transporte juntos; após a recepção e a autorização, do comprador ou automática pelos prazos, distribua produtos ao vendedor e transporte ao prestador, com operações/referências estáveis. Comissão só nos produtos; conclusão só após todas as transferências confirmadas. Preserve DIRECT nos pedidos antigos. Carriers recebem apenas informação logística autorizada, com endereço após pagamento; não podem receber compras nem decidir fundos em nome do comprador.
- Destino da compra (`docs/modulo-transportador.md`, «Destino no mapa»): o ponto pode vir do mapa, do GPS, do endereço guardado ou de uma referência, e a interface diz sempre qual. O mapa (`DeliveryDestination`/`DeliveryMap`) só carrega a pedido, nunca o abra sozinho nem peça mosaicos antes; sem ele, a compra segue pela referência. Só confirme um ponto por acção explícita e a partir do zoom 14. O ponto do endereço é privado e opcional: conserve-o ao editar, retire-o quando província, cidade ou endereço mudam e só o guarde a pedido. As respostas dos pedidos não levam as coordenadas do destino; não as mostre ao vendedor, ao transportador nem ao motorista. Um destino longe da estrada só permite levantamento e explica porquê.

- Módulo do transportador (fase 1, docs/modulo-transportador.md): área `/carrier` e vista `/driver`. Frota, motoristas, escalões por peso, documentos e viagens pertencem ao transportador e são geridos pelo próprio/OWNER/TRADER, com versões e chaves; VIEWER consulta. O papel de motorista é do Muvi (convite de uso único, hash, sete dias), não do Keycloak. O motorista vê só as viagens atribuídas, sem preços nem pagamentos, e o endereço só após pagamento; regista recolha, acompanhamento e entrega, mas não desiste nem decide fundos. O código de entrega de quatro dígitos é só prova, bloqueia ao quinto erro e nunca confirma a recepção. Gestor verifica documentos com motivo/versão.
- Acompanhamento da mercadoria (`/orders/{id}/tracking`, `/track/{token}`, `/operations/deliveries`): posição só do GPS do motorista entre recolha e entrega, no máximo uma por minuto, e nunca devolvida como coordenadas; progresso aproximado pela estrada (distância restante guardada com cada posição; linha recta proporcional só se o OSRM falhar, identificada no ecrã) com a referência provincial mais próxima. IVA e comissão estimada aparecem só ao vendedor e à gestão. Ocorrências e posições são imutáveis, com nova previsão obrigatória no atraso, e nunca alteram fundos. A ligação partilhada é do comprador, com token de 256 bits só em hash, até cinco activas, revogável, inválida após recepção/cancelamento ou 30 dias, sem preços, endereço nem contactos, e só inclui o código se o comprador escolher. O aviso de chegada é revalidado no envio; a data de libertação mostrada ao vendedor é estimativa.

- Devoluções/trocas são processos privados por pedido recebido, totais ou parciais, com motivo/evidências, resposta do vendedor, retorno, substituição e conclusão pelo comprador. Enquanto houver um em curso, a transferência ao vendedor fica suspensa. Uma devolução recebida pelo vendedor e concluída reembolsa as unidades devolvidas. O silêncio do vendedor depois de o artigo sair do comprador passa o caso à gestão e nunca o encerra; a gestão decide entre `REFUND` e `CLOSE` (sem reembolso). Escalação conserva a etapa e exige gestor sem participação própria. Preserve versões/chaves, histórico imutável, permissões das empresas, listas paginadas e snapshots da compra. Regras completas em `docs/mvp-implementacao.md`.

- Conversas antes da compra são privadas e ligadas à oferta/comprador pessoal, com uma conversa reutilizável por par. Iniciar exige comprador, oferta activa e vendedor distinto; o envio inicial cria a conversa. Preserve mensagens/anexos imutáveis, chaves globais por autor, timestamps em microssegundos, paginação de vinte conversas/cinquenta mensagens e avisos duráveis. Participantes continuam após pausa/perda de papel; OWNER/TRADER escrevem e VIEWER consulta. Gestor só consulta por rota operacional. Conversas não alteram preço, stock nem criam pedidos.

- Respostas a avaliações pertencem ao vendedor da compra ou OWNER/TRADER autorizado, uma resposta pública imutável por avaliação de produto/vendedor. Reenvio idêntico é idempotente, conteúdo diferente é recusado e a nota/comentário original e agregados mantêm-se. A resposta pública contém só texto/data; preserve IDs privados internos e o contrato antigo de quatro campos. Denúncias usam PRODUCT_REVIEW/SELLER_REVIEW validados e permanecem privadas do autor/gestão, com ligação pública `/reviews/{PRODUCT|SELLER}/{id}`. Gestores não respondem comercialmente; denúncias não alteram automaticamente classificações, anúncios, stock ou fundos.

- No fim da oferta, mostre produtos relacionados da mesma categoria com rolagem infinita em páginas de doze, priorizando subcategoria e publicação recente/ID, uma oferta elegível por produto e sem repetir o produto aberto. Filtre pausas, suspensões e stock disponível não expirado antes do limite; não preencha com categorias alheias. Use os cards/grelha do mercado, primeira leitura pública no servidor independente do detalhe e continuação pelo BFF, sete idiomas, deduplicação por produto e cancelamento/ignorância de respostas antigas. Preserve a lista nas falhas, nova tentativa explícita, botão manual e opção de desactivar o automatismo; pare no fim e oculte a secção sem resultados.

- Preserve SEO público de ofertas/vendedores: canónicos de APP_ORIGIN sem parâmetros de compra, Open Graph/Twitter e imagens PNG apenas com dados públicos. Escape JSON-LD, preserve preços exactos, mínimos, disponibilidade e avaliações independentes, e distinga Person/Organization. Sitemap descobre todo o catálogo em páginas de mil, excluindo pausas/suspensões e contas privadas antes da contagem; falhas não produzem catálogo vazio. Mantenha 404 para inexistentes, noindex para indisponibilidade/restrições/áreas privadas e indexação explicitamente configurável, desligada por omissão em local/staging. Não derive URLs de Host, não exponha contactos nem invente datas, condições ou identidades.

- Variantes usam size/color/capacity, até 24 caracteres por opção e 50 combinações imutáveis por produto/vendedor. Cada combinação tem oferta, preço e stock/lotes próprios; não some reservas entre variantes. Publique o lote de variantes atomicamente, com autorização comercial, chave sobre todo o conteúdo e exclusão de duplicados normalizados. Preserve ofertas antigas sem variante, snapshots identificados pela combinação e carrinho/propostas com oferta exacta. Trocar variante abre a sua URL e reinicia quantidade/cotação/revisão; mantenha edição de preço/stock pelos controlos existentes. Inclua valores no FTS/aproximação e actualize índices na transacção; preserve SEO, avaliações partilhadas do produto, sete idiomas e filtros anteriores à paginação. Consulte docs/variantes-produto.md.

- Pesquisas guardadas são privadas da conta, até 50, com papéis por alvo OFFERS/DEMANDS, chave integral, versões e recibo inactivo após remoção. Retomar reinicia o instante de activação. Novas publicações usam descoberta durável em lotes de cem na outbox, sem atrasar pagamentos; filtrar o anúncio concreto por FTS/raio/preço/atributos e revalidar compatibilidade/permissões de empresa. Não avisar sobre anúncios anteriores, próprios ou indisponíveis nem criar negócios automaticamente. O detalhe público de procura só mostra OPEN não expirada. Preserve href público validado nos avisos e os sete idiomas. Consulte docs/expansao-descoberta-comercio.md.

- Acompanhamentos de ofertas são opt-in pessoais, até 200 activos, com versões de configuração separadas do estado observado. Comprador acompanha preços/disponibilidade de outros vendedores; vendedor próprio/OWNER/TRADER configura stock baixo inteiro e validade de 1–90 dias. Preços observados conservam moeda/precisão. Movimentos e alterações gravam sinais duráveis, complementados por varrimento por minuto em lotes de cem; alertas têm prioridade inferior às finanças. Revalide negociação e suspensões, deduplique por transição/lote e preserve reservas incertas. Favoritar não subscreve alertas.

- Filtros size/color/capacity normalizam as opções como na publicação, exigem a mesma oferta e precedem contagem/paginação; preserve a identidade idempotente das pesquisas guardadas antigas sem opções.

- Importação CSV é privada, limitada a 200 registos/512 KiB UTF-8 e pré-visualização de 24 horas. CREATE cria produtos/variantes e RESTOCK adiciona lotes sem substituir saldos; confirmação com fingerprint/versão é integral e idempotente. Revalide permissões e conflitos com conta/ofertas/stock bloqueados; conserve recibos confirmados. Pré-visualizações pendentes podem ser descartadas pelo autor.

- Indicadores por oferta são privados de conta/empresa autorizada, paginados em vinte e limitados aos últimos 90 dias. Visualizações são aproximadas e deduplicadas por identificador diário HttpOnly; respeite DNT, exclua visitas próprias e omita IP/contactos. Conversas/carrinhos/pagamentos usam factos do servidor; abandono exige janela completa de 24 horas. Pesquisas sem resultados omitem números/emails/símbolos e só expõem agregados de três observações. A retenção de observações não remove históricos comerciais.

- Preços por volume pertencem à oferta/variante, até dez escalões inteiros crescentes e preços MZN decrescentes abaixo da base. Versão e lock da oferta protegem configuração/preço base. Compras com escalões exigem revisão actual; o carrinho inclui preço/escalão na revisão e continua atómico. Preserve preços negociados e o snapshot pricing do pedido; novos preços nunca reescrevem compras.

- Documentos de pedidos são PDFs privados de consulta, baseados exclusivamente em snapshots comerciais; participantes usam a rota normal e gestores a operacional. Preserve recursos externos bloqueados, fontes licenciadas nos sete idiomas/RTL, cache no-store, valores exactos e validação visual. Descarregar não altera logística nem fundos.

- A PWA guarda só recursos da página offline e até quarenta cópias públicas seleccionadas de GET anónimo por sete dias. Nunca guarde HTML autenticado, APIs privadas, PDFs, cookies/tokens ou pesquisas nem enfileire mutações. Preserve data de carregamento, sete idiomas/RTL e decisões comerciais online com revisão actual. Rascunhos de texto de ofertas/procuras pertencem à conta neste navegador, excluem ficheiros/segredos e expiram em sete dias; recuperar não publica. Logout deve cancelar gravações pendentes em todos os separadores e remover os rascunhos; um envio desconhecido não é repetido após recarregar.

- Web Push exige consentimento por dispositivo, HTTPS e VAPID na API. Cifre a subscrição em repouso, restrinja destinos a serviços de push conhecidos, revogue no logout e revalide acesso e leitura antes do envio pela outbox. Use um aviso genérico nos sete idiomas e abra apenas a caixa privada de notificações. Consulte docs/notificacoes-web-push.md.

- Recomendações de procuras para vendedores (`/api/recommendations/demands`, `/demands/recommended`) apenas ordenam procuras públicas elegíveis. Mantenha os filtros obrigatórios na base antes do limite de candidatos, a compatibilidade das pesquisas guardadas, as permissões de negociação da empresa, a exclusão de procuras próprias/já respondidas e o cursor keyset independente do relógio. Não altere preços, stock ou propostas e não exponha o comprador.

- Fornecedores sugeridos (`/api/recommendations/demands/{id}/suppliers`) são privados de quem pode consultar a procura como comprador, mostram um vendedor por oferta compatível, excluem o comprador, as empresas consultáveis e quem já propôs, e nunca avisam vendedores nem criam propostas. Convites exigem nova decisão documentada.

- Ofertas semelhantes (`/api/recommendations/offers/{id}/similar`) são públicas e iguais para todos os visitantes: não usam sessão nem histórico. Mantêm os filtros públicos do feed relacionado, uma oferta por produto, a mesma subcategoria quando existe e a pontuação v1 documentada. O feed «Outras ofertas» mantém o seu contrato.

- «Para si» é opt-in e desligado por omissão. Use apenas compras, favoritos, carrinho e pesquisas guardadas de ofertas da conta pessoal; nunca associe visualizações à conta. Calcule a afinidade em cada pedido sem a guardar e grave só a preferência versionada. Activar exige comprador; desactivar é sempre permitido; gestores ficam bloqueados.
- Etapa 5 (preparação): impressões, aberturas e conversões de recomendações são anónimas, verificadas e retidas 90 dias; a gestão vê a prontidão em `/operations/recommendations`. Não treine nem ligue um modelo sem os mínimos medidos; quando ligado, só reordena ofertas semelhantes e «Para si», com as regras como alternativa.
