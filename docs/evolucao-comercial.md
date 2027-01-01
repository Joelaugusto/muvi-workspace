# Evolução comercial — seis etapas

Pedido do utilizador: implementar as seis prioridades e criar commits entre etapas.

1. Privacidade das avaliações antigas — concluída. Manter o contrato de lista, removendo identificadores privados; testar leitura pública.
2. Moderação — concluída. Anúncios e vendedores, motivo, contestação e histórico; pedidos e fundos existentes preservados.
3. Entrega no checkout e transportadores — concluída. Tarifas configuráveis, escolha do cliente e snapshot exacto.
4. Devoluções e trocas — concluída; pedido, evidências, resposta e gestão, sem reembolsos automáticos.
5. Conversa antes da compra — concluída; conversa privada ligada à oferta, participantes autorizados, mensagens e notificações duráveis.
6. Evolução das avaliações — concluída; resposta do vendedor e denúncia de comentários, preservando a avaliação original e privacidade.

Cada etapa inclui testes das regras, validação apropriada, documentação e commits nos repositórios afectados antes da etapa seguinte. Integrações externas continuam configuráveis e desligadas por omissão. Não acrescentar variantes, pesquisas guardadas ou integrações reais a este pedido.

Etapa 1: teste de regressão confirmou a exposição e passou após a correcção. Verify e PostgreSQL isolado passaram com 170 testes; consulta pública real pelo BFF confirmou apenas os quatro campos públicos. Frontend conserva o contrato consumido.

Actualização da etapa 3: o utilizador pediu tarifa por distância personalizável, preço próprio do vendedor e transportadores cadastrados na plataforma para escolha do cliente. A escolha e o preço devem ser revistos pelo comprador e guardados no pedido. Devoluções/trocas foram confirmadas sem reembolsos automáticos.

## Regras de moderação

Suspensões são decisões explícitas do gestor com motivo, versão e idempotência; o gestor não decide sobre a sua própria actividade. A suspensão de vendedor bloqueia novas publicações e todas as suas ofertas; a de anúncio bloqueia só esse anúncio. A pesquisa exclui suspensos antes de contar/paginar; os links directos mostram indisponibilidade. Pausas voluntárias mantêm-se após repor moderação. Pedidos existentes, mensagens, entregas, recepção e decisões financeiras continuam com os participantes originais. A decisão disputa os locks das ofertas com novas compras. O próprio vendedor ou OWNER da empresa pode contestar uma suspensão; membros autorizados podem consultar o histórico privado. Uma contestação fica pendente até decisão fundamentada do gestor. Não altera fundos, stock ou contas Keycloak.

Etapa 2: 173 testes passaram no PostgreSQL isolado, incluindo concorrência, imutabilidade e preservação de pedidos. Verify, lint/tipos, testes unitários, build Webpack e oito cenários de navegador passaram; moderação inspeccionada em 1440/390 px. Rotas `/operations/moderation` e `/account/moderation`; seis idiomas.

## Transporte e preços revistos

