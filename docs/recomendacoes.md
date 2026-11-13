# Recomendações

Etapas 1 a 3 concluídas (a 2 sem convites, a 3 como secção própria); etapa 4 concluída com a decisão de privacidade abaixo; etapa 5 preparada (medição, porta do modelo e prontidão), sem modelo treinado até haver volume. As recomendações estão fora do âmbito do MVP; este documento regista a decisão antes de qualquer automatização. Cada etapa exige aprovação explícita, testes de comportamento, validação de integração/interface, documentação e commits nos repositórios afectados antes de iniciar a seguinte.

1. Procuras compatíveis para vendedores.
2. Fornecedores sugeridos ao publicar uma procura.
3. Ofertas semelhantes no detalhe de uma oferta.
4. Recomendações personalizadas no Mercado, sujeitas a decisão de privacidade própria.
5. Ordenação aprendida, apenas se o volume medido o justificar.

## Princípios

- Recomendar é ordenar anúncios públicos já elegíveis. Nunca altera preços, condições, snapshots, propostas, stock ou pedidos, nem publica, reserva ou compra em nome da conta.
- Os filtros rígidos são aplicados na base antes da pontuação, contagem e paginação: anúncios activos, não pausados nem suspensos, procuras abertas e não expiradas, stock não expirado suficiente para o mínimo, permissões de empresa e restrições actuais. Anúncios próprios e da mesma empresa são excluídos.
- Cada item mostra um motivo legível, calculado a partir dos sinais usados (por exemplo, "Compatível com a sua oferta de Tomate · 4 km"). Não se apresentam motivos que revelem dados privados de outra conta.
- Não se inferem características sensíveis. Conteúdo patrocinado, se existir no futuro, é sempre identificado e decidido à parte.
- Começa-se por regras explicáveis no PostgreSQL. Um modelo aprendido só substitui a ordenação, nunca os filtros rígidos, e tem sempre as regras como alternativa.

## Arquitectura

Novo módulo `recommendations`, com `api`, `application`, `domain` e `infrastructure`:

- `domain`: `RecommendationContext`, `Candidate`, `ScoringPolicy`, `DiversityPolicy` e `RecommendationReason`, independentes de Spring, JPA e HTTP. A pontuação, a diversidade e as exclusões são desenvolvidas com TDD.
- `application`: caso de uso `RecommendFor(surface, conta, cursor)` e portas `CandidateSource`, `AccountAffinityReader` e `RankingModel`. Os outros módulos são consultados apenas pelas suas portas de `application`.
- `infrastructure`: projecção de leitura própria, actualizada por tarefas gravadas na outbox na mesma transacção da alteração comercial (oferta publicada, editada ou pausada, stock alterado, procura publicada ou encerrada, pedido concluído, avaliação registada). Reutiliza FTS, aproximação, raio e a árvore de categorias existentes. Não lê entidades JPA de outros módulos.
- `api`: `GET /api/recommendations?surface=…&cursor=…`, com superfícies `DEMANDS_FOR_SELLER`, `SUPPLIERS_FOR_DEMAND`, `SIMILAR_OFFERS` e `MARKET_HOME`. Cada item devolve um `recommendationId` estável para atribuição e o motivo.

## Pontuação inicial

```
score = w1·relevância_texto + w2·decaimento(distância) + w3·reputação_bayesiana
      + w4·frescura + w5·competitividade_preço + w6·taxa_resposta_vendedor
```

- A relevância usa a configuração FTS existente; a distância é aproximada em linha recta, como na pesquisa por raio.
- A reputação é uma média bayesiana sobre a média da subcategoria, para que poucas avaliações não dominem.
- A competitividade compara o preço unitário com a mediana da mesma subcategoria, unidade e moeda; nunca mistura moedas.
- Os pesos são configuração versionada, registada com cada recomendação.
- A diversidade limita os itens por vendedor em cada página e reserva uma posição de exploração para vendedores recentes com conta válida.
- Sem histórico, a ordem usa a popularidade na mesma subcategoria e unidade provincial.

## Etapa 1 — contrato

