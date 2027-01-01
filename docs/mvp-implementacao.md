# Muvi — análise e implementação do MVP

## Fontes e alcance

Foram lidos `docs/muvi-arquitectura.md` e `docs/docs.md`. O segundo ficheiro estava vazio. A arquitectura define um monólito modular, o fluxo comercial e os requisitos de consistência, mas não fornece especificações de cada ecrã, um contrato de parceiro financeiro ou uma política para recepções não confirmadas.

O utilizador confirmou a implementação do MVP com contas, pedidos, entregas e pagamentos e pediu a simulação do processo de pagamento. A implementação cobre os onze módulos propostos, com interface integrada e dados persistidos. As decisões comerciais adoptadas abaixo tornam o fluxo verificável.

## Bases dos projectos

`muvi/` continha a base Next.js 16.3.8, React 19.2.8, TypeScript, Tailwind e pnpm 12.6.0, sem o marketplace implementado. Foram mantidos a stack, o lockfile e o bloco de instruções gerado pelo Next.js. A documentação instalada do Next.js foi consultada para as convenções da versão.

`muvi-api/` continha Spring Boot 4.1.1, Java 25, JPA, PostgreSQL, Spring Security e OpenAPI. Foram mantidas essas bases e adicionados Flyway, autenticação JWT, validação, adaptadores de ficheiros, módulos de negócio e testes. Os testes de domínio existentes foram preservados.

Os dois projectos têm repositórios Git próprios. As configurações locais existentes não devem ser substituídas; a configuração partilhada fica em exemplos e no Compose do workspace.

## Assets e paleta

Os originais da marca estão em `assets/`, com o prefixo `muvi_final_`. A assinatura completa (`logo`, 2400 × 930) e o símbolo (`simbolo`, 1024 × 1001) são transparentes e existem para fundo claro, fundo escuro (`_fundo_escuro`), cores planas (`_plano`), uma cor (`_uma_cor`) e branco (`_branco`). `icone_app` é o ícone quadrado da aplicação, com fundo azul-escuro, em 1024 × 1024.

O logótipo combina azul-escuro no nome com gradientes laranja e azul no símbolo. Os tokens da interface foram escolhidos a partir do logótipo anterior (verde, turquesa e azul) e mantêm-se.

| Token | Cor | Utilização |
| --- | --- | --- |
| Navy | `#052551` | Texto principal, navegação e botões |
| Blue | `#009FFD` | Marca e realces |
| Cyan | `#00BDF0` | Gradientes e elementos decorativos |
| Green | `#8FE835` | Acentos e chamadas de oportunidade |
| Teal | `#008D80` | Texto de acento e indicadores |
| Ink | `#122A43` | Texto complementar |
| Muted | `#617184` | Informação secundária |
| Surface | `#F5F8FA` | Superfícies e fundos neutros |

`muvi/public/brand/` tem cópias exactas dos originais: `full-logo.png` (`logo`), `full-logo-dark.png` (`logo_fundo_escuro`) e `symbol.png` (`simbolo`). O favicon deriva do símbolo e os ícones de `muvi/public/icons/` derivam de `icone_app`. O tema Keycloak tem as suas cópias do logótipo, do símbolo e do favicon. Ao mudar um destes ficheiros, suba a versão de `STATIC_CACHE` em `muvi/public/pwa-policy.js` para renovar a cópia offline. As ilustrações dos seis produtos de demonstração são SVGs em `public/products/`; a publicação permite substituir a ilustração por uma imagem real guardada em S3. A interface tem navegação móvel, estados de carregamento, formulários, mensagens de erro e apresentação pt-MZ/MZN.

## Funcionalidades entregues

