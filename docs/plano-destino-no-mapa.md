# Plano de implementação: pino no destino e validação da distância à estrada

> **Para quem executa com agentes:** SUB-SKILL OBRIGATÓRIA: use superpowers:subagent-driven-development ou superpowers:executing-plans, tarefa a tarefa. Os passos usam caixas (`- [ ]`) para acompanhamento.

**Objectivo:** o comprador marca no mapa onde quer receber, o preço usa esse ponto e um ponto longe de qualquer estrada é recusado com uma explicação.

**Arquitectura:** a API passa a ler o desvio à estrada que o OSRM já devolve, e `Shipping` recusa destinos acima do limite. O endereço guardado ganha um ponto opcional. No frontend, uma função única converte o destino em ponto, e um mapa carregado a pedido escreve nesse mesmo valor.

**Tecnologias:** Java 25, Spring Boot, Jackson 3, Flyway, OSRM; Next.js 16.3.8, React 19, `maplibre-gl` 6.23.1; Playwright.

**Desenho:** [proposta-destino-no-mapa.md](proposta-destino-no-mapa.md), aprovado em 31/12/2026. Leia os dois.

## Regras globais

- Limite: **2000 m**, configurável por `MUVI_ROUTING_MAX_OFFSET_M`. Recusa só acima do limite; 2000 m exactos são aceites.
- Mensagem do ponto recusado, igual na API e nos catálogos: «Este ponto fica longe de uma estrada conhecida. Ajuste o pino para a estrada ou entrada mais próxima, ou escolha o levantamento.»
- Mensagem do mapa indisponível: «Não foi possível abrir o mapa. Escolha uma referência ou use a sua localização.»
- Coordenadas do destino arredondadas a cinco casas decimais. Nunca entram em registos, avisos, emails, PDFs nem URLs do Muvi.
- Nada é pedido ao serviço de mapas antes do clique em «Marcar no mapa».
- «Usar este ponto» só fica activo a partir do nível 14.
- Pedidos e cotações já guardados não são recalculados.
- Textos novos em português e nos seis catálogos de `muvi/lib/i18n/messages/`; RTL, temas claro e escuro, foco visível, alvos de 44 px.
- `domain` e `application` sem Spring, JPA ou HTTP. `accounts` não depende de `delivery`.
- A etapa 3 não é activada num ambiente sem a etapa 1.

## Pontos a vigiar na revisão

Situações que o desenho não descreve e que mais facilmente prejudicam alguém. Cada uma tem teste na tarefa indicada.

1. O GPS responde depois de o comprador confirmar o pino: vale o pino (tarefa 7).
2. O comprador troca de endereço guardado com o mapa aberto: o mapa fecha e o ponto nunca passa para o outro endereço (tarefa 7).
3. O estilo do mapa abre, mas os mosaicos falham: aparece a alternativa, e não um fundo vazio onde se possa confirmar um ponto (tarefa 7).
4. O comprador apaga a latitude escrita à mão: fica sem ponto, em vez de passar para 0° no oceano (tarefa 4).
5. A oferta não tem ponto de recolha: o levantamento continua disponível e não aparece o aviso de ponto longe da estrada (tarefa 2).

## Preparação

São três repositórios Git: a raiz (`main`), `muvi` e `muvi-api` (`master`). Trabalhe numa cópia isolada que repete a estrutura do workspace, para todos os caminhos deste plano valerem dentro dela. Compilar em `muvi-api/` reinicia a API local e aplica migrations à base de demonstração, e um build em `muvi/` quebra o servidor da porta 3000.

O desenho e este plano têm de estar em commit na raiz antes de criar a cópia; caso contrário, não aparecem nela. A partir da raiz do workspace, por esta ordem:

```bash
git worktree add .claude/worktrees/destino-no-mapa -b destino-no-mapa
```

```bash
git -C muvi worktree add ../.claude/worktrees/destino-no-mapa/muvi -b destino-no-mapa
```

```bash
git -C muvi-api worktree add ../.claude/worktrees/destino-no-mapa/muvi-api -b destino-no-mapa
```

