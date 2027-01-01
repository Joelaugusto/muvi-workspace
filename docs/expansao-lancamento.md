# Expansão para lançamento

Trabalho autorizado em seis etapas, cada uma validada e guardada em commit antes da seguinte:

1. Edição completa de produto: autor vendedor, versão obrigatória, título/descrição/classificação/atributos/galeria. A unidade é imutável para preservar lotes e quantidades. Produtos partilhados actualizam todas as suas ofertas; pedidos já criados conservam os snapshots e propostas anteriores conservam preços/condições. A classificação actual rege novas propostas. Repetir uma edição idêntica na revisão imediatamente seguinte recupera a edição; uma versão antiga com conteúdo diferente falha. Reenviar a criação original depois de editar não recria nem reverte o produto.
2. Filtros: limites de preço em MZN com precisão exacta, disponibilidade e atributos válidos da categoria; aplicar antes da contagem/paginação, combinando texto, classificação e raio.
3. Página pública do vendedor: descrição e área de atendimento explicitamente públicas, ofertas activas paginadas e avaliações agregadas. Não publicar telefone, contactos ou dados privados da conta automaticamente.
4. Denúncias/reclamações: conta autenticada comunica anúncio ou vendedor, acompanha o próprio processo; gestor consulta, responde e decide com motivo, versão e histórico imutável. Não resolve disputas financeiras nem apaga negócios automaticamente.
5. Notificações externas: preferências e contactos verificados, entrega durável com reintentos, configuração de fornecedor no servidor. Manter avisos internos; não enviar para contactos não verificados nem expor dados privados em logs. Configurar recuperação Keycloak via SMTP sem modificar contas existentes.
6. Lançamento: integração de pagamentos dependente do contrato do prestador (cobrança, consulta, transferência e reembolso compatíveis), configuração explícita e desactivada até válida. Preservar retenção, confirmação e autorização do comprador. Acrescentar backups, recuperação isolada testada, métricas e alertas; implantação pública depende do domínio/infraestrutura do utilizador.

O utilizador confirmou que ainda não tem fornecedores ou domínio e pediu configuração por variáveis de ambiente. Entregar adapters e contratos documentados, desactivados por omissão, com validação local; não inventar credenciais, contratos de custódia ou resultados de serviços externos.

## Etapa 1 — edição de produto

Concluída. V23, revisão privada, edição por autor vendedor, galerias/atributos/classificação e criação idempotente preservada. 136 testes passaram no PostgreSQL isolado, incluindo edições concorrentes, propriedade de fotos, imagens antigas e snapshots. `./mvnw verify`, `pnpm check`, testes unitários e build Webpack passaram. Os seis cenários de categorias e o da galeria passaram; os dois novos de edição passaram em 1440/390 px após corrigir a quebra de títulos longos nos cartões do vendedor. Serviços e volumes existentes foram recuperados sem recriar contas ou dados.

## Contrato dos filtros

Preço mínimo/máximo são inclusivos em MZN, até duas casas decimais e sem arredondamento; zero é válido. Rejeitar negativos, excesso de precisão e intervalo invertido. Disponibilidade significa stock não expirado suficiente para a quantidade mínima, respeitando reservas. Até cinco atributos exactos sem distinguir maiúsculas/minúsculas, limitados aos campos públicos do schema da categoria escolhida; exigir categoria e rejeitar campos desconhecidos. Combinar todas as condições antes de contar/paginar. Mudar de categoria limpa apenas os atributos dependentes; texto submetido, preços e raio permanecem. A projecção de atributos é pública, transaccional e preenchida para produtos existentes por migration.

## Etapa 2 — filtros

Concluída. V24/V25, limites monetários exactos, stock suficiente e atributos públicos indexados. 139 testes passaram no PostgreSQL isolado; `./mvnw verify`, `pnpm check`, testes unitários e build Webpack passaram. Os 13 cenários de navegador de filtros, FTS e rolagem passaram; interface inspeccionada em 1440/390 px. As 259 entradas de atributos dos produtos locais coincidem com a projecção, incluindo registos anteriores.

## Contrato da página pública do vendedor

A apresentação é opcional, pública e editável pelo próprio vendedor ou pelo OWNER da empresa, com versão obrigatória e recuperação de reenvio idêntico. TRADER/VIEWER não alteram a identidade pública da empresa. A página existe quando há apresentação explícita, ofertas activas ou avaliações; não expõe contas arbitrárias sem actividade pública. Nome comercial, descrição e área de atendimento são públicos; contactos, subject, endereços privados e identificadores das compras não são publicados. Ofertas activas têm paginação de 12 e avaliações de três; média/contagem abrangem todas as avaliações do vendedor, sem o limite histórico de 100. A unidade e os detalhes dos pedidos mantêm-se.

## Etapa 3 — página pública do vendedor

Concluída. V26, apresentação própria/empresa com versão e autorização OWNER, ofertas activas em páginas de 12 e avaliações públicas em páginas de três, com totais completos. 142 testes passaram no PostgreSQL isolado; a preparação das datas de avaliações foi adaptada a Timestamp JDBC. `./mvnw verify`, `pnpm check`, testes unitários e build Webpack passaram. Passaram os cenários de página pública, menus, papéis e rolagem; as ligações independentes nos cartões foram corrigidas e clicadas em 1440/390 px. Contactos e identificadores privados das compras permanecem fora do novo contrato público.

## Contrato das reclamações