| Módulo | Implementação |
| --- | --- |
| Accounts | Login/cadastro no Keycloak, perfil, empresas, membros, proprietário, negociação e consulta |
| Catalog | Produtos, categorias, unidades, atributos JSONB e imagem pública |
| Offers | Publicação idempotente, preço, mínimo, condições, pesquisa, categoria, localização, ordenação e paginação |
| Inventory | Stock por oferta, reserva por pedido, consumo após pagamento, libertação e bloqueios concorrentes |
| Demand | Publicação de necessidades, propostas com ofertas correspondentes e aceitação que cria um pedido |
| Orders | Um vendedor e uma oferta por pedido, condições copiadas, histórico de estados e cancelamento antes da cobrança |
| Payments | Parceiro simulado persistente, cobrança, retenção, comissão, transferência, reembolso, timeout, idempotência, journal e reconciliação |
| Delivery | Expedição e recepção, autor, observações, comprovativos privados e confirmação pelo comprador |
| Disputes | Abertura pelo comprador, evidência privada, bloqueio financeiro e decisão auditada do operador |
| Reputation | Uma avaliação do comprador por pedido concluído; consulta pública do vendedor |
| Notifications | Avisos internos persistentes, notificações de organizações e marcação de leitura |

O painel operacional apresenta pedidos, disputas, movimentos, saldos, divergências e pagamentos pendentes. Os comprovativos são acessíveis apenas ao proprietário, aos membros autorizados dos participantes e ao operador. Imagens de produtos são explicitamente públicas.

## Clean Architecture e DDD

Cada módulo organiza-se em `api`, `application`, `domain` e `infrastructure`, conforme a necessidade. Os agregados comerciais, objectos de valor e transições são Java puro. Os casos de uso dependem de portas; adapters JPA implementam persistência. Controllers orquestram HTTP, identidade e transacções.

Os módulos comunicam através dos contratos de `application`. O teste `ArchitectureTest` impede imports de Spring/JPA no domínio e na aplicação, imports de implementação entre módulos e dependência de controllers na infraestrutura. Foi adoptado este teste explícito de fronteiras; Spring Modulith não foi acrescentado.

As regras de pedidos, stock, dinheiro e journal estão no domínio. Cadastros simples usam contratos de aplicação e adapters mais directos, como permitido pelo documento. Produtos, ofertas, stock, procura e pedidos continuam entidades distintas.

JPA mantém `ddl-auto: validate`, `open-in-view: false` e versões optimistas onde aplicável. Flyway controla o esquema; a migration específica de PostgreSQL impede alterações e remoção de linhas do journal.

## Decisões comerciais do MVP