Os ficheiros `.env` e `muvi/.env.local` não vêm com o Git: ligue-os por atalho simbólico aos originais, sem os copiar para commits. Execute `pnpm install --frozen-lockfile` em `muvi`.

**Ambiente dos testes E2E**, usado nas tarefas 4, 6, 7, 8 e 9:

- Base própria e nova, `muvi_e2e_destino`, criada com `createdb` no contentor `muvi-local-postgres-1`. Nunca a base `muvi`.
- API da cópia na porta 8180, com `scripts/run-api-local.py`. O script fixa a base por variável; mude-a com `SPRING_APPLICATION_JSON` (`spring.datasource.url`), como já faz a configuração `muvi-api-alt` com o S3.
- Frontend da cópia na porta **8088**, com `API_URL=http://localhost:8180`, `APP_ORIGIN=http://localhost:8088` e, a partir da tarefa 7, `MAP_STYLE_URL=https://mapa.test/style.json`. O Keycloak local só aceita as portas 3000 e 8088. Se a 8088 estiver ocupada, peça ao utilizador antes de parar o que lá corre.
- `PLAYWRIGHT_BASE_URL=http://localhost:8088`.

Abreviaturas: `API` = `muvi-api/src/main/java/mz/co/mustard/muvi`; `TST` = `muvi-api/src/test/java/mz/co/mustard/muvi`.

As mensagens de commit seguem o estilo dos repositórios (português, infinitivo) e terminam com a linha de co-autoria em vigor.

---

## Etapa 1: validação e privacidade

### Tarefa 1: ler o desvio à estrada no OSRM

**Ficheiros:**
- Modificar: `API/delivery/application/RoadDistances.java`, `API/delivery/infrastructure/OsrmRoadDistances.java`
- Testar: `TST/delivery/infrastructure/OsrmRoadDistancesTest.java`

**Interfaces:**
- Produz, em `RoadDistances`:
  - `record RoadRoute(BigDecimal km, double destinationOffsetM)`
  - `default Optional<RoadRoute> route(double fromLatitude, double fromLongitude, double toLatitude, double toLongitude)`, que por omissão devolve `km(...)` com desvio `0`.
- `km(...)` continua a ser o único método abstracto: `RoadDistanceIntegrationTest` implementa a interface com uma lambda, e a linha recta de `local`/`test` herda o desvio zero.

- [ ] **Passo 1: escrever os testes que falham.** Acrescentar `waypoints` à resposta simulada do teste existente (`"waypoints":[{"distance":18.7},{"distance":2001.4}]`) e criar:
  - `readsTheDestinationOffsetAndCachesItWithTheDistance`: `route(...)` tem `km` 470.123 e `destinationOffsetM` 2001.4; chamar depois `km(...)` com o mesmo par mantém `calls` em 1.
  - `aResponseWithoutWaypointsIsNotARoute`: com `{"code":"Ok","routes":[{"distance":1}]}`, `route(...)` e `km(...)` ficam vazios.
  - Em `noRouteErrorsAndUnreachableServersGiveNoDistance`, verificar também `route(...)` vazio nos três casos, e `new StraightLineRoadDistances().route(...)` com desvio `0`.
- [ ] **Passo 2: confirmar a falha.** `./mvnw test -Dtest=OsrmRoadDistancesTest`. Esperado: erro de compilação em `route`.
- [ ] **Passo 3: implementar.** A cache passa a `Map<String, Optional<RoadRoute>>`; `route` faz o pedido actual e lê `waypoints[1].distance`; `km` devolve `route(...).map(RoadRoute::km)`. O URL pedido ao OSRM não muda. Uma resposta sem desvio válido é registada como inesperada, sem coordenadas, e não fica em cache.
- [ ] **Passo 4: confirmar que passa.** Mesmo comando. Esperado: `BUILD SUCCESS`.
- [ ] **Passo 5: commit** em `muvi-api`: «Ler o desvio à estrada nas rotas».

### Tarefa 2: recusar destinos longe da estrada