`GET /api/recommendations/demands?cursor=` exige o papel vendedor e bloqueia gestores, como as restantes rotas comerciais. Devolve até vinte procuras por página, cada uma com `recommendationId` estável, os campos públicos da procura (sem identificar o comprador), a oferta escolhida (`id`, título actual), `distanceKm` arredondada ou nula, `coversQuantity`, `exactSubcategory`, `nextCursor` e `rankingVersion`.

As ofertas consideradas são as da conta e das empresas em que pode negociar (OWNER/TRADER); VIEWER não conta. Cada oferta tem de estar activa, sem suspensão própria nem do vendedor, e com stock não expirado (Africa/Maputo), descontadas as reservas, suficiente para o mínimo. A compatibilidade é a dos avisos das pesquisas guardadas: categoria e unidade iguais, subcategoria igual quando a procura a tem e mínimo da oferta não superior à quantidade pedida. As procuras têm de estar abertas e dentro do prazo. São excluídas as procuras da própria conta e das empresas que pode consultar, e aquelas a que a conta ou essas empresas já enviaram proposta. Estes filtros são aplicados na base antes do limite de 200 procuras candidatas, escolhidas pelo prazo mais próximo e pelo ID. Quando a procura tem várias ofertas compatíveis, é escolhida a de maior cobertura e proximidade.

A pontuação v1 não depende do relógio. A continuação é keyset sobre pontuação, prazo e ID: não repete nem salta procuras já ordenadas, e as procuras novas mais bem pontuadas aparecem só nas páginas iniciais. Um cursor alterado devolve 400. Abrir uma recomendação não cria propostas; a proposta continua a verificar permissões e compatibilidade.

O frontend mostra a lista em `/demands/recommended`, só a vendedores, com ligação a partir de Pedidos de compra e do rodapé «Vender». Cada cartão mostra a oferta compatível, a distância, a cobertura do stock e o prazo; «Carregar mais» continua manualmente, ignora respostas antigas e conserva os cartões após falhas. Os textos estão nos sete idiomas, com RTL.

### Etapa 1 concluída

Sem migrations. Testes de domínio (8) cobrem a escolha da oferta, a cobertura, a distância desconhecida, a subcategoria, a diversidade por comprador, os desempates e os cursores. Os testes de integração (5) cobrem exclusões, stock esgotado, suspensão, pausa, permissões de empresa TRADER/VIEWER, procuras da empresa, paginação de 23 procuras sem duplicados e papéis. `verify`: 305 testes, 30 específicos de PostgreSQL ignorados em H2; os 305 passaram numa base PostgreSQL isolada e nova. Frontend: lint, 51 testes unitários e build Webpack passaram. O E2E de recomendações passou contra a API e o Keycloak locais, e o layout foi inspeccionado a 1440 e 390 px. As três falhas de `platform-roles.spec.ts` (links do menu da conta no cabeçalho) são anteriores a esta etapa e não tocam nos ficheiros alterados.

## Etapa 2 — contrato

`GET /api/recommendations/demands/{id}/suppliers?cursor=` devolve ao comprador de uma procura, ou a quem pode consultar a empresa compradora (OWNER/TRADER/VIEWER), até dez vendedores sugeridos por página. Gestores ficam bloqueados como nas rotas comerciais; outras contas recebem 403; procura inexistente devolve 404. Procuras encerradas ou com prazo vencido devolvem uma lista vazia.

Cada sugestão é um vendedor com a sua melhor oferta compatível, usando a mesma regra e os mesmos filtros obrigatórios da etapa 1, aplicados na base antes do limite de 200 ofertas candidatas, escolhidas pela proximidade quando a procura tem localização e, depois, pelo ID. São excluídos os vendedores que já enviaram proposta para a procura, o próprio comprador e as empresas que a conta pode consultar. A pontuação v1 é a da etapa 1 (cobertura, proximidade e subcategoria). Em vez da penalização por comprador, mostra-se uma oferta por vendedor. A continuação é keyset sobre pontuação e ID do vendedor.

A resposta inclui `recommendationId`, o vendedor (ID e nome público), a oferta (ID, título, preço base, mínimo, unidade e localização), `distanceKm`, `coversQuantity`, `exactSubcategory`, `nextCursor` e `rankingVersion`. Não inclui stock exacto, contactos nem dados privados. Ver sugestões não avisa vendedores, não cria propostas e não altera stock ou preços; os convites ficam fora desta etapa.

