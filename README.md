# Muvi — marketplace em Moçambique

MVP com contas pessoais e empresas, catálogo, ofertas, stock, procura e propostas, pedidos, entregas, disputas, avaliações e painel operacional. O processo de pagamento é simulado, conforme solicitado: cobrança, retenção, comissão, transferência, reembolso, timeout e reconciliação têm estado persistente.

## Estrutura do workspace

| Área | Directório | Base |
| --- | --- | --- |
| Frontend | [`muvi/`](muvi/README.md) | Next.js 16, React 19, TypeScript, Node.js 24 |
| API | [`muvi-api/`](muvi-api/README.md) | Java 25, Spring Boot 4, JPA, PostgreSQL, Flyway |
| Chat e email | [`muvi-chat/`](muvi-chat/README.md) | Go, MongoDB, RabbitMQ, SMTP |
| Infraestrutura e documentação | Raiz, `infra/`, `scripts/`, `docs/` e `assets/` | Compose, Keycloak, monitoria e guias |

O frontend e a API têm repositórios Git próprios em `muvi/` e `muvi-api/`. O repositório da raiz versiona o chat, os ficheiros Compose, a infraestrutura, a documentação e os recursos partilhados. Execute os comandos Git no directório do repositório que pretende alterar.

Consulte [a análise dos documentos, assets e decisões do MVP](docs/mvp-implementacao.md) e [a evolução funcional](docs/mvp-evolucao.md) e [compras, logística e relatórios](docs/mvp-experiencia.md). Os logótipos originais estão em `assets/`; a interface usa uma paleta azul, verde e ciano.

## Executar com Docker

Para disponibilizar notificações da PWA com a aplicação fechada, configure o [Web Push](docs/notificacoes-web-push.md) na API.

Configure `.env` a partir do exemplo; mantenha este ficheiro fora do Git.