**Ficheiros:**
- Modificar: `API/delivery/application/Shipping.java`, `API/delivery/application/dto/ShippingQuotePage.java`, `API/config/ApplicationConfig.java`, `muvi-api/src/main/resources/application.yaml`
- Modificar na raiz: `compose.yaml`, `compose.production.yaml`, `.env.example`, `scripts/run-api-local.py`, `docs/modulo-transportador.md`
- Modificar: `muvi-api/README.md`
- Testar: `TST/integration/delivery/RoadDistanceIntegrationTest.java`

**Interfaces:**
- Consome: `RoadDistances.route` e `RoadRoute` da tarefa 1.
- Produz:
  - `Shipping(..., RoadDistances roads, int maxDestinationOffsetM)`, novo último parâmetro; valor inferior a 1 lança `IllegalArgumentException`.
  - `ShippingQuotePage(..., boolean roadDistanceUnavailable, boolean destinationOffRoad)`; o construtor curto passa `false` nos dois.
  - Propriedade `muvi.routing.max-offset-m: ${MUVI_ROUTING_MAX_OFFSET_M:2000}`.

- [ ] **Passo 1: preparar o duplo de teste.** `Roads.fixedRoads()` passa a classe anónima que devolve 123.4 km em `km` e `new RoadRoute(123.4, offset)` em `route`, com `static volatile double offset`, reposto a 0 em `setup` e `cleanup`.
- [ ] **Passo 2: escrever os testes que falham:**
  - `destinationsBeyondTheLimitKeepOnlyThePickup`: com desvio 1999 e 2000, há cotação `CARRIER` e `destinationOffRoad` é falso; com 2001, não há `CARRIER` nem `SELLER`, há `PICKUP`, `destinationOffRoad` é verdadeiro e `roadDistanceUnavailable` é falso. Com `Roads.down`, é o inverso.
  - `sharedTransportAndFreightRequestsRefuseAnOffRoadDestination`: com desvio 2001, `POST /api/delivery/quotes/group` (duas ofertas do mesmo vendedor) e `POST /api/delivery/freight` respondem 409 com a mensagem das regras globais.
  - `anOfferWithoutPickupPointKeepsThePickupWithoutWarnings`: publicar uma oferta num local fora das referências; com desvio 2001, há `PICKUP` e os dois indicadores são falsos.
  - `driversFarFromARoadStillReportTheirPosition`: com desvio 2001, a posição de um motorista em viagem devolve `accepted: true` e guarda a distância restante. Reutilizar a preparação da viagem de `TrackingIntegrationTest`.
- [ ] **Passo 3: confirmar a falha.** `./mvnw test -Dtest=RoadDistanceIntegrationTest`. Esperado: `destinationOffRoad` em falta e 200 em vez de 409.
- [ ] **Passo 4: implementar.** Um método privado em `Shipping` devolve os quilómetros arredondados para cima e se o destino está fora do limite. É usado em `quotes`, no transporte partilhado e em `freightRoute`; os dois últimos recusam com `Rules.state`. `list` (directório) e `ShipmentTracking` não mudam.
- [ ] **Passo 5: ligar a configuração.** Variável nos dois Compose junto de `MUVI_ROUTING_URL`, em `.env.example` com uma linha a explicar o valor, e em `run-api-local.py`, que só passa variáveis indicadas.
- [ ] **Passo 6: documentar a regra** em `modulo-transportador.md` (secção «Distâncias por estrada») e no README da API. Corrigir na linha «Preço» do mesmo documento a referência à linha recta.
- [ ] **Passo 7: confirmar que passa.** `./mvnw test -Dtest='RoadDistanceIntegrationTest,ShippingIntegrationTest,FreightOpportunityIntegrationTest,TrackingIntegrationTest,ArchitectureTest'`. Esperado: `BUILD SUCCESS`.
- [ ] **Passo 8: commits:** em `muvi-api`, «Recusar destinos longe da estrada nas cotações»; na raiz, «Configurar e documentar o limite de distância à estrada».

### Tarefa 3: retirar as coordenadas das respostas dos pedidos