O detalhe da procura mostra a secção «Fornecedores sugeridos» só a quem pode consultar a procura como comprador, enquanto está aberta. Cada cartão liga à oferta e à página pública do vendedor.

### Etapa 2 concluída

Sem migrations. A pontuação v1 passou para `MatchScore`, partilhada pelas duas etapas sem alterar os resultados da etapa 1. Os testes de domínio (5) cobrem uma oferta por vendedor, cobertura, distância desconhecida, subcategoria, desempates e cursores. Os testes de integração (4) cobrem ofertas pausadas, esgotadas e de vendedores suspensos, vendedores que já propuseram, ofertas do próprio comprador e da empresa, consulta por VIEWER da empresa compradora, 403 para outras contas e gestores, 404, procura encerrada, subcategoria exacta e paginação de 13 vendedores. `verify`: 314 testes, 30 específicos de PostgreSQL ignorados em H2; os 314 passaram numa base PostgreSQL isolada e nova. Frontend: lint, tipos dos ficheiros novos, 51 testes unitários e build Webpack passaram. Os E2E de fornecedores sugeridos, recomendações, proposta e revisão de procuras passaram contra a API e o Keycloak locais, com inspecção a 1440 e 390 px.

## Etapa 3 — contrato

`GET /api/recommendations/offers/{id}/similar` é público e igual para todos os visitantes: não usa sessão nem histórico. Devolve até oito ofertas alternativas à oferta aberta, com `recommendationId`, a vista pública da oferta (a mesma de `GET /api/offers/{id}`) e `rankingVersion`. Oferta inexistente devolve 404.

As candidatas são outras ofertas activas, não suspensas e com stock não expirado suficiente para o mínimo, de outros produtos, com a mesma categoria e unidade e, quando a oferta aberta tem subcategoria, a mesma subcategoria. Estes filtros são aplicados na base antes do limite de 200 candidatas, escolhidas pela proximidade à oferta aberta quando esta tem localização e, depois, pelo ID. Fica uma oferta por produto.

A pontuação de semelhança v1 soma a semelhança dos títulos (palavras normalizadas sem acentos, 0,40), a proximidade em linha recta (0,30, ou 0,075 sem localização) e a proximidade do preço base na mesma moeda (0,30, nula a partir de quatro vezes mais caro ou mais barato). A k-ésima oferta do mesmo vendedor é multiplicada por 0,8^k. O desempate é pelo ID da oferta. A ordem não depende do relógio.

A página da oferta mostra «Ofertas semelhantes» acima do feed «Outras ofertas em {categoria}», que não muda. Sem resultados ou com falha, a secção não aparece. Recomendar não altera preços, stock nem compras.

### Etapa 3 concluída

Sem migrations. A rota pública foi acrescentada às leituras anónimas da segurança. Os testes de domínio (5) cobrem palavras sem acentos, maiúsculas nem palavras curtas, a simetria e o limite do preço, outra moeda, uma oferta por produto, a diversidade por vendedor, o limite e os desempates. Os testes de integração (3) cobrem o acesso anónimo, a ordem por título, proximidade e preço, a exclusão do mesmo produto, de outra unidade, de ofertas pausadas, esgotadas e suspensas, a subcategoria exacta, o limite de oito e o 404. `verify`: 322 testes, 30 específicos de PostgreSQL ignorados em H2; os 322 passaram numa base PostgreSQL isolada e nova. Frontend: lint, tipos, 51 testes unitários e build Webpack passaram. Os E2E de ofertas semelhantes, fornecedores sugeridos e recomendações de procuras passaram, com inspecção a 1440 e 390 px. Os specs `related-products` e `offer-detail` falham porque a oferta de demonstração «Vasos de cerâmica», de que dependem, já não existe na base local; não dependem desta etapa.

## Medição

Impressões e aberturas de recomendações guardam `recommendationId`, superfície, versão dos pesos e posição, com a mesma retenção de 90 dias e o mesmo respeito pelo DNT das observações existentes. Os indicadores são: taxa de abertura, propostas e pedidos atribuídos, tempo até à primeira proposta numa procura e distribuição de exposição por vendedor. A atribuição nunca altera históricos comerciais.

## Personalização — decisão de privacidade

Decidido em 2026-11-13:

- A personalização usa apenas factos comerciais que a própria conta pessoal já criou de forma explícita: compras como comprador, favoritos, artigos do carrinho e pesquisas guardadas de ofertas activas. As visualizações continuam anónimas (cookie diário, DNT, 90 dias) e nunca são associadas à conta.
- Está desligada até a conta a activar, no Mercado ou em A minha conta. Sem activação, «Para si» não aparece e nenhum sinal é lido.
- O perfil não é guardado: a afinidade é calculada em cada pedido a partir dos factos actuais e descartada. Desactivar volta a desligar a leitura; não há perfil por apagar e os históricos comerciais não mudam.
- Só a preferência fica gravada (conta, estado, versão e instante). Não é partilhada com vendedores nem com a gestão.

## Etapa 4 — contrato

`GET /api/recommendations/preferences` devolve `{ personalized, version, updatedAt }` da conta (desligada e versão 0 sem registo). `PUT` com `{ personalized, version }` exige a versão actual (409 caso contrário); um reenvio com o mesmo valor e a versão anterior devolve o estado guardado. Activar exige o papel comprador; desactivar é sempre permitido. Gestores recebem 403 em ambas.

`GET /api/recommendations/for-you` exige comprador e devolve `{ personalized, items, rankingVersion }`. Desligada, devolve `personalized: false` e nenhum item, sem ler sinais. Ligada, devolve até doze ofertas, cada uma com `recommendationId`, a vista pública da oferta e o motivo (`category` e `subcategory` da afinidade, sem indicar que facto a originou).

Afinidade v1: compras pesam 3, carrinho 2, favoritos 2 e pesquisas guardadas 1,5, com meia-vida de 60 dias e sinais com mais de 365 dias ignorados. A afinidade de uma oferta soma o peso da sua subcategoria, metade do peso da categoria sem subcategoria e um quarto do peso das outras subcategorias da mesma categoria, normalizada pela maior candidata. As candidatas são ofertas públicas elegíveis (activas, não suspensas, com stock para o mínimo) das cinco categorias de maior peso, excluindo as da conta e das empresas consultáveis e as que já estão no carrinho ou nos favoritos, até 200 escolhidas pela publicação mais recente. Fica uma oferta por produto; a k-ésima do mesmo vendedor é multiplicada por 0,8^k; desempate pela publicação mais recente e depois pelo ID. A co-ocorrência entre compras fica para uma etapa futura, por exigir cálculo em lote.

O Mercado mostra, a compradores, a secção «Para si» quando activa, ou um convite discreto para a activar. A minha conta mostra o mesmo controlo, com a explicação dos sinais usados.

### Etapa 4 concluída

V70 cria só `recommendation_preferences`. Os testes de domínio (6) cobrem pesos, meia-vida e limite de idade dos sinais, perfil vazio, subcategoria versus categoria, uma oferta por produto, diversidade por vendedor, desempates e preferência versionada com reenvio. Os testes de integração (4) cobrem: desligada por omissão sem ler sinais nem gravar linhas; compras, favoritos, carrinho e pesquisas guardadas como únicos sinais; visualizações sem efeito; exclusão de ofertas próprias, pausadas, no carrinho e nos favoritos; versões e 409; activar só com comprador; desactivar sempre; bloqueio de gestores. `verify`: 332 testes, 30 específicos de PostgreSQL ignorados em H2; os 332 passaram numa base PostgreSQL isolada e nova. Frontend: lint, tipos, 51 testes unitários e build Webpack passaram. Os E2E de «Para si» (activar no Mercado, esconder durante pesquisas, desactivar em A minha conta, visitante sem secção), do `mvp` e de ofertas semelhantes passaram, com inspecção a 1440 e 390 px.

## Ordenação aprendida — critérios de entrada

A etapa 5 só começa quando houver volume suficiente de impressões e conversões atribuídas para treinar e avaliar. Prevê um modelo de *learning-to-rank* num serviço separado, ligado pela porta `RankingModel`. Se o serviço falhar ou expirar, a ordenação volta às regras. A avaliação é primeiro offline, sobre o histórico registado, e depois por teste A/B com ponto de paragem definido. *Embeddings* multilingues com pgvector podem complementar o FTS entre idiomas. Os filtros rígidos continuam na base.

## Etapa 5 — preparação (decidido em 2026-11-13)