- Utilize um vendedor e uma oferta por pedido. Organize o stock em lotes com localização, validade opcional e reservas por pedido, conforme a [evolução funcional](mvp-evolucao.md). Preserve um saldo agregado consistente com os lotes.
- Reserve stock durante 15 minutos. Cancele pedidos não pagos quando a reserva expirar. Preserve a reserva enquanto uma cobrança estiver pendente de confirmação.
- Guarde título, unidade, quantidade, preço, endereço e condições no pedido. Preserve esses valores durante as transições.
- Use MZN no fluxo comercial, `BigDecimal`/NUMERIC e duas casas para valores monetários. Aceite apenas quantidades inteiras nas novas operações; preserve os valores fraccionários históricos, conforme a decisão em `mvp-experiencia.md`.
- Calcule preço × quantidade e arredonde o total a cêntimos com HALF_UP; rejeite um total zero. Rejeite preços introduzidos com fracções de cêntimo.
- Serialize decimais como strings JSON. Formate valores monetários no frontend sem os converter para `Number`.
- Após a recepção, o comprador autoriza a transferência. Se não agir, a libertação é automática: a recepção é confirmada 7 dias (`muvi.orders.receipt-window-days`) após a mais tardia de três datas — expedição, última actualização, ocorrência ou entrega registada pelo transportador, e prazo de entrega (`orders.delivery_due_at`) — e a transferência é autorizada 3 dias após a recepção (`muvi.orders.settlement-window-days`). Uma disputa aberta suspende os dois prazos; uma devolução ou troca em curso suspende o segundo. O vendedor também pode abrir disputa depois da expedição (`openedBy` guarda o autor; antes da expedição, recusa o pedido); o gestor decide (libertar, reembolsar tudo ou `PARTIAL` com `refundAmount`: reembolsa parte dos produtos e liberta o restante, com a comissão só sobre o que o vendedor mantém) e as duas partes são avisadas. Devoluções que escalam seguem a mesma decisão. A migração V76 data pelo momento da instalação os pedidos já expedidos ou recebidos sem registo no histórico, para os prazos começarem a contar. Se o transportador desistir depois do pagamento, o vendedor tem 2 dias para assumir a entrega (`POST /api/orders/{id}/transport/take-over`; o valor do transporte já pago segue para ele, o preço do comprador não muda); sem solução, o comprador é reembolsado e o stock regressa. O comprador pode cancelar a qualquer momento. Antes da expedição, comprador (`cancel`) e vendedor (`decline`) podem cancelar um pedido pago com reembolso.
- O prazo de entrega começa no pagamento e soma os dias úteis máximos da oferta, copiados para o pedido na criação (`orders.lead_days`); sem prazo, é o instante do pagamento. Uma janela agendada, o plano da viagem ou a nova previsão de uma ocorrência só o adiam, nunca o antecipam. A nova data pode ser, no máximo, daqui a 90 dias ou a do prazo já prometido, se for mais tarde; acima disso, a API recusa-a.
- Um pedido pago e não expedido é cancelado, com reembolso total e regresso do stock, 7 dias (`muvi.orders.dispatch-window-days`) após o prazo de entrega ou a última actividade logística. Comprador e vendedor recebem um lembrete 2 dias antes. Uma disputa suspende este prazo e a desistência do transportador mantém a sua regra de 2 dias. Não se aplica à recolha no vendedor, que tem regra própria, nem aos pedidos pagos antes da V98, que ficam sem prazo de entrega; nestes, o comprador continua a poder cancelar.
- Uma recolha no vendedor, paga e sem registo de entrega, nunca é cancelada automaticamente, porque o artigo pode ter sido levantado sem registo. Comprador e vendedor recebem um lembrete 7 dias após o prazo de entrega ou a última actividade logística; aos 14 dias (`muvi.orders.pickup-window-days`), o sistema abre uma disputa (`openedBy: SYSTEM`) e a gestão decide. `RELEASE` numa recolha ainda sem registo equivale a confirmar que o artigo foi entregue: regista a entrega e os prazos de recepção e transferência seguem normalmente.
- A gestão é avisada quando uma disputa é aberta ou uma devolução ou troca é escalada e, uma única vez, ao fim de 3 dias sem decisão. Os avisos não incluem dados do negócio e ligam ao caso. Como os papéis pertencem ao Keycloak, a API guarda apenas a data em que cada conta entrou pela última vez com o papel de gestor (`accounts.manager_seen_at`); avisa as que entraram nos últimos 30 dias, excepto as que participam no negócio, e apaga a data quando a conta volta a entrar sem esse papel. Nenhum caso é decidido automaticamente por falta de resposta da gestão.
- O prazo para reclamações da oferta é um compromisso do vendedor e não retém o pagamento: depois da transferência, as reclamações são tratadas directamente entre as partes. A interface di-lo ao comprador e ao vendedor.
- Permita uma disputa por pedido antes da autorização de transferência. A decisão RELEASE remove o bloqueio; a decisão REFUND solicita o reembolso. Uma disputa resolvida não é reaberta. Se a disputa suspender uma transferência já autorizada, a autorização seguinte (do comprador, automática ou após `PARTIAL`) cria uma tarefa de transferência própria; o ID estável da operação continua a impedir um segundo movimento.
- Configure comissão entre zero e um exclusivo; adopte zero por omissão. Arredonde a comissão com HALF_UP e registe valor líquido e comissão numa única operação equilibrada.
- Autorize OWNER a gerir membros e negociar, TRADER a negociar e VIEWER a consultar. Verifique as permissões no backend para cada recurso.
- Valide categorias, campos específicos e formatos dos atributos opcionais. Utilize os schemas de aplicação documentados em `mvp-evolucao.md`; o documento não estabelece campos obrigatórios por categoria.

## Consistência financeira e concorrência

A criação idempotente bloqueia o participante comprador e verifica a mesma chave e conteúdo. A reserva bloqueia a linha de stock; a base de dados também impõe saldos não negativos. Cancelamento e expiração devolvem a reserva uma vez; confirmação financeira consome-a uma vez.