O pedido guardado (`StoredOrder`) sai por mais rotas do que o desenho enumera: também pelo painel comercial e pela aceitação de propostas. A correcção é feita uma vez, na conversão para JSON.

**Ficheiros:**
- Criar: `API/config/OrderPrivacyJsonConfig.java`
- Testar: `TST/integration/orders/OrderCoordinatesPrivacyIntegrationTest.java`

**Interfaces:**
- Produz: um `SimpleModule` Spring, como em `DecimalJsonConfig`, que associa a `StoredOrder` um mixin com `@JsonIgnoreProperties({"latitude", "longitude"}) ShippingQuoteView shipping();`.
- A abordagem foi ensaiada com Jackson 3.1.7: retira as coordenadas da cotação dentro do pedido e conserva `pickupPoint` e a cotação devolvida isoladamente. `StoredOrder` nunca é gravado como JSON, por isso o acompanhamento não é afectado.

- [ ] **Passo 1: escrever o teste que falha**, `orderResponsesNeverCarryTheExactDestination`. Criar um pedido com cotação `CARRIER` para o ponto `-25.91237, 32.41238` (a preparação de `RoadDistanceIntegrationTest` serve de modelo) e verificar que nenhuma destas respostas contém `25.91237` ou `32.41238`:
  - comprador e vendedor: `/api/orders`, `/api/orders/page`, `/api/orders/{id}`, relatório comercial (`/api/orders/reports`) e painel (`/api/orders/dashboard`);
  - gestor: `/api/operator/overview`, `/api/operator/orders`, `/api/operator/orders/{id}/case`.

  No mesmo teste, `shipping.pickupPoint.latitude` continua presente em `/api/orders/{id}`, e a leitura da confirmação pelo comprador (`/api/delivery/confirmations/{quoteId}`) mantém `quote.latitude`.
- [ ] **Passo 2: confirmar a falha.** `./mvnw test -Dtest=OrderCoordinatesPrivacyIntegrationTest`. Esperado: as coordenadas aparecem em `/api/orders`.
- [ ] **Passo 3: implementar** o módulo.
- [ ] **Passo 4: confirmar que passa**, com o mesmo comando e com `-Dtest='TrackingIntegrationTest,ArchitectureTest'`.
- [ ] **Passo 5: commit** em `muvi-api`: «Retirar as coordenadas do destino das respostas dos pedidos».

### Tarefa 4: explicar a recusa no checkout

**Ficheiros:**
- Modificar: `muvi/components/transport-picker.tsx`, `muvi/lib/geography.ts`, os seis catálogos
- Testar: `muvi/tests/unit/geography.test.ts`, `muvi/tests/e2e/delivery-point.spec.ts` (criar)

**Interfaces:**
- Consome: `destinationOffRoad` da tarefa 2.
- Produz: `parseCoordinate(value: string, limit: 90 | 180): number | null`, que devolve `null` para texto vazio, não numérico ou fora do limite.

- [ ] **Passo 1: escrever os testes que falham:**
  - Unitário: `parseCoordinate("", 90)`, `("abc", 90)` e `("91", 90)` dão `null`; `("0", 90)` dá `0`; `("-25.9", 90)` dá `-25.9`.
  - E2E: com a resposta de `/delivery/quotes` interceptada e `destinationOffRoad: true`, aparece a mensagem de ponto recusado, não aparece «Pedir propostas» e o levantamento continua seleccionável. Apagar a latitude não envia nenhuma cotação com latitude 0.
- [ ] **Passo 2: confirmar a falha.** `pnpm test` e `pnpm test:e2e delivery-point`.
- [ ] **Passo 3: implementar.** Mostrar a mensagem com o mesmo formato do aviso `roadDistanceUnavailable`; `canOpen` de `FreightProposals` exige os dois indicadores falsos. Os campos de coordenadas guardam texto e só formam ponto quando ambos são válidos. A mesma chave nos catálogos traduz os erros 409 da API, através de `problemText`.
- [ ] **Passo 4: confirmar que passa.** `pnpm check`, `pnpm test`, `pnpm test:e2e delivery-point transport`.
- [ ] **Passo 5: commit** em `muvi`: «Explicar quando o destino fica longe da estrada».