Reclamações são privadas entre autor e gestão, incluindo denúncias de ofertas/vendedores públicos ou um assunto geral. O denunciado não recebe a identidade nem o conteúdo. Até 20 casos abertos/em análise por conta; criação e mensagens têm chave de idempotência. Listas próprias e de gestão têm 20 entradas por página, com contagem global e ordem estável. Estados OPEN, IN_REVIEW, RESOLVED e DISMISSED; decisões exigem motivo e versão e não podem ser tomadas pelo próprio autor. Mensagens só em casos abertos/em análise; cada acontecimento incrementa a versão e o histórico é imutável. Exibir os últimos 200 acontecimentos com a contagem completa identificada. Respostas/decisões notificam o autor através da outbox, sem mudar pagamentos, stock, ofertas ou pedidos automaticamente.

## Avisos externos configuráveis

Email SMTP e SMS por gateway HTTP são opcionais e ficam desligados por omissão. Cada conta pessoal confirma o contacto por código de seis dígitos (dez minutos, cinco tentativas, intervalo mínimo de um minuto) antes de activar avisos. Alterar o contacto exige nova confirmação e desactiva o canal. Desactivar avisos não apaga os avisos internos nem dados comerciais. Os códigos são cifrados com AES-GCM usando chave exclusiva do servidor; não aparecem na outbox, nas respostas HTTP ou nos logs. Os trabalhos de confirmação expirados deixam de ser enviados.

A entrega interna e o agendamento externo são transaccionais; o transporte externo corre num trabalho separado. Antes de enviar, volta-se a verificar contacto, preferência e participação na empresa. O email usa Message-ID estável, mas SMTP pode duplicar após uma confirmação perdida; o SMS exige idempotência do gateway. Não enviar dados de pedidos no SMS/email: comunicar apenas que existe uma actualização e convidar a abrir a app. A recuperação de palavra-passe continua no Keycloak, com SMTP configurado por script explícito sem recriar o realm. Não activar serviços nem enviar mensagens reais durante esta implementação.

Etapa 4 concluída: 147 testes PostgreSQL passaram; verify, check, testes unitários e build passaram. Os cenários de reclamação e decisão foram validados em 1440 e 390 px, com inspecção visual. O primeiro arranque do cenário desktop excedeu o tempo; a repetição de ambos passou sem alterar as asserções.

## Preparação operacional e de pagamentos

Sem fornecedor contratado, a integração financeira é uma ponte HTTP configurável, desactivada por omissão fora de local/test. Exige contrato idempotente por UUID de operação, consulta durável, associação de participantes a contas autorizadas no fornecedor e valores exactos. Respostas incompletas, inconsistentes, timeouts e erros de rede ficam pendentes; não confirmam fundos nem libertam stock. A ponte deve obter consentimento do pagador e cumprir os requisitos do fornecedor antes de responder sucesso. Transferências continuam a exigir recepção e autorização, do comprador ou automáticas pelos prazos, e respeitam disputas. A implementação não cria custódia real, credenciais ou homologação financeira.

Os backups devem ter permissões restritas, manifestos e verificação de integridade. O teste de recuperação usa exclusivamente uma nova base isolada, nunca a base de utilização. O Keycloak actual usa H2 persistido; uma cópia consistente exige paragem dos seus nós antes da cópia/exportação, em janela de manutenção. Não se executa essa paragem automaticamente. A monitorização fica na rede interna, com alertas para API indisponível, pagamentos incertos e tarefas falhadas/atrasadas; não publica dados nem métricas na internet.

Etapa 5 concluída: verify com 155 testes (vinte específicos de PostgreSQL ignorados em H2) e suite PostgreSQL com os 155 aprovados. SMTP e SMS testados com capturas locais, sem fornecedores externos. Check, testes unitários, build e quatro cenários desktop/móvel de avisos/reclamações passaram; Compose validado.

Ao mudar de parceiro, operações com referência de outro adapter não são reenviadas ao fornecedor novo. Permanecem nos registos e são assinaladas como divergências no relatório operacional; pagamentos pendentes continuam a exigir resolução com o parceiro original. Não se convertem operações simuladas em fundos reais.

Antes de qualquer pedido ao gateway real, gravar a intenção financeira, o conteúdo imutável e uma tarefa PAYMENT_EXECUTE na mesma transacção do estado PROCESSING/PENDING. O HTTP inicial apenas agenda. O worker contacta a ponte numa transacção posterior; uma resposta incerta mantém a tarefa disponível para reintento com a mesma referência. Consultas GET nunca iniciam cobranças. O simulador local conserva a confirmação imediata dos seus testes.

## Validação final da preparação operacional

Em 24/10/2026, `./mvnw verify` passou com 164 testes (21 específicos de PostgreSQL ignorados em H2); a execução numa base PostgreSQL nova passou com os 164, sem ignorados. Lint, tipos, testes unitários e build Webpack do frontend passaram. As três configurações Compose foram validadas com parâmetros fictícios, sem publicação.

O backup da base foi recuperado numa base isolada: 390 pedidos e 356 linhas de journal, com equilíbrio confirmado. As três guardas de recuperação passaram; a base original não foi alterada e a base de recuperação foi removida após sucesso. A cópia integral de ficheiros/Keycloak continua a exigir uma janela de manutenção e não foi executada.

Etapa 6 concluída: gateway financeiro durável configurável, acompanhamento assíncrono na interface, métricas protegidas, modelos de implantação e scripts de backup/recuperação. Os 94 cenários E2E passaram no build local de produção, sem recarregamentos do compilador de desenvolvimento. Incluem casos de reclamação recuperados após reload, navegação pública, página do vendedor e confirmação assíncrona. Desktop e telemóvel foram inspeccionados; testes e build do frontend, Compose e `git diff --check` passaram. Integrações externas permanecem desligadas e não foi efectuada publicação.