Sem medição não havia dados para treinar nem avaliar um modelo, por isso a etapa 5 começa pelos pré-requisitos. Nenhum modelo é treinado ou ligado nesta fase.

- **Medição.** `POST /api/recommendations/events` recebe até 50 eventos `IMPRESSION`, `OPEN` ou `CONVERSION`, cada um com superfície, `recommendationId`, item, contexto, posição (0–199) e versão da ordenação. A interface conta uma impressão quando metade do cartão está visível, uma abertura quando se segue a ligação do item, e uma conversão quando um item aberto nesse separador resulta num pedido, checkout ou proposta.
- **Verificação.** A API recalcula o `recommendationId` a partir da conta que chama, do contexto e do item (as derivações passam a viver em `RecommendationIds`). Identificadores forjados e eventos de superfícies pessoais sem sessão são ignorados. As conversões exigem um pedido da conta na oferta nas últimas 24 horas, ou uma proposta da conta na procura.
- **Privacidade.** Seguem-se as regras das observações existentes: sem o identificador diário do BFF (DNT ou GPC) nada é guardado. V71 cria `recommendation_events` sem conta, visitante nem `recommendationId`; o identificador só gera a chave de deduplicação diária. O contexto só é guardado para as ofertas semelhantes, por ser público. A retenção é de 90 dias e os eventos dos gestores são ignorados. A atribuição não altera históricos comerciais.
- **Prontidão.** `GET /api/operator/recommendations/readiness` e `/operations/recommendations` mostram à gestão, para cada superfície e para os últimos 90 dias:
  - impressões, aberturas e conversões, com as taxas de abertura e de conversão;
  - o número de vendedores expostos e a maior quota de exposição de um só vendedor;
  - o que falta para cumprir os mínimos.

  Os mínimos são configuráveis; por omissão, 28 dias de medição, 50 000 impressões, 2 000 aberturas e 200 conversões por superfície.
- **Modelo.** A porta `RankingModel` só recebe o ID, a posição e a pontuação dos itens que as regras já filtraram e escolheram; não recebe dados da conta.
  - O cliente HTTP (`MUVI_RECOMMENDATIONS_MODEL_URL`, `POST <url>/rank`) exige HTTPS (ou HTTP local) e um tempo limite de 1 a 2000 ms (200 ms por omissão).
  - Só actua nas ofertas semelhantes e em «Para si». As superfícies com cursor keyset continuam sempre ordenadas por regras.
  - Uma resposta que não seja uma permutação exacta, uma versão inválida, um erro ou uma expiração mantém a ordem das regras. Depois de uma falha, o modelo fica suspenso durante 30 segundos.
  - Quando aplicada, a versão devolvida fica `v1+<modelo>` e é registada nos eventos.

### Etapa 5 — preparação concluída

- **Testes de domínio (5):** derivações estáveis dos IDs, validação de eventos e contexto, deduplicação diária, permutação aprendida e critérios de prontidão.
- **Testes do cliente HTTP (5):** reordenação válida, superfícies desligadas, respostas inválidas, tempo limite e erro com pausa, e configuração insegura recusada.
- **Testes de integração (4):** impressões e aberturas sem identificação e com deduplicação, ausência de registo sem visitante, IDs forjados e superfícies pessoais sem sessão, conversões só depois de um pedido real, e relatório só para gestores.
- **`verify`:** 346 testes, com 30 específicos de PostgreSQL ignorados em H2; os 346 passaram numa base PostgreSQL isolada e nova.
- **Frontend:** lint, tipos, 51 testes unitários e build Webpack passaram.
- **E2E (11 testes):** passaram a medição de ofertas semelhantes até ao relatório da gestão, o BFF com DNT, «Para si», as ofertas semelhantes, as procuras e os fornecedores sugeridos, e o `mvp`, que inclui as conversões no checkout. O painel foi inspeccionado a 1440 e 390 px.

### Próximos passos (cada um exige aprovação)

1. Acompanhar `/operations/recommendations` até uma superfície cumprir os mínimos.
2. Avaliar offline um modelo sobre os eventos registados, antes de o ligar.
3. Ligar o serviço a uma parte do tráfego num teste A/B com métrica principal e ponto de paragem definidos. A atribuição determinística de grupos fica para essa decisão.