**Fim da etapa 1.** Pode ser publicada sozinha: melhora o GPS, as referências e a privacidade que já existem.

---

## Etapa 2: ponto no endereço guardado

### Tarefa 5: guardar o ponto na API

**Ficheiros:**
- Criar: `muvi-api/src/main/resources/db/migration/V97__saved_address_points.sql` (confirmar antes que V97 continua livre)
- Modificar: `API/accounts/domain/SavedAddress.java`, `API/accounts/application/AddressBook.java`, `API/accounts/api/AddressController.java`, `API/accounts/api/request/SaveAddressRequest.java`, `API/accounts/infrastructure/AddressEntity.java`, `API/accounts/infrastructure/JpaAddressBook.java`, `muvi-api/README.md`
- Testar: `TST/accounts/domain/SavedAddressTest.java` (criar), `TST/integration/marketplace/CustomerToolsIntegrationTest.java`

**Interfaces:**
- Produz:
  - `SavedAddress(..., long version, Double latitude, Double longitude)`, com os dois novos no fim, ambos nulos ou ambos preenchidos.
  - `SavedAddress withPoint(Double latitude, Double longitude)` e `boolean samePlace(SavedAddress other)`, que compara província, cidade e endereço.
  - `AddressBook.update(UUID actor, SavedAddress input, boolean clearPoint)`.
  - Pedido: `latitude`, `longitude` e `clearPoint`, opcionais. Resposta: `latitude` e `longitude`.

- [ ] **Passo 1: escrever os testes que falham.** Domínio:
  - uma coordenada sozinha, `NaN` e `91` lançam `IllegalArgumentException`;
  - `-25.9123456, 32.4123456` guarda-se como `-25.91235, 32.41235`;
  - `getFormatted()` é igual com e sem ponto;
  - `withPrimary` e `archive` conservam o ponto.

  Integração, `addressPointsAreOptionalPrivateAndFollowThePlace`:
  - criar com ponto devolve-o; reenviar igual devolve o mesmo endereço; a mesma chave com outro ponto dá 409;
  - criar sem ponto e reenviar com a mesma chave continua a funcionar;
  - `PATCH` sem ponto e com o mesmo local conserva-o, ainda que mudem o destinatário ou as instruções;
  - `PATCH` sem ponto e com outra cidade retira-o;
  - `PATCH` com `clearPoint: true` retira-o; com `clearPoint: true` e ponto dá 400;
  - versão antiga dá 409; VIEWER lê o ponto e recebe 403 ao alterar.
- [ ] **Passo 2: confirmar a falha.** `./mvnw test -Dtest='SavedAddressTest,CustomerToolsIntegrationTest'`.
- [ ] **Passo 3: criar a migration:** duas colunas `double precision` anuláveis em `saved_addresses` e a restrição `saved_addresses_point_complete`, no formato de `offers_geo_complete` (V17).
- [ ] **Passo 4: implementar.** O ponto entra na impressão digital de criação só quando existe, no fim da lista actual, para a dos endereços antigos não mudar. Reutilizar `GeoLocation.validatePoint`.
- [ ] **Passo 5: confirmar que passa em H2 e em PostgreSQL.** Mesmo comando; depois repetir numa base nova, porque bases de teste reutilizadas falham por pedidos antigos:

```bash
docker exec muvi-local-postgres-1 createdb -U muvi muvi_test_destino
```

  Executar o comando de PostgreSQL do README da API apontado a `muvi_test_destino`, com o mesmo `-Dtest`. Esperado: `BUILD SUCCESS` nos dois.
- [ ] **Passo 6: commit** em `muvi-api`: «Guardar um ponto opcional nos endereços».

**Fim da etapa 2.** Sem mudança visível; clientes antigos continuam compatíveis.

---

## Etapa 3: mapa

### Tarefa 6: um só caminho para o ponto do destino

