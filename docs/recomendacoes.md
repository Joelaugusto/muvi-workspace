# Recomendações

Proposta por aprovar. As recomendações estão fora do âmbito do MVP; este documento regista a decisão antes de qualquer automatização. Cada etapa exige aprovação explícita, testes de comportamento, validação de integração/interface, documentação e commits nos repositórios afectados antes de iniciar a seguinte.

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

## Etapa 1 — contrato proposto

Vendedores autorizados vêem procuras abertas compatíveis com pelo menos uma oferta activa que possam gerir. A compatibilidade é a mesma dos avisos das pesquisas guardadas: categoria, subcategoria e unidade compatíveis e stock suficiente para a quantidade mínima. As permissões de empresa são verificadas novamente ao ler a página e ao abrir a proposta. Gestores não recebem recomendações comerciais. A lista é paginada por cursor estável e ignora respostas antigas no frontend. Abrir uma recomendação não cria propostas. Todas as interfaces novas têm os idiomas suportados e RTL.

Testes: exclusões (próprias, mesma empresa, pausadas, suspensas, expiradas, sem stock), revogação de permissões de empresa, isolamento entre contas, paginação estável sob novas publicações e pontuação com moedas e unidades distintas, no PostgreSQL isolado.

## Medição

Impressões e aberturas de recomendações guardam `recommendationId`, superfície, versão dos pesos e posição, com a mesma retenção de 90 dias e o mesmo respeito pelo DNT das observações existentes. Os indicadores são: taxa de abertura, propostas e pedidos atribuídos, tempo até à primeira proposta numa procura e distribuição de exposição por vendedor. A atribuição nunca altera históricos comerciais.

## Personalização — decisão pendente

A etapa 4 usa um perfil de afinidade por conta (subcategorias e unidades provinciais) derivado de compras, propostas e pesquisas guardadas, com decaimento temporal, e co-ocorrência entre ofertas compradas, calculada em lote no PostgreSQL. As visualizações estão hoje associadas a um cookie, respeitam DNT e não servem para personalizar. Associá-las à conta exige uma decisão de privacidade documentada, com consentimento explícito, opção de desactivar a personalização e remoção do perfil a pedido, sem tocar em históricos comerciais.

## Ordenação aprendida — critérios de entrada

A etapa 5 só começa quando houver volume suficiente de impressões e conversões atribuídas para treinar e avaliar. Prevê um modelo de *learning-to-rank* num serviço separado, ligado pela porta `RankingModel`. Se o serviço falhar ou expirar, a ordenação volta às regras. A avaliação é primeiro offline, sobre o histórico registado, e depois por teste A/B com ponto de paragem definido. *Embeddings* multilingues com pgvector podem complementar o FTS entre idiomas. Os filtros rígidos continuam na base.
