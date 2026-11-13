# Variantes de produto

## Regras adoptadas

Cada combinação de `size` (tamanho), `color` (cor) e `capacity` (capacidade) pertence a um produto e vendedor e tem uma oferta própria. Pelo menos uma opção é obrigatória; valores têm até 24 caracteres, sem duplicar combinações equivalentes por espaços/maiúsculas/normalização Unicode. Há até 50 combinações por produto/vendedor. As opções são imutáveis; uma combinação incorrecta é pausada e substituída por outra, preservando negócios anteriores. Não se convertem nem se removem ofertas existentes sem variante.

Preço MZN, mínimo inteiro, stock, lotes, reservas de quinze minutos, movimentos, revisão de preço/estado e logística pertencem à oferta escolhida. Nunca se somam os saldos de variantes diferentes. Cada pedido continua a ter um vendedor e uma oferta; o título copiado inclui os valores da variante, preservando a identificação e as condições mesmo depois de editar o produto/preço. O carrinho pode conter combinações diferentes como artigos distintos, sob o limite e a confirmação atómica existentes. Propostas apontam à oferta exacta e mantêm o respectivo preço negociado.

A publicação de uma ou mais variantes é atómica, exige vendedor e negociação na conta/empresa seleccionada, e tem chave de idempotência para o conteúdo integral. Reenviar a mesma chave recupera as mesmas ofertas, inclusive após alterações posteriores; reutilizar a chave para conteúdo diferente é conflito. Combinações repetidas ou uma linha inválida não podem produzir publicações parciais. Identidades das opções e recibos de publicação são imutáveis no PostgreSQL.

A escolha na página abre a URL da oferta concreta, com preço/stock próprios e sem transportar quantidade, cotação ou confirmação da variante anterior. O seletor mostra apenas o produto e vendedor actuais, exclui suspensões e identifica pausas/indisponibilidade. Fotografias, descrição, classificação e avaliações do produto são partilhadas entre as suas variantes; avaliações do vendedor continuam independentes. Cards, favoritos, comparação, procura, carrinho e pedidos identificam a combinação pelos seus valores. Os campos/avisos novos existem nos sete idiomas e preservam RTL; os valores introduzidos pelo vendedor não são traduzidos.

O SEO usa a URL concreta da oferta, preço/stock exactos e opções públicas nos dados estruturados. A pesquisa inclui os valores das variantes no título indexado, incluindo FTS/aproximação PostgreSQL e actualização transaccional na publicação/edição do produto. Mantém a classificação e os atributos comuns, aplicando preço/stock por oferta; não se introduz um novo filtro global de variantes nesta etapa.

## Validação da entrega

Em 27/10/2026, `./mvnw verify` passou com 230 testes, incluindo 28 específicos de PostgreSQL ignorados em H2; numa base PostgreSQL nova, os 230 passaram sem ignorados, com ambas as localizações Flyway. Foram verificadas publicação atómica/idempotente, limites e unicidade normalizada, permissões pessoais/empresa, concorrência, reservas independentes, carrinho, snapshots, pesquisa após edição e imutabilidade das identidades/recibos. A base isolada desta validação foi removida após sucesso.

`pnpm check`, os seis testes unitários e `pnpm build:webpack` passaram. Os dois cenários de variantes passaram em 1440 e 390 px: publicação de duas combinações, adição de uma terceira, preço/stock próprios, quantidade reiniciada ao escolher outra variante, artigos distintos no carrinho, JSON-LD e selecção nos seis idiomas sem transbordo horizontal. Os formulários de publicação e o selector foram inspeccionados em desktop e telemóvel. O selector identifica também pausas e falta de stock para novas compras. O Compose e `git diff --check` foram validados.

A suite completa de navegador passou com os 117 cenários no build local de produção, incluindo compras, pagamentos simulados, transporte, devoluções, moderação, edição de produto, avaliações, autenticação, idiomas e SEO. A indexação permanece desligada no ambiente local e não foram activados fornecedores externos.

Após ajustar o espaçamento entre avaliação e denúncia, o build final e os três cenários de detalhe/variantes passaram novamente. Essa repetição revelou que o teste de detalhe dependia de stock de demonstração já consumido por outras compras; passou a publicar e pausar uma oferta própria de teste, conservando todas as asserções e o stock da oferta de demonstração.