**Ficheiros:**
- Modificar: `muvi/lib/geography.ts`, `muvi/lib/types.ts`, `muvi/components/address-book.tsx`, `transport-picker.tsx`, `shared-transport.tsx`, `offer-detail.tsx`, `cart.tsx`, `demand-panel/proposals.tsx`
- Testar: `muvi/tests/unit/geography.test.ts`

**Interfaces:**
- Consome: `latitude` e `longitude` do endereço (tarefa 5), que entram em `SavedAddress` como `number | null`.
- Produz, em `lib/geography.ts`:

```ts
export type Point = { latitude: number; longitude: number };
export type DeliveryLocation =
  | ({ kind: "CURRENT" } & Point)
  | ({ kind: "PIN" } & Point)
  | {
      kind: "SAVED"; id: string; province: string; city: string;
      point?: Point | null;
      marked?: true; // ponto marcado nesta compra
    };
export type DeliveryPoint = Point & { source: "MAP" | "GPS" | "REFERENCE" };
export function roundPoint(point: Point): Point; // cinco casas decimais
export function deliveryPoint(
  location: DeliveryLocation | null, references: LocationReference[],
): DeliveryPoint | null;
export function prefersDelivery(location: DeliveryLocation | null): boolean;
```

- `TransportPicker` troca `initialPoint` e `initialSavedLocation` por `location: DeliveryLocation | null` e `restoredPoint?: Point`. `SharedTransport` mantém `location`.

- [ ] **Passo 1: escrever os testes que falham:**
  - `deliveryPoint`: `PIN` dá `MAP`; `CURRENT` dá `GPS`; `SAVED` com ponto dá `MAP`; `SAVED` sem ponto em Matola dá a referência com `REFERENCE`; `SAVED` em Boane sem ponto e `null` dão `null`.
  - `prefersDelivery`: verdadeiro para `CURRENT`, `PIN` e `SAVED` com `marked`; falso nos restantes.
  - `roundPoint({ latitude: -25.9123456, longitude: 32.4123456 })` dá `-25.91235, 32.41235`.
- [ ] **Passo 2: confirmar a falha.** `pnpm test`.
- [ ] **Passo 3: implementar** e substituir as conversões repetidas nos cinco componentes. Em `AddressPicker`, uma localização `PIN` inicia no modo `CUSTOM`. `savedLocationReference` deixa de ser usada fora de `geography.ts`.
- [ ] **Passo 4: confirmar que nada mudou.** `pnpm check`, `pnpm test`, `pnpm test:e2e transport cart customer-tools demand-proposal freight-opportunities`.
- [ ] **Passo 5: commit** em `muvi`: «Unificar o ponto de destino das compras».

### Tarefa 7: marcar o destino no checkout

**Ficheiros:**
- Criar: `muvi/lib/delivery-map.ts`, `muvi/components/delivery-map.tsx`, `muvi/components/delivery-map.module.css`, `muvi/components/map-settings.tsx`
- Modificar: `muvi/components/address-book.tsx` (`AddressPicker`), `muvi/app/layout.tsx`, `muvi/package.json`, `pnpm-lock.yaml`, `muvi/.env.example`, os seis catálogos
- Modificar na raiz: `compose.yaml`, `compose.dev.yaml`, `compose.production.yaml`, `.env.example`, `infra/production/env.example`
- Testar: `muvi/tests/unit/delivery-map.test.ts` (criar), `muvi/tests/e2e/delivery-point.spec.ts`

**Interfaces:**
- Consome: `Point`, `DeliveryLocation`, `deliveryPoint` e `roundPoint` da tarefa 6.
- Produz:
  - `mapStyleUrl(env?): string | null`: lê `MAP_STYLE_URL`; aceita só HTTPS, sem credenciais; o resto dá `null`.
  - `MIN_CONFIRM_ZOOM = 14`, `canConfirm(zoom: number): boolean`.
  - `initialView(value: Point | null, fallback: Point | null)`: nível 16 no ponto, 12 na referência, ou os limites de Moçambique `[[30.2, -26.9], [40.9, -10.4]]`.
  - `<MapSettingsProvider styleUrl>` no layout, a envolver a aplicação, e `useMapStyle(): string | null`.
  - `<DeliveryMap value fallback onConfirm onClose />`, com `value: Point | null`, `fallback: Point | null` e `onConfirm(point: Point)`.

