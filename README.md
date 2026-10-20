# Muvi — marketplace em Moçambique

MVP com contas pessoais e empresas, catálogo, ofertas, stock, procura e propostas, pedidos, entregas, disputas, avaliações e painel operacional. O processo de pagamento é simulado, conforme solicitado: cobrança, retenção, comissão, transferência, reembolso, timeout e reconciliação têm estado persistente.

Este workspace contém dois repositórios Git independentes:

| Projecto | Base |
| --- | --- |
| [muvi](muvi/README.md) | Next.js 16, React 19, TypeScript, Node.js 24 |
| [muvi-api](muvi-api/README.md) | Java 25, Spring Boot 4, Clean Architecture, DDD, JPA, PostgreSQL, Flyway |

A raiz tem um repositório próprio para documentação, assets, Compose, scripts e o tema Keycloak. Os directórios `muvi/` e `muvi-api/` são ignorados nesse repositório e mantêm os seus históricos independentes; não são submódulos. Faça commits em cada repositório afectado.

Consulte [a análise dos documentos, assets e decisões do MVP](docs/mvp-implementacao.md) e [a evolução funcional](docs/mvp-evolucao.md) e [compras, logística e relatórios](docs/mvp-experiencia.md). Os logótipos originais estão em `assets/`; a interface usa a sua paleta azul, verde e ciano.

## Executar com Docker

Configure `.env` a partir do exemplo; mantenha este ficheiro fora do Git.

```sh
cp .env.example .env
docker compose --profile app up --build -d
```

| Serviço | Endereço local |
| --- | --- |
| Aplicação | http://localhost:3000 |
| API / OpenAPI | http://localhost:8080/swagger-ui/index.html |
| Keycloak | http://localhost:8081 |
| MinIO | http://localhost:9001 |
| PostgreSQL | localhost:5434 |

As credenciais em `.env.example` e as contas do realm são exclusivamente de demonstração local. As contas `comprador`, `vendedor` e `operador` usam a password `muvi-demo-2026`. O operador tem acesso ao painel em `/operacoes`. O perfil `local` cria seis ofertas e uma procura na base de dados.

O Keycloak usa o [tema Muvi](infra/keycloak/themes/muvi/README.md), com a identidade visual da aplicação e português por omissão. Para actualizar uma instalação existente, execute `docker compose up -d --no-deps keycloak` e, depois do arranque, `python3 scripts/configure-keycloak-theme.py`. As contas e configurações existentes são preservadas. Configure `MUVI_APP_ORIGIN` em `.env` com a origem pública da app para os links de regresso ao mercado; use `http://localhost:8088` quando essa for a porta em utilização.

## Desenvolver nos dois projectos

Inicie apenas os serviços de infraestrutura:

```sh
docker compose up -d postgres keycloak minio
# Configure JAVA_HOME para um JDK 25.
python3 scripts/run-api-local.py
```

Noutro terminal:

```sh
cd muvi
pnpm install --frozen-lockfile
cp .env.example .env.local
pnpm dev
```

Não sobrescreva ficheiros de configuração local existentes. O script da API carrega as variáveis de `.env`; o Spring Boot, isoladamente, não lê esse ficheiro. Os READMEs dos projectos descrevem as alternativas e os testes.

## Percurso de demonstração

1. Entre como `comprador`, abra uma oferta, escolha a quantidade e clique em “Comprar agora”. Reveja o endereço e confirme em “Criar pedido”.
2. Simule pagamento ou timeout; confirme a operação pendente no simulador.
3. Entre como `vendedor` noutro navegador e registe a expedição com observações ou comprovativo.
4. Confirme a recepção como comprador e autorize a transferência.
5. Avalie o vendedor depois da conclusão.

Experimente também `/painel` para acompanhar resultados e prioridades, e `/minhas-ofertas` para gerir preços, pausa, lotes e correcções de stock. Em `/procura`, negocie preço e condições antes de aceitar uma proposta. Nos detalhes de `/pedidos`, consulte a cronologia e converse com o outro participante usando anexos privados. O operador consulta comprovativos e recupera tarefas com falha mediante motivo registado.

Guarde ofertas em `/favoritos` e compare até quatro opções. A conta separa perfil, organizações, notificações e endereços; em `/conta/enderecos`, mantenha endereços pessoais ou da empresa e reutilize-os no checkout. O vendedor agenda a entrega e regista o percurso nos detalhes do pedido. Consulte `/relatorios` para filtrar o período e exportar CSV; “Comprar novamente” abre uma nova confirmação com as condições actuais.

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

Os testes E2E precisam da aplicação, API, Keycloak e MinIO activos com as contas locais. Criam ofertas, endereços e pedidos de teste nos serviços locais. Configure `PLAYWRIGHT_CHROMIUM_PATH` para usar um Chrome já instalado e `PLAYWRIGHT_BASE_URL` para outro endereço. O build Webpack é a alternativa validada neste ambiente; `pnpm build` mantém o padrão Turbopack do Next.js.

## Proxy e CI

Cada projecto tem uma pipeline `.gitlab-ci.yml`. A API valida também contra PostgreSQL numa base de testes isolada. As pipelines verificam e constroem artefactos; não publicam a aplicação.

Para usar o proxy local, execute `docker compose -f compose.yaml -f compose.proxy.yaml --profile app up --build -d` e abra http://localhost:8088. O cliente Keycloak importado aceita os callbacks de 3000 e 8088. Num realm já existente, actualize os redirect URIs e web origins no cliente; a importação no arranque não substitui realms existentes.

Os exemplos HTTPS estão em `infra/traefik/`. Configure domínios, certificados, persistência ACME, URLs do Keycloak, callbacks e `APP_ORIGIN` na implantação. O Compose entregue usa o modo de desenvolvimento do Keycloak e HTTP local.

Gerencie alterações com `git -C muvi status` e `git -C muvi-api status`. Consulte as instruções imperativas em [agents.md](agents.md).