Transportadores são vendedores/pessoas ou empresas com apresentação e tarifa próprias, sujeitos a aprovação do gestor antes de receber novas selecções. O próprio ou OWNER edita o cadastro; versões, chaves e histórico preservam decisões. A suspensão comercial também retira transportadores da escolha pública. A tarifa é base + preço por quilómetro inteiro arredondado para cima, sobre a distância aproximada pela estrada entre oferta e destino ([regras actuais](modulo-transportador.md#distâncias-por-estrada-iva-e-comissão)); a cobertura inclui raio de recolha e distância máxima. O vendedor pode configurar entrega própria por distância ou preço fixo, e permitir levantamento gratuito. Nenhuma tarifa paga é inventada por omissão.

A cotação é privada da conta, inclui endereço/destino e expira entre dez e quinze minutos. Mudanças de endereço, oferta, cadastro ou preço obrigam a rever; a mesma cotação não cria dois pedidos. A escolha e preço são snapshots imutáveis do pedido. O carrinho valida todas as selecções na mesma transacção e conserva reenvios idempotentes. Sem cotação, clientes antigos conservam o transporte combinado do contrato anterior, sem serviço atribuído nem nova taxa.

A escolha financeira final é PLATFORM, conforme as regras abaixo. A validação anterior de transporte DIRECT passou em 182 testes PostgreSQL e dois percursos de navegador. A adaptação financeira conjunta passou em verify com 185 testes (24 exclusivos de PostgreSQL ignorados no H2); a validação final passou em 186 testes PostgreSQL, 99 cenários completos de navegador, lint/tipos, testes unitários e build. Checkout inspeccionado em 1440/390 px.

Actualização confirmada pelo utilizador: novas cotações passam a PLATFORM. A cobrança inclui produtos e transporte; a distribuição só começa depois da recepção e da autorização do comprador ou, sem resposta, dos prazos automáticos. A comissão existente incide apenas sobre produtos. Entrega própria é transferida ao vendedor; transportador independente recebe uma operação TRANSPORT separada, com referência estável, sem comissão adicional. Só concluir o pedido quando todas as transferências necessárias estiverem confirmadas. Uma transferência incerta mantém o pedido pendente; consultar/reconciliar antes de repetir. Reembolso autorizado da cobrança integral devolve também transporte, enquanto os fundos continuam retidos; as devoluções seguem a política financeira actual. Pedidos/cotações DIRECT anteriores preservam o acordo original.

Etapa 3 validada em V41: cadastro/aprovação de transportadores, tarifa do vendedor ou prestador escolhido, cotações e snapshots, carrinho/propostas, cobrança conjunta e distribuição durável. Nenhum serviço externo de pagamento é activado.

## Devoluções e trocas

> Registo da primeira versão. A política em vigor, com devoluções parciais, reembolso e prazos automáticos, está em [Devoluções e trocas (política financeira)](mvp-implementacao.md#devoluções-e-trocas-política-financeira).

Um pedido recebido pode ter um processo privado para a quantidade completa: devolução ou troca, motivo e evidências. O vendedor aceita/recusa; o comprador regista o envio de volta, o vendedor confirma a recepção e, na troca, o envio da substituição; o comprador conclui o acompanhamento. Pode pedir intervenção do gestor, conservando a etapa já alcançada. Decisões exigem motivo, versão e chave; gestores não decidem casos em que participam. Não é inventado prazo legal, nem alterado automaticamente dinheiro, stock ou o pedido original. Os participantes acordam transporte de retorno/substituição nas mensagens. Disputas e autorização financeira continuam nos controlos explícitos do pedido original; só as regras financeiras existentes podem autorizar reembolsos.

Etapa 4: verify e PostgreSQL novo passaram com 197 testes; lint/tipos, cinco ficheiros unitários e build passaram. Percurso com recusa, gestor, anexo privado e substituição passou em 1440/390 px, com inspecção visual, mais onze cenários relacionados de conta/pedidos/pagamentos/avaliações/permissões. V43 activa; processo privado paginado, histórico imutável e nenhuma alteração automática em fundos/stock.

## Conversa antes da compra

Uma conversa privada liga uma oferta a um comprador pessoal. Iniciar exige comprador, oferta activa e ausência de participação própria no vendedor. A primeira mensagem cria a conversa; voltar à mesma oferta reutiliza-a. Conversas existentes mantêm consulta e mensagens dos participantes autorizados mesmo após pausa da oferta ou perda do papel comercial. OWNER/TRADER escrevem; VIEWER consulta. A gestão tem apenas consulta por rota operacional, sem enviar mensagens comerciais. Mensagens e anexos são privados, imutáveis, idempotentes, paginados e com notificações internas duráveis. A conversa não altera preços, stock ou condições financeiras; negociar uma procura ou comprar continua nos percursos próprios.

Etapa 5: verify e PostgreSQL novo passaram com 207 testes; lint/tipos, cinco ficheiros unitários e build passaram. Dois percursos de conversa em 1440/390 px verificaram anexo privado e resposta perdida sem duplicação, com inspecção visual; outros doze cenários de oferta/conta/papéis/idiomas passaram. V45 activa.

## Respostas e denúncias de avaliações

O vendedor da compra avaliada, ou membro com permissão de negociação, pode publicar uma resposta imutável até 1.000 caracteres em cada avaliação de produto ou vendedor. Uma resposta por avaliação; reenvio idêntico é idempotente e conteúdo diferente é recusado. A classificação, o comentário original e os agregados mantêm-se. A apresentação pública da resposta contém apenas texto/data; os identificadores privados permanecem internos. Cada comentário tem ligação pública própria para identificação nas denúncias. Utilizadores autenticados podem denunciá-lo como reclamação privada com alvo validado; gestores analisam e respondem no fluxo existente, sem alterar automaticamente fundos, stock ou classificações. Gestores não publicam respostas comerciais.

Etapa 6 e regressão final: verify e PostgreSQL isolado passaram com 216 testes; lint/tipos, cinco ficheiros unitários e build Webpack passaram. Os 105 cenários completos de navegador passaram, incluindo os percursos novos em 1440/390 px, inspecção visual e preservação de dados privados. V48 activa. As contagens de reclamações e avaliações locais mantiveram-se iguais na migração. Configuração Compose válida e serviços locais preservados. Pagamentos externos continuam dependentes da configuração do fornecedor; no ambiente local são simulados.

## Commits por implementação

| Etapa | API | Interface |
| --- | --- | --- |
| 1 — Privacidade | 5e51b28 | Sem alteração necessária |
| 2 — Moderação | 067aed8 | 6ed803a |
| 3 — Transporte e distribuição | 34c029f | ab5d49c |
| 4 — Devoluções e trocas | daf6a5e | 1907286 |
| 5 — Conversas antes da compra | 078c041 | a31d7dd |
| 6 — Respostas e denúncias | 74884e8 | b4daff6 |