- [ ] **Passo 1: ler** os guias de carregamento diferido em `muvi/node_modules/next/dist/docs/` e a documentação do MapLibre 6. O pacote é só ESM e traz o CSS em `dist/maplibre-gl.css`.
- [ ] **Passo 2: escrever os testes unitários que falham:** `canConfirm` em 13.99 e 14; as três vistas iniciais; `mapStyleUrl` com HTTPS, vazio, `http:`, `javascript:` e URL com credenciais.
- [ ] **Passo 3: escrever os E2E que falham.** Usar `MAP_STYLE_URL=https://mapa.test/style.json`, com estilo e mosaicos servidos por `context.route`; nenhum teste usa a internet. Cenários:
  - antes do clique não há nenhum pedido a `mapa.test`;
  - «Usar este ponto» está desactivado com o país inteiro à vista e activo depois de aproximar;
  - confirmar envia uma só cotação com o ponto novo, e mover o mapa não envia nenhuma;
  - uso só com teclado: abrir, mover com setas, aproximar com `+`, confirmar, e o foco volta ao botão;
  - estilo com erro, mosaicos todos com erro e WebGL indisponível mostram a mensagem de mapa indisponível, e a compra segue pela referência;
  - GPS a responder depois da confirmação não substitui o pino;
  - trocar de endereço guardado com o mapa aberto fecha o mapa e usa o ponto do novo endereço;
  - o mesmo fluxo no carrinho, incluindo o transporte partilhado com endereço personalizado, e na aceitação de uma proposta;
  - 390 px e árabe: sem deslocamento horizontal.
- [ ] **Passo 4: confirmar a falha.** `pnpm test` e `pnpm test:e2e delivery-point`.
- [ ] **Passo 5: instalar** `maplibre-gl@6.23.1` com `pnpm add --save-exact`.
- [ ] **Passo 6: implementar `DeliveryMap`.** Decisões fixas:
  - `import("maplibre-gl")` só na abertura; `map.remove()` ao fechar;
  - pino em CSS ao centro, com `pointer-events: none`; o ponto é `map.getCenter()` arredondado;
  - sem rotação nem inclinação; atribuição sempre aberta; textos dos controlos traduzidos pela opção `locale`; contentor com `dir="ltr"`;
  - o mapa falha se o módulo ou o construtor lançarem erro, se não abrir em 15 s, ou se abrir sem receber nenhum mosaico;
  - é uma região no próprio formulário, nunca um diálogo: o checkout já é um `<dialog>` modal. Todos os botões são `type="button"`.
- [ ] **Passo 7: ligar a `AddressPicker`.** O botão aparece nos três modos quando `useMapStyle()` existe, com a nota «O mapa vem de um serviço externo (OpenFreeMap), que recebe o seu endereço IP e a zona que abrir.» Confirmar incrementa `geoRequest`, para anular um GPS pendente. Em `SAVED` preenche `point` e `marked`; nos outros modos produz `PIN`. Junto ao botão, mostrar a origem: «Ponto marcado no mapa», «Localização do dispositivo» ou «Centro de {0} (aproximado)».
- [ ] **Passo 8: configurar.** `MAP_STYLE_URL` no serviço web, a partir de `MUVI_MAP_STYLE_URL`, vazio por omissão. Os exemplos indicam `https://tiles.openfreemap.org/styles/liberty`. Vazio esconde o botão.
- [ ] **Passo 9: confirmar que passa.** `pnpm check`, `pnpm test`, `pnpm build:webpack`, `pnpm test:e2e delivery-point cart transport demand-proposal`. Confirmar que o MapLibre fica num ficheiro próprio, fora do JavaScript inicial da oferta.
- [ ] **Passo 10: commits:** em `muvi`, «Marcar o destino da compra no mapa»; na raiz, «Configurar o mapa do destino».