A disputa e a autorização de transferência bloqueiam a mesma linha de pedido. As operações usam IDs estáveis por pedido/tipo; confirmar ou reconciliar repetidamente não lança uma segunda cobrança ou transferência. Os resultados do parceiro são conferidos por pedido, tipo, moeda e valor.

O journal utiliza partidas dobradas equilibradas e imutáveis. Uma correcção deve utilizar um lançamento de reversão. O PostgreSQL rejeita UPDATE/DELETE de linhas financeiras. O registo conserva referências externas, actor e instantes; decisões de disputa incluem explicação e operador.

A outbox persiste tarefas na mesma transacção da alteração comercial. O worker processa tarefas separadamente, com reintentos e atraso crescente, e reconcilia operações pendentes. As rotinas periódicas (reservas expiradas, prazos de recepção e transferência, devoluções, procuras e desistências de transporte) tratam cada registo na sua própria transacção: um registo inconsistente fica por tratar, com `maintenance_failed` no log (tarefa, ID e tipo de erro), sem parar os restantes nem a fila. O simulador guarda as próprias operações na base de dados para preservar resultados entre reinícios.

## Autenticação e ficheiros

### Papéis da plataforma

A conta pode acumular `comprador` e `vendedor`, atribuídos no Keycloak. O papel `gestor` é exclusivo de gestão e tem precedência sobre quaisquer papéis comerciais presentes no token. Novos registos recebem `comprador` por omissão. `comprador` permite iniciar compras, publicar procuras e aceitar propostas; `vendedor` permite publicar produtos, ofertas e propostas, alterar ofertas e gerir stock. O vendedor pode actuar individualmente ou por uma empresa: ambos seguem as mesmas regras de venda. As permissões OWNER/TRADER/VIEWER da empresa continuam obrigatórias e não substituem o papel de vendedor.

`gestor` tem `/operations` como página inicial e navegação centrada em Operações/Vendedores, com disputas e registos em destaque. Abrir `/` ou `/demands` com sessão de gestor encaminha para operações. `gestor` administra as operações da plataforma: consulta pedidos e comprovativos de todos os participantes, resolve disputas, reconcilia pagamentos e recupera tarefas com motivo auditado. O papel antigo `operator` permanece compatível como gestor. A gestão não permite agir como comprador ou vendedor de outra conta, nem dispensar confirmação de recepção ou autorização financeira do comprador. O gestor não pode negociar, comprar, usar o carrinho, publicar procuras/ofertas/propostas ou gerir stock, mesmo com comprador/vendedor atribuídos. As rotas comerciais privadas ficam bloqueadas; consulta pública do mercado e procuras, perfil, notificações, comprovativos autorizados e operações de gestão continuam disponíveis.

As restrições de papel comercial aplicam-se ao início de novos negócios. A leitura e o processamento de pedidos e negociações existentes conservam as permissões dos participantes, mesmo após retirar um papel comercial, excepto para contas que tenham gestor. A restrição do gestor não apaga pedidos, carrinhos, reservas ou históricos nem autoriza decisões financeiras em nome do comprador; as tarefas duráveis existentes continuam a ser processadas. Nenhum papel permite escolher outro comprador. `/api/accounts/me` devolve `roles`, `canBuy`, `canSell` e `manager`; `operator` continua disponível por compatibilidade. Menus e formulários reflectem os papéis, mas a API verifica sempre a autorização.