SEO e partilha de ofertas/vendedores usam a origem pública configurada, metadados próprios, imagens PNG e `/sitemap.xml`. A indexação fica desligada por omissão: active `MUVI_SEO_INDEXING_ENABLED=true` apenas no domínio público validado; no frontend sem Compose use `SEO_INDEXING_ENABLED=true` e `APP_ORIGIN`. Consulte [a política de SEO](docs/mvp-experiencia.md#seo-e-partilha-pública).

```sh
cp .env.example .env
docker compose --profile app up --build -d
```

| Serviço | Endereço local |
| --- | --- |
| Aplicação | http://localhost:3000 |
| API / OpenAPI | http://localhost:8080/swagger-ui/index.html (desligado por omissão; ver `muvi-api/README.md`) |
| Keycloak | http://localhost:8081 |
| MinIO | http://localhost:9001 |
| PostgreSQL | localhost:5434 |

As credenciais em `.env.example` e as contas do realm são exclusivamente de demonstração local. As contas `comprador`, `vendedor` e `operador` usam a password `muvi-demo-2026`. O operador tem acesso ao painel em `/operations`. O perfil `local` cria seis ofertas e uma procura na base de dados.

Os papéis comerciais **comprador** e **vendedor** podem ser acumulados. **Gestor** é exclusivo de gestão: prevalece sobre quaisquer papéis comerciais e bloqueia compras, procuras e outras operações comerciais. O vendedor actua individualmente ou por uma empresa; o gestor administra as operações da plataforma em `/operations`. A conta de demonstração `operador` tem o papel de gestor e usa `/operations` como entrada por omissão; o logótipo e a página inicial regressam à gestão. Compras novas podem pertencer à conta autenticada ou a uma empresa em que o actor seja OWNER/TRADER. Os pedidos existentes conservam as suas permissões.

Num Keycloak já existente, configure os papéis sem recriar contas:

```sh
python3 scripts/configure-keycloak-roles.py
# Para acrescentar papéis a uma conta existente:
python3 scripts/configure-keycloak-roles.py --user nome-do-utilizador --roles comprador vendedor
```

Novos registos recebem comprador por omissão. Para começar a vender, abra **A minha conta → Vender no Muvi**, apresente a actividade e aguarde a análise de outro gestor em **Operações → Pedidos de vendedor** (`/operations/sellers`). Aprovar ou recusar exige motivo; uma recusa permite novo pedido. Depois da activação, “Actualizar acesso” renova a sessão e disponibiliza a publicação. As atribuições existentes são preservadas; `operator` continua compatível com gestor. Os restantes papéis continuam a ser atribuídos pelo administrador no Keycloak ou pelo script local. Consulte [as regras dos papéis](docs/mvp-implementacao.md#papéis-da-plataforma).

Para configurar a activação de vendedores no Keycloak local já existente, execute uma vez:

```sh
python3 scripts/configure-seller-onboarding.py
# Reinicie a API para carregar a credencial guardada no .env local.
```

O script cria a conta de serviço confidencial `muvi-seller-onboarding`, com permissões finas para mapear apenas `vendedor`, sem `manage-users` ou `realm-admin`. Usa a credencial administrativa local de `.env` para a configuração e guarda a credencial de serviço apenas nesse ficheiro, fora do Git. A API usa `MUVI_SELLER_KEYCLOAK_URL`, `MUVI_SELLER_CLIENT_ID`, `MUVI_SELLER_CLIENT_SECRET` e `MUVI_SELLER_ROLE_ID`; o Compose ajusta o endereço interno do Keycloak. Sem integração disponível, a aprovação fica em activação, com reintentos duráveis e recuperação auditada em Operações. Não há promoção pelo próprio utilizador. Os dados e o histórico dos pedidos são privados.

O Keycloak usa o [tema Muvi](infra/keycloak/themes/muvi/README.md), com a identidade visual da aplicação e português por omissão. Para actualizar uma instalação existente, execute `docker compose up -d --no-deps keycloak` e, depois do arranque, `python3 scripts/configure-keycloak-theme.py`. As contas e configurações existentes são preservadas. Configure `MUVI_APP_ORIGIN` em `.env` com a origem pública da app para os links de regresso ao mercado; use `http://localhost:8088` quando essa for a porta em utilização.

A [entrada com Google](docs/login-google.md) é opcional: crie um cliente OAuth no Google Cloud, preencha `MUVI_GOOGLE_CLIENT_ID`/`MUVI_GOOGLE_CLIENT_SECRET` no `.env` e execute `python3 scripts/configure-keycloak-google.py`. `MUVI_GOOGLE_LOGIN_ENABLED=true` mostra também «Continuar com Google» na app.

## Desenvolver nos dois projectos

Inicie apenas os serviços de infraestrutura:

```sh
docker compose up -d postgres keycloak minio
# Configure JAVA_HOME para um JDK 25.
python3 scripts/run-api-local.py
```

Para ver a aplicação com um catálogo de demonstração completo (44 ofertas com fotografia, dez vendedores e doze pedidos de compra), crie uma vez a base própria e arranque a API com `--demonstracao`. A base `muvi` não é alterada; os ficheiros ficam em `var/demonstracao`, os prazos dos pedidos voltam a contar em cada arranque e os avisos por email ficam desligados.

```sh
docker compose exec postgres createdb -U muvi muvi_showcase
python3 scripts/run-api-local.py --demonstracao
```

O catálogo está em [`demonstracao/`](demonstracao/CREDITOS.md). Só existe no perfil `local`.

Noutro terminal:

```sh
cd muvi
pnpm install --frozen-lockfile
cp .env.example .env.local
pnpm dev
```

Não sobrescreva ficheiros de configuração local existentes. O script da API carrega as variáveis de `.env`; o Spring Boot, isoladamente, não lê esse ficheiro. Os READMEs dos projectos descrevem as alternativas e os testes.

### Manter o frontend activo fora do terminal

Em Linux com systemd do utilizador, execute na raiz do workspace, com Node.js 24 no `PATH`:

```sh
systemd-run --user --unit=muvi-web-local --collect \
  --property=WorkingDirectory="$PWD/muvi" \
  --property=Restart=on-failure --property=RestartSec=3 \
  --property=StandardOutput=null --property=StandardError=journal \
  --setenv=PATH="$PATH" \
  "$(command -v node)" "$PWD/muvi/node_modules/next/dist/bin/next" dev --webpack --port 8088

systemctl --user status muvi-web-local.service
systemctl --user restart muvi-web-local.service
# Para parar:
systemctl --user stop muvi-web-local.service
```

Abra http://localhost:8088. O serviço é independente da sessão do terminal e reinicia o processo em caso de falha; não está configurado para arrancar automaticamente após reiniciar o computador. O Webpack evita a falha local do Turbopack ao criar o processo de compilação de CSS. O `PATH` é necessário também para os processos filhos do Node. A saída normal é descartada para não guardar URLs de callbacks de autenticação; os erros ficam no journal do utilizador. Pare o serviço antes de o criar novamente com opções diferentes. A API e os serviços de infraestrutura precisam de continuar activos.

## Percurso de demonstração

1. Entre como `comprador`, abra uma oferta, escolha a quantidade e clique em “Comprar agora”. Reveja o endereço e confirme em “Criar pedido”.
2. Simule pagamento ou timeout; confirme a operação pendente no simulador.
3. Entre como `vendedor` noutro navegador e registe a expedição com observações ou comprovativo.
4. Confirme a recepção como comprador e autorize a transferência.
5. Avalie o vendedor depois da conclusão.

Experimente também `/dashboard` para acompanhar resultados e prioridades, e `/my-offers` para gerir preços, pausa, lotes e correcções de stock. Em `/demands`, negocie preço e condições antes de aceitar uma proposta. Nos detalhes de `/orders`, consulte a cronologia e converse com o outro participante usando anexos privados. O operador consulta comprovativos e recupera tarefas com falha mediante motivo registado.

Guarde ofertas em `/favorites` e compare até quatro opções. A conta separa perfil, organizações, notificações e endereços; em `/account/addresses`, mantenha endereços pessoais ou da empresa e reutilize-os no checkout. O vendedor agenda a entrega e regista o percurso nos detalhes do pedido. Consulte `/reports` para filtrar o período e exportar CSV; “Comprar novamente” abre uma nova confirmação com as condições actuais.

Para comprar várias ofertas, escolha a quantidade nos detalhes e use **Adicionar ao carrinho**. Abra **Carrinho** no cartão da conta (`/cart`), ajuste ou remova artigos e reveja preços, condições e endereço. Confirmar cria um pedido por oferta e reserva o stock durante 15 minutos, sem efectuar pagamentos. Uma falha conserva o carrinho inteiro; repetir a mesma confirmação recupera os pedidos já criados. O carrinho é privado, persistente e limitado a 20 ofertas.

Em **Frotas & Envios** (`/carriers`), consulte o transportador de demonstração do perfil `local`. Para experimentar a cotação, reveja a compra de uma oferta em Maputo ou na Matola e indique um endereço dentro da cobertura. A conta `vendedor` pode consultar o cadastro e as suas entregas em `/account/carrier`. Novos cadastros enviados por vendedores aguardam decisão em `/operations/carriers`.

Para testar reembolso, abra uma disputa enquanto os fundos estão retidos e a transferência não foi autorizada; resolva-a como `operador`. A decisão e o seu autor ficam registados.

## Verificar

```sh
cd muvi-api
./mvnw verify
```

```sh
cd muvi
pnpm check
pnpm test
pnpm build:webpack
pnpm exec playwright install chromium
pnpm test:e2e
```

Os testes E2E precisam da aplicação, API, Keycloak e MinIO activos com as contas locais. Criam ofertas, endereços, pedidos e uma conta de teste para validar a inscrição de vendedor; esse percurso exige a integração acima configurada. Configure `PLAYWRIGHT_CHROMIUM_PATH` para usar um Chrome já instalado e `PLAYWRIGHT_BASE_URL` para outro endereço. Defina `PLAYWRIGHT_EMAIL_ENABLED=true` ou `PLAYWRIGHT_SMS_ENABLED=true` se o canal correspondente estiver activo na API durante o teste das preferências. O build Webpack é a alternativa validada neste ambiente; `pnpm build` mantém o padrão Turbopack do Next.js.

## Proxy e CI

Cada projecto tem uma pipeline `.gitlab-ci.yml`. A API valida também contra PostgreSQL numa base de testes isolada. As pipelines verificam e constroem artefactos; não publicam a aplicação.

Para usar o proxy local, execute `docker compose -f compose.yaml -f compose.proxy.yaml --profile app up --build -d` e abra http://localhost:8088. O cliente Keycloak importado aceita os callbacks de 3000 e 8088. Num realm já existente, actualize os redirect URIs e web origins no cliente; a importação no arranque não substitui realms existentes.

Os exemplos HTTPS estão em `infra/traefik/`. Configure domínios, certificados, persistência ACME, URLs do Keycloak, callbacks e `APP_ORIGIN` na implantação. O Compose entregue usa o modo de desenvolvimento do Keycloak e HTTP local.

Gerencie alterações com `git -C muvi status` e `git -C muvi-api status`. Consulte as instruções imperativas em [agents.md](agents.md).

A interface Muvi e o login suportam português, inglês, francês, mandarim (simplificado), árabe, hindi e turco. A escolha fica no cartão da conta em **Idioma**, também para visitantes. Para activar os idiomas num Keycloak local já existente, execute `python3 scripts/configure-keycloak-theme.py`; o script preserva contas, clientes e permissões. Português continua por omissão. Veja `muvi/README.md` para catálogos e validação.

Para o comprador marcar o destino no mapa, defina `MUVI_MAP_STYLE_URL` no `.env` (por exemplo, `https://tiles.openfreemap.org/styles/liberty`). Vazio esconde o mapa. Consulte [as regras do destino](docs/modulo-transportador.md#distâncias-por-estrada-iva-e-comissão).

A pesquisa do mercado e das procuras permite definir raio/distância a partir da localização actual ou de um ponto escolhido nas onze unidades provinciais. Consulte [a política de proximidade](docs/mvp-experiencia.md#pesquisa-por-raio-e-distância); distâncias são aproximadas em linha recta.

Iniciar sessão a partir de uma página regressa ao mesmo percurso interno, com query e âncora, depois do login. Sem destino válido, mantém-se a entrada por omissão do papel. O regresso é validado e temporário; não altera permissões nem reenvia operações comerciais.

## Pesquisa FTS

Mercado e procuras pesquisam palavras por Full-Text Search PostgreSQL, com acentos normalizados, flexões do dicionário português e maior peso no título. Todos os termos úteis devem corresponder; texto vazio mantém exploração normal. O limite é 200 caracteres; pontuação/palavras ignoradas sem termos úteis devolvem lista vazia. Relevância é a ordem inicial da pesquisa; preço, distância, prazo e título continuam disponíveis conforme a página. Filtros e ordenação são aplicados antes da paginação/limite. V18 cria `unaccent`, configuração, projecções `tsvector`, triggers transaccionais e índices GIN; o utilizador de migrations precisa de CREATE na base para a extensão. A aproximação de palavras tolera pequenos erros de escrita; não inclui tradução ou pesquisa semântica. Consulte [a política de pesquisa](docs/mvp-experiencia.md#pesquisa-de-texto-completo).

A pesquisa tolera erros de escrita com índices de trigramas e distância de edição, combinados com flexões portuguesas. Resultados completos FTS precedem os aproximados; todos os termos úteis continuam obrigatórios e filtros/contagens mantêm-se na base de dados. V19–V20 acrescentam `pg_trgm`, `fuzzystrmatch`, projecções públicas e índices actualizados transaccionalmente. Termos curtos (até três caracteres) mantêm correspondência FTS para evitar resultados vagos. Consulte a política de tolerância a erros no documento de experiência do MVP.

## Categorias e subcategorias

O mercado e as procuras oferecem 16 categorias e 81 subcategorias, incluindo Electrónica/Telemóveis, Veículos e peças/Automóveis e Moda e acessórios/Calçado. Seleccione a categoria e depois a subcategoria para refinar a pesquisa ou classificar uma publicação. Os nomes estão disponíveis nos sete idiomas; mudar de categoria limpa a subcategoria. A categoria geral continua a mostrar anúncios antigos sem subcategoria. Consulte [o contrato e a política](docs/mvp-experiencia.md#categorias-e-subcategorias).

As recomendações ainda não estão implementadas. A [proposta de recomendações](docs/recomendacoes.md) aguarda aprovação e define as etapas, os filtros obrigatórios, a medição e a decisão de privacidade pendente.

## Expansão e integrações configuráveis

Produtos podem ser editados com revisão e galeria; o mercado combina filtros de preço, disponibilidade e atributos. Vendedores têm página pública e apresentação própria. Clientes abrem reclamações privadas e gestores respondem/decidem com histórico. Conta → Notificações permite contactos verificados e opt-in quando email/SMS estiverem configurados.

Os fornecedores são seleccionados por variáveis de ambiente; integrações reais ficam desligadas até configuração e homologação. Consulte [contratos, pagamentos, SMTP/SMS, backups e monitorização](docs/integracoes-operacao.md) e [as seis etapas e validações](docs/expansao-lancamento.md). `compose.production.yaml` é um modelo independente para nova implantação com imagens/domínios/credenciais próprios; os exemplos estão em `infra/production/env.example`.

Para o ambiente de desenvolvimento em `/opt/apps/dev/muvi`, consulte [o deploy com Traefik, PostgreSQL e RabbitMQ partilhados](docs/deploy-dev.md).

Teste as guardas de recuperação com `python3 -m unittest discover -s tests -v`. Uma cópia da base pode ser criada com `python3 scripts/backup.py`; o modo integral requer manutenção documentada. A recuperação de teste só aceita uma base nova `muvi_restore_*`.

### Instalação e consulta offline

A aplicação web inclui manifesto, ícones e instalação pelo navegador. Em produção exige HTTPS. O conteúdo offline é público e limitado a quarenta ofertas/procuras abertas nos últimos sete dias, com data e indicação de desactualização; nunca inclui HTML autenticado, APIs privadas ou documentos de pedidos. Ofertas/procuras têm recuperação explícita de rascunhos de texto por conta/navegador; fotografias precisam de nova selecção. Compras e pagamentos continuam online, revistos e confirmados, sem fila de reenvio.

### Chat e email

O perfil `app` inclui o serviço Go de comunicações, MongoDB e RabbitMQ. O chat guarda mensagens de ofertas e pedidos no MongoDB, distribui actualizações SSE e entrega emails do Keycloak e os avisos opt-in da API. O MailHog captura o correio no ambiente local. Consulte [configuração, persistência e testes](muvi-chat/README.md).