### Tarefa 8: ponto no livro de endereços

**Ficheiros:**
- Modificar: `muvi/components/address-book.tsx` (`AddressBookPanel` e `AddressPicker`), os seis catálogos
- Testar: `muvi/tests/e2e/delivery-point.spec.ts`

**Interfaces:**
- Consome: `DeliveryMap` (tarefa 7) e o contrato de `latitude`, `longitude` e `clearPoint` (tarefa 5).

- [ ] **Passo 1: escrever os E2E que falham:**
  - criar um endereço com ponto e comprar: a cotação usa-o sem abrir o mapa;
  - mudar só as instruções conserva o ponto; mudar a cidade avisa e retira-o; «Retirar ponto» remove-o;
  - marcar outro ponto no checkout não altera o endereço; «Guardar este ponto no endereço» altera-o sem perder a cotação escolhida;
  - conflito de versão ao guardar o ponto mostra o erro e mantém a compra em curso.
- [ ] **Passo 2: confirmar a falha.** `pnpm test:e2e delivery-point`.
- [ ] **Passo 3: implementar o formulário.** Envia o ponto só se foi marcado nesta edição, `clearPoint: true` se foi retirado, e omite-o nos restantes casos. Se o local mudar sem nova marcação: «O endereço mudou e o ponto será retirado. Marque-o de novo no mapa.»
- [ ] **Passo 4: implementar «Guardar este ponto no endereço».** Aparece quando o ponto da compra difere do guardado. Envia `PATCH` com os campos e a versão do endereço, actualiza a lista local e **não chama `onSelect`**, porque isso anularia a cotação.
- [ ] **Passo 5: confirmar que passa.** `pnpm check`, `pnpm test`, `pnpm test:e2e delivery-point customer-tools`.
- [ ] **Passo 6: commit** em `muvi`: «Guardar o ponto de entrega nos endereços».

### Tarefa 9: documentação e verificação final

**Ficheiros:**
- Modificar na raiz: `agents.md`, `README.md`, `docs/mvp-experiencia.md`, `docs/evolucao-comercial.md`, `docs/proposta-destino-no-mapa.md` (estado «implementada»)
- Modificar: `muvi/AGENTS.md`, `muvi/README.md`, `muvi-api/README.md`

- [ ] **Passo 1: documentar** o mapa, o ponto do endereço, a configuração, o que o OpenFreeMap recebe e a remoção das coordenadas nas respostas dos pedidos. Corrigir a tarifa «em linha recta» em `muvi/AGENTS.md` e `evolucao-comercial.md`; a pesquisa por raio continua em linha recta.
- [ ] **Passo 2: suites completas.** `./mvnw verify`; a suite da API em PostgreSQL numa base nova; `pnpm check`, `pnpm test`, `pnpm build:webpack`; E2E completos. Registar os números no documento da funcionalidade.
- [ ] **Passo 3: verificação manual** com o OSRM e o OpenFreeMap reais, no ambiente dos testes E2E e com `MAP_STYLE_URL` do exemplo. Só correr contra a base `muvi` com autorização do utilizador, porque aplica a V97.
  - destino no mar (`-22, 36`): só levantamento e a mensagem;
  - Boane com pino (`-26.045, 32.328`) comparado com a referência da Matola: quilómetros e preço diferentes;
  - Inhaca (`-26.03, 32.93`): só levantamento;
  - computador e telemóvel, temas claro e escuro, árabe.
- [ ] **Passo 4: commits** nos três repositórios: «Documentar o destino no mapa».

## Ordem e dependências

```text
Etapa 1:  1 → 2 → 4        3 (independente)
Etapa 2:  5                (independente da etapa 1)
Etapa 3:  5 → 6 → 7 → 8 → 9      7 só é activada com 1–4 publicadas
```

Em cada etapa, publique primeiro a API e depois o frontend. Para desligar o mapa, basta esvaziar `MUVI_MAP_STYLE_URL`; a validação da estrada continua activa.