O realm versionado configura os papéis e as contas de demonstração. Para um realm existente, utilize `scripts/configure-keycloak-roles.py`, que actualiza os papéis sem recriar contas, passwords ou dados comerciais. O acesso de vendedor pode ser solicitado pela própria conta e aprovado, com motivo, por outro gestor; a activação durável no Keycloak e a renovação da sessão estão descritas no [fluxo de vendedores](mvp-experiencia.md#tornar-se-vendedor). As restantes atribuições são feitas explicitamente pelo administrador no Keycloak ou pelo argumento `--user`/`--roles` do script. A aplicação não permite promoção pelo próprio utilizador. Depois de alterar papéis, actualize a sessão ou volte a entrar para obter um token actualizado.

O Next.js utiliza Authorization Code com PKCE, state e cookies HttpOnly. Iniciar sessão preserva a página interna de origem (query/âncora) num destino validado, associado ao state durante dez minutos e apagado no callback; sem destino válido, usa a entrada por omissão do papel. O BFF só encaminha recursos permitidos, valida Origin nas mutações e mantém tokens no servidor. A API valida assinatura, issuer, audience `muvi-api`, subject e expiração.

O realm local inclui os scopes básicos de identidade e roles. Num cliente já existente, associe-os pelos endpoints de default client scopes da [Admin REST API do Keycloak](https://www.keycloak.org/docs-api/26.7.4/rest-api/index.html); alterar a representação do cliente não substitui essa associação.

Uploads aceitam PNG, JPEG, WebP e PDF até 5 MB. A API descodifica imagens, limita a dimensão a 16 megapíxeis, verifica a quota da conta e exige ClamAV em produção. Os ficheiros ficam num bucket privado e a API serve imagens públicas e comprovativos autorizados. O adapter filesystem permite desenvolvimento sem S3.

## Execução e operação

O [README do workspace](../README.md) descreve Docker e desenvolvimento local. Compose inclui PostgreSQL, Keycloak, MinIO e perfis para construir API e web. O proxy Traefik local é opcional, usa configuração de ficheiro e não requer acesso ao socket Docker.

Há exemplos de HTTPS com redirect, routers e ACME em `infra/traefik/`. O estado ACME deve ser persistido e o desafio HTTP-01 necessita da porta 80 acessível, conforme a [documentação oficial do Traefik](https://doc.traefik.io/traefik/v3.5/reference/install-configuration/tls/certificate-resolvers/acme/). Esses exemplos precisam de domínios e URLs de implantação; não foi realizada publicação externa nem emissão de certificados.

As pipelines GitLab dos projectos verificam lint/tipos/testes/build e testes PostgreSQL isolados. Não executam implantação. Actuator fornece health/info; o painel expõe operações pendentes. Monitorização externa, backups, recuperação da VM, email/SMS e credenciais de produção dependem da infraestrutura de operação e não foram activados.

## Validação

Os testes cobrem regras do domínio, fronteiras arquitecturais, validação JWT, precisão e arredondamento, permissões de organizações, acesso privado, idempotência, reservas simultâneas, expiração, corrida entre disputa e libertação, comissões, cobrança e transferência pendentes, reconciliação e imutabilidade do journal em PostgreSQL.

Os testes Playwright executam com Keycloak, PostgreSQL e MinIO reais: pesquisa/filtros/layout móvel; compra com timeout, entrega, transferência e avaliação; publicação com imagem S3 e atributos; acesso e reconciliação do operador. Os dados de demonstração são persistidos pela API; os testes não substituem o backend por respostas fictícias.

A implementação dos papéis acrescentou nove testes de autorização na API e quatro cenários de navegador. Os 77 testes passaram em PostgreSQL isolado; `./mvnw verify` passou com três verificações exclusivas de PostgreSQL omitidas em H2. Os 24 cenários de navegador foram validados, incluindo a actualização da mensagem de acesso de operador para gestor. Passaram também os seis testes unitários, lint, TypeScript, build Webpack e validação do Compose. A conta e a navegação foram inspeccionadas em desktop e telemóvel. A reaplicação do script do Keycloak confirmou as atribuições e o papel por omissão sem recriar contas.

Execute as verificações dos READMEs. As instruções imperativas de validação encontram-se em `agents.md`.

Resultados da primeira entrega (anteriores à expansão documentada em [mvp-evolucao.md](mvp-evolucao.md)): 34 testes passaram com PostgreSQL, sem falhas ou testes ignorados. A execução H2 passou com 33 testes e ignorou apenas a verificação específica do trigger PostgreSQL. Passaram os dois testes unitários do frontend, os quatro percursos Playwright, ESLint, TypeScript, build Webpack, empacotamento do JAR, verificação de whitespace e validação do Compose. As pipelines GitLab e a emissão de certificados HTTPS não foram executadas.

## Pesquisa de texto completo

A pesquisa pública de ofertas e procuras usa FTS PostgreSQL, com `plainto_tsquery`, configuração portuguesa com `unaccent`, título com maior peso e ordenação por relevância. V18 acrescenta projecções `tsvector`, índices GIN, preenchimento dos anúncios existentes e triggers de actualização transaccional; as entidades comerciais e os snapshots financeiros mantêm os contratos anteriores. O adapter usa parâmetros SQL ligados, whitelists de ordenação e a mesma condição para conteúdo e contagem. Não há dependências de persistência no domínio/aplicação nem alterações às permissões.

As procuras passam a aplicar texto, categoria e ordenação na base antes do limite de 200, também no âmbito próprio autorizado. O frontend conserva o rascunho na navbar, reduz pedidos ao escrever, cancela respostas antigas e mantém a lista quando uma pesquisa falha. Mercado conserva as páginas de 12, filtros por raio e carregamento contínuo. Consulte [a política funcional](mvp-experiencia.md#pesquisa-de-texto-completo).

A suite PostgreSQL isolada passou com 115 testes, incluindo seis novos cenários de FTS. Foram verificados flexões/acentos, termos em campos distintos, relevância, alterações dos documentos, caminho de índice GIN, paginação/raio, limite de procuras, histórico privado e entradas inválidas. A suite portátil `./mvnw verify` passou com as verificações exclusivas de PostgreSQL assinaladas como ignoradas. `pnpm check`, testes unitários e build Webpack passaram; os sete cenários focados de navegador passaram com os serviços reais, incluindo desktop/telemóvel, preço/raio, âmbito próprio, falha e resposta antiga. V18 foi aplicada localmente, sem anúncios por indexar, e o servidor conserva o JAR estável anterior.

A regressão de navegador revelou transbordo no painel móvel perante títulos longos sem espaços, exposto pelos anúncios de teste FTS. As linhas do painel permitem agora reduzir e quebrar esse texto; a largura foi confirmada em 390 px e o cenário FTS conserva essa verificação.

A execução completa do navegador validou 76 dos 77 cenários; o único caso que falhou foi a verificação de largura do painel móvel acima. Após a correcção, a negociação e os três cenários FTS passaram novamente (quatro testes), incluindo a verificação do painel com títulos longos. Os 77 cenários ficaram assim validados. `pnpm check` e o build Webpack final também passaram depois da correcção; Compose e `git diff --check` nos três repositórios estão válidos. A base PostgreSQL de teste criada para esta actividade foi removida e os serviços locais permanecem activos.

## Pesquisa aproximada

Mercado e procuras combinam o FTS com candidatos indexados por `pg_trgm`, confirmados por distância de edição limitada. A comparação também reconhece flexões portuguesas, permitindo “vazo” encontrar “vasos”. Correspondências completas FTS precedem as aproximadas na relevância; cada termo útil mantém-se obrigatório. Preço/distância/prazo/título explícitos e os filtros de categoria, participante e estado conservam os contratos anteriores. Termos curtos e palavras acima dos limites documentados mantêm apenas FTS; não há tradução ou pesquisa semântica. Consulte [a política](mvp-experiencia.md#tolerância-a-erros-de-escrita).

V19 acrescenta `pg_trgm`/`fuzzystrmatch`, projecções de texto/título/palavras e índices GIN para os mesmos textos públicos já pesquisáveis. Os triggers mantêm estas projecções na transacção da publicação/alteração. V20 combina a comparação limitada com as flexões do dicionário português, preservando as migrations anteriores. O adapter liga todos os termos como parâmetros e usa `SET LOCAL` para o limiar de candidatos, que termina com a transacção; a distância de edição confirma os candidatos antes de contar ou paginar.

Foram escritos seis testes PostgreSQL de comportamento antes da implementação. A suite completa PostgreSQL passou com 121 testes, sem ignorados; `./mvnw verify` passou com 18 verificações exclusivas de PostgreSQL ignoradas no H2. Passaram também `pnpm check`, testes unitários e build Webpack. As migrations foram aplicadas localmente e todas as ofertas/procuras existentes têm a projecção aproximada preenchida. O JAR FTS anterior foi preservado.

Passaram 22 cenários de navegador focados na pesquisa: erros de escrita reais no Mercado/Procuras, ordenação por preço, âmbito próprio, falhas/respostas antigas, raio, edição/publicação de pontos, navbar desktop/telemóvel, idioma e rolagem infinita. As consultas públicas locais confirmaram “vazo” a encontrar os anúncios de “vasos” e “ceramcia” a encontrar “cerâmica”. Compose e whitespace estão válidos; os serviços locais permanecem activos. A base isolada criada para os testes foi removida.

## Hierarquia do catálogo

A API define 16 categorias e 81 subcategorias num catálogo público partilhado. Produtos e procuras guardam o código opcional; ofertas projectam a classificação do produto. V21 acrescenta os campos/índices e V22 inclui o nome público no FTS e na pesquisa aproximada transaccional. A árvore alimenta os selectores dependentes do frontend e os sete idiomas. O filtro é aplicado antes da contagem/paginação/limite. Procuras classificadas exigem ofertas da mesma subcategoria, sem alterar a compatibilidade das antigas. Consulte [a política](mvp-experiencia.md#categorias-e-subcategorias).

Os nove novos testes cobrem a hierarquia, compatibilidade, pertença, propostas e pesquisa. A suite PostgreSQL isolada passou com 130 testes, sem ignorados; `./mvnw verify` passou com 19 verificações específicas de PostgreSQL ignoradas no H2. Passaram lint, TypeScript, testes unitários e build Webpack. V21/V22 foram aplicadas localmente e nenhuma oferta/procura ficou sem projecção de pesquisa. A base isolada desta actividade foi removida e os JARs anteriores foram preservados.

Foram validados os 83 cenários de navegador: 77 passaram na execução completa; quatro testes antigos precisavam de seleccionar o nome exacto de Categoria após a adição de Subcategoria, e o novo cenário móvel precisava de submeter explicitamente a pesquisa na navbar. A entrada da paginação de gestão também falhou nessa execução. Os 11 cenários de categorias, procuras e paginação passaram na repetição, incluindo os seis novos. Os selectores mantiveram todas as verificações anteriores. Mercado/procuras foram inspeccionados em 1440 e 390 px, sem transbordo horizontal; a classificação e as traduções foram confirmadas pela API real. Compose e whitespace nos três repositórios estão válidos.

## Devoluções e trocas (política financeira)

- Um pedido pode ter várias devoluções ou trocas parciais, até à quantidade comprada (`quantity`, inteiro; sem valor, usa-se o que resta). Cancelados libertam as unidades.
- Só se pedem com o pedido recebido, aberto, sem disputa, com os fundos retidos e sem transferência autorizada. Enquanto houver uma em curso, a transferência ao vendedor fica suspensa (manual e automática).
- Quando o vendedor confirma a recepção de uma devolução (não troca), as unidades regressam aos lotes de onde saíram. Uma devolução concluída pelo comprador ou pelo prazo reembolsa preço unitário × unidades, em reembolso parcial, e o restante segue para o vendedor; se cobrir o pedido todo, o reembolso é total. Recusas, cancelamentos e o encerramento pela gestão (`CLOSE`) não reembolsam. Depois de o artigo sair do comprador, a gestão pode também decidir `REFUND` num caso escalado, seja devolução ou troca: reembolsa as unidades do processo e encerra-o, sem repor stock que o vendedor não confirmou. Se a devolução for concluída durante uma disputa, o crédito espera pela decisão: `RELEASE` reembolsa-o (quando não houver outra devolução em curso), `REFUND` já o cobre e `PARTIAL` tem de ser, no mínimo, igual ao crédito.
- Um passo sem resposta durante `muvi.returns.step-window-days` (7) avança sozinho: pedido sem resposta do vendedor, artigo enviado de volta sem confirmação do vendedor e troca recebida sem envio da substituição passam à gestão, com os fundos retidos até haver decisão, e aparecem em «Tudo por decidir»; recusa sem reacção ou envio de volta em falta, do lado do comprador, cancela; devolução recebida sem conclusão do comprador conclui e reembolsa; substituição enviada sem conclusão do comprador conclui sem reembolso. Quando as devoluções terminam sem reembolso, o comprador recebe nova janela para autorizar a transferência e o aviso diz que ainda pode abrir uma disputa, se não tiver usado a única do pedido.
- Depois de o pedido concluir já não se pedem devoluções: os fundos saíram do ledger.

## Carrinho, propostas, transportador e avaliações

- Pedidos do mesmo carrinho (chave `cart:{id}:…`) pagam-se de uma vez em `POST /api/payments/orders/capture-all` (simulador: `/simulator/orders/capture-all`), de 2 a 20 pedidos, em transacção única. Cada pedido mantém a sua operação e o seu ledger. A cotação e cobrança de transporte continuam por pedido.
- Aceitar uma proposta já não fecha a procura: reserva as unidades. A procura só fecha, rejeitando as restantes propostas, quando os pedidos pagos cobrem a quantidade; um pedido expirado ou cancelado reabre a proposta (`REOPENED`). Um lote parcial deixa o restante em aberto e outras propostas podem cobri-lo. Reconciliação lazy no aceite e periódica no worker.
- O transportador atribuído regista a recolha/expedição (`dispatch`) e a entrega (`delivered`, com etapa de acompanhamento `DELIVERED`). O comprador continua a confirmar a recepção. A janela de recepção automática conta desde a última actividade logística, não só desde a expedição.
- Um comprador reembolsado depois da expedição (pedido cancelado e reembolsado) pode avaliar vendedor e produto, tal como numa compra concluída.
- As datas da janela de entrega no histórico usam Africa/Maputo (`dd/MM/yyyy HH:mm`).

- Empresas compram: pedidos, carrinho (`buyerId` no checkout) e procuras podem pertencer a uma empresa em que o actor é OWNER/TRADER (selector «Comprar como»). Procuras antigas de empresas já podem ser aceites por esses membros.

- Se o transportador desiste depois do pagamento, o vendedor pode também convidar outro transportador aprovado (`POST /api/orders/{id}/transport/designate`, resposta em `/transport/respond`, convites em `GET /api/orders/transport-offers`): aceita pelo mesmo valor já cobrado, que o preço do comprador não muda. Cada desistência é registada por transportador, por isso o novo transportador não fica bloqueado. O prazo de 2 dias conta desde a última desistência.
- Os relatórios de vendas por categoria e de comissões somam preço unitário × quantidade (antes somavam só o preço unitário).
- Continua por fazer: uma cotação e cobrança de transporte únicas para artigos do mesmo vendedor no carrinho. Cada pedido tem o seu transporte, destinatário e ledger; juntar exige decidir como repartir uma taxa única por pedidos e cargas com origens diferentes.

## Transporte partilhado no carrinho

- `POST /api/delivery/quotes/group` recebe 2 a 20 linhas do mesmo vendedor e origem, mais o destino, e devolve, por transportador que consegue levar tudo e fica mais barato do que em separado, uma cotação de grupo: `total` (o preço de uma só viagem, com o mínimo do transportador), `individualTotal`, `savings` e uma cotação por oferta (`members`) cujos valores somam exactamente o total (repartição proporcional ao valor de cada linha; os cêntimos que sobram vão para a primeira). A carga combinada soma os pesos e usa a maior dimensão; sem pesos conhecidos não se aplicam limites, como nas cotações individuais.
- O comprador pede a confirmação em `POST /api/delivery/groups/{id}/request`; o transportador responde uma só vez, no pedido da primeira cotação (que lista os artigos e o preço total), e aceitar confirma todas as cotações do grupo. `GET /api/delivery/groups/{id}` acompanha o estado e `POST …/cancel` desfaz.
- O checkout continua a receber `transportQuotes` por oferta. As cotações de um grupo só se usam no checkout do carrinho (uma compra isolada devolve conflito) e exigem comprar todos os artigos do grupo, para o transportador receber o que aceitou. Cada pedido mantém o seu destinatário, a sua operação `TRANSPORT` e o seu ledger.
- Cancelar ou reembolsar um só pedido do grupo não refaz o preço: o transportador conserva a parte desse pedido. A migração V82 guarda a pertença aos grupos.
