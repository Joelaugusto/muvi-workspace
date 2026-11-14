# Integrações e operação

## Email e SMS

Os avisos comerciais por email e SMS estão desligados por omissão. A confirmação de email da conta é enviada pelo Keycloak no registo. A API lê variáveis do processo. Os exemplos do `.env` da raiz são encaminhados pelo Compose e pelo script `scripts/run-api-local.py`. Não coloque segredos em `NEXT_PUBLIC_*` nem no Git.

Configure `MUVI_NOTIFICATION_SECRET_KEY` com 32 bytes aleatórios em Base64 (`openssl rand -base64 32`), guarde-a num cofre e preserve-a nas cópias de segurança. Não rode a chave sem um plano para substituir os desafios pendentes. A aplicação recusa activar canais sem esta chave.

- Email no Compose: `MUVI_EMAIL_ENABLED`, `MUVI_EMAIL_FROM`, `MUVI_CHAT_RELAY_URL` e `MUVI_CHAT_RELAY_TOKEN`. Configure RabbitMQ e SMTP no [muvi-chat](../muvi-chat/README.md). A API também suporta SMTP directo com `MUVI_SMTP_*` em instalações autónomas sem `MUVI_CHAT_RELAY_URL`.
- SMS: `MUVI_SMS_ENABLED`, `MUVI_SMS_GATEWAY_URL` e `MUVI_SMS_GATEWAY_TOKEN`. O gateway é um contrato configurável a adaptar ao fornecedor que vier a ser escolhido.
- `MUVI_INTEGRATIONS_ALLOW_HTTP=true` permite HTTP e SMTP sem TLS apenas nos perfis local/test para servidores de captura. Em produção use HTTPS/TLS.

Contrato SMS: `POST` no URL configurado, `Authorization: Bearer <token>`, `Idempotency-Key: <UUID estável>`, JSON `{ "id": "UUID", "to": "+258…", "message": "texto" }`. O gateway deve deduplicar pelo ID e responder 200, 202 ou 204 após aceitação durável. Redireccionamentos não são seguidos. Timeout ou erro provoca reintento durável, com mensagem de erro sanitizada. O fornecedor deve suportar esse contrato directamente ou através de uma ponte própria.

O utilizador confirma cada contacto em Conta → Notificações e activa avisos explicitamente. Cinco códigos errados bloqueiam o desafio. Cada código expira em dez minutos e o consumidor do chat descarta códigos cujo prazo tenha terminado. Há um intervalo mínimo de um minuto entre desafios. O aviso externo informa apenas que existe uma actualização. Os detalhes permanecem na aplicação. Uma alteração de contacto desactiva avisos até nova confirmação. A API revalida preferência, contacto e participação antes de publicar na fila de email.

A outbox guarda referências, sem códigos nem contactos. O envio SMTP usa Message-ID estável e pode duplicar se a confirmação de aceitação se perder; não há garantia de entrega exactamente uma vez. Avisos internos permanecem disponíveis mesmo se o transporte externo falhar. A gestão pode consultar/repetir trabalhos falhados com motivo, sem obter os códigos.

## Recuperação de palavra-passe

A ligação «Esqueceu-se da palavra-passe?» no login e a rota `/recover-account` abrem o fluxo nativo do Keycloak. O formulário apresenta a mesma confirmação para contas existentes e desconhecidas. O Keycloak emite a ligação temporária de utilização única e valida a nova palavra-passe. A recuperação utiliza o endereço da conta Keycloak e funciona independentemente das preferências de avisos comerciais.

Depois de preparar o SMTP do chat, execute `python3 scripts/configure-keycloak-email.py` para configurar um realm existente. O script lê `.env` e variáveis de ambiente, configura SMTP e o tema de email Muvi e activa a confirmação de email. A recuperação fica activa por omissão e `MUVI_KEYCLOAK_RESET_PASSWORD=false` permite desactivá-la. `MUVI_KEYCLOAK_ADMIN_URL` e `MUVI_KEYCLOAK_REALM` seleccionam a instância e o realm. Valide a entrega com uma conta de teste no MailHog local ou no SMTP de staging.

Referências: [SMTP no Spring Boot](https://docs.spring.io/spring-boot/reference/io/email.html), [administração e email no Keycloak](https://www.keycloak.org/docs/latest/server_admin/index.html).

## Gateway de pagamentos

`MUVI_PAYMENT_MODE` selecciona `simulator` (somente local/test), `unconfigured` (padrão fora desses perfis) ou `http`. Configure `MUVI_PAYMENT_GATEWAY_URL`, `MUVI_PAYMENT_GATEWAY_TOKEN` e `MUVI_PAYMENT_TIMEOUT_MS` (1 a 30000; padrão 10000). As credenciais nunca chegam ao browser. `simulation` e `paymentsAvailable` da sessão reflectem o adapter efectivo; em modo externo desaparecem os controlos de simulação. O comprador inicia a cobrança por `POST /api/payments/orders/{id}/capture`.

Contrato da ponte, relativo ao URL base:

- `PUT operations/{operationId}` com `Authorization: Bearer <token>` e `Idempotency-Key: <operationId>`.
- JSON: `id`, `orderId`, `buyerId`, `sellerId`, `kind` (`CAPTURE`, `SETTLE`, `REFUND`), `amount` como string decimal exacta e `currency` (`MZN`). A ponte deve associar os participantes às contas/instrumentos autorizados no fornecedor e obter o consentimento necessário. Uma transferência envia o valor líquido; a comissão permanece no journal da aplicação.
- Resposta 200/201/202 com `id`, `orderId`, `kind`, `amount` como string decimal, `currency` e `status` (`PENDING`, `SUCCEEDED`, `FAILED`). Todos os dados devem coincidir com a operação. `SUCCEEDED` representa um resultado confirmado pelo fornecedor.
- `GET operations/{operationId}` devolve o mesmo contrato. 404 mantém a operação pendente; só o trabalho de envio repete o PUT com exactamente o mesmo ID e conteúdo. A ponte deve deduplicar de forma durável, incluindo depois de reinícios, timeouts e respostas perdidas; rejeitar conteúdo diferente sob o mesmo ID. Uma falha de consulta nunca significa automaticamente falha da cobrança.

O HTTP do comprador grava primeiro a intenção, o pedido imutável e a tarefa PAYMENT_EXECUTE na mesma transacção. Só depois de essa transacção confirmar é que o worker contacta o fornecedor; reintentos consultam/repetem a referência original. Consultas GET não iniciam cobranças. O pedido original é conservado e imutável no PostgreSQL. Timeouts, erros de rede/HTTP, JSON inválido e valores divergentes mantêm a operação pendente com referência estável para reconciliação. Não libertam reservas nem confirmam fundos. Rejeição explícita exige tratamento operacional; não inventa sucesso. Referências de adapters anteriores são preservadas e aparecem nas divergências, sem serem reenviadas ao novo fornecedor. A reconciliação só consulta referências do adapter activo. Resolva operações antigas com o parceiro original antes de mudar de modo.

A ponte é um ponto de integração a homologar quando escolher um fornecedor; não constitui integração nativa com M-Pesa, banco ou outro serviço. Não foram enviados fundos nem criadas contas financeiras. Antes de activar em produção, são necessários fornecedor, credenciais, associação de participantes, consentimento, regras de custódia/transferência e validação completa no sandbox do fornecedor. As regras existentes de recepção, autorização do comprador, disputas, idempotência, dinheiro exacto e journal equilibrado continuam obrigatórias.

### Confirmação assinada e reintentos

Em modo HTTP, configure `MUVI_PAYMENT_WEBHOOK_SECRET` com um segredo de pelo menos 32 caracteres partilhado apenas com a ponte. A ponte pode enviar o JSON da resposta para `POST /api/payment-webhooks/gateway`, com `Content-Type: application/json`. Envie em `X-Muvi-Timestamp` o instante Unix em segundos. Calcule `X-Muvi-Signature` em hexadecimal com HMAC-SHA256 sobre o timestamp, um ponto e os bytes exactos do corpo. A API aceita até 16 KiB e uma diferença de até cinco minutos. A resposta 204 confirma o processamento idempotente de uma operação existente. Use uma nova assinatura quando reenviar depois de expirar a janela. O webhook fica indisponível sem segredo e a consulta periódica continua activa. O Caddy de produção encaminha apenas este POST directamente à API.

A outbox reserva tarefas com `FOR UPDATE SKIP LOCKED` por até dois minutos. Se um worker parar, outro pode retomá-las. Pedidos HTTP ao gateway, notificações externas, activação de vendedores e arquivo de mensagens decorrem fora da transacção que reserva a tarefa. Os resultados financeiros são aplicados numa transacção curta sob o bloqueio do pedido. As tarefas financeiras pendentes continuam a repetir com intervalo crescente até uma hora. Uma falha confirmada de transferência ou reembolso continua sujeita à decisão explícita da gestão para iniciar uma nova tentativa.

### Limites HTTP e uploads

A API e o BFF aplicam limites por minuto e devolvem 429 com `Retry-After`. A API usa a identidade do JWT quando presente. Nos pedidos anónimos usa o endereço da ligação ou, com `MUVI_TRUST_EDGE_CLIENT_IP=true`, o `X-Muvi-Client-IP` reencaminhado. Em produção, o Caddy sobrescreve esse cabeçalho com o endereço do visitante, e o BFF e as páginas renderizadas no servidor reencaminham-no à API. Assim, os visitantes anónimos não partilham o limite do container web. Active a confiança apenas quando a API e o BFF forem alcançáveis exclusivamente através desse proxy. Sem proxy confiável, o BFF aplica um limite partilhado. O BFF admite 120 uploads por minuto e por endereço, porque muitos clientes móveis partilham o mesmo IP público; a API limita os uploads por conta e aplica a quota diária. Os contadores pertencem a cada instância.

Uploads têm quota por conta de 100 ficheiros e 100 MiB nas últimas 24 horas. As imagens são descodificadas, com limite de 16 megapíxeis. O Compose de produção inclui ClamAV na rede privada e conserva as assinaturas num volume. `MUVI_CLAMAV_IMAGE` permite fixar a imagem. `MUVI_CLAMD_HOST` e `MUVI_CLAMD_PORT` permitem usar um scanner privado existente. Em produção, uploads devolvem 503 quando a verificação está indisponível. O ClamAV recebe os ficheiros por `INSTREAM` e deve aceitar pelo menos 5 MiB por stream. Consulte a [imagem oficial do ClamAV](https://docs.clamav.net/manual/Installing/Docker.html) e o [protocolo clamd](https://docs.clamav.net/manual/Usage/ClamdProtocol.html).

## Backups e recuperação

`python3 scripts/backup.py` gera uma cópia consistente PostgreSQL em formato custom, com `manifest.json` e SHA-256, numa pasta 0700 com ficheiros 0600. `MUVI_BACKUP_DIR`, `MUVI_BACKUP_POSTGRES_CONTAINER`, `MUVI_BACKUP_DB` e `MUVI_BACKUP_DB_USER` seleccionam destino e base. Falhas conservam uma pasta `.partial`, que a recuperação rejeita. A cópia padrão inclui **apenas a base da aplicação**. Não inclui ficheiros, identidades ou segredos e deve ser complementada antes de um lançamento. As credenciais não são escritas nos logs nem no manifesto.

Para um conjunto integral local, agende uma janela de manutenção, pare API/web, MinIO e todos os nós Keycloak, mantendo PostgreSQL activo. Defina `MUVI_BACKUP_MAINTENANCE=true` e execute `python3 scripts/backup.py --scope full`. O script verifica os serviços locais e contentores configurados; em instalações distribuídas é também responsabilidade do operador confirmar a ausência de outros nós/escritas. Inclui os volumes de ficheiros e de dados Keycloak e regista as respectivas imagens. Não inicia/paralisa serviços por si. A cópia de Keycloak H2 tem de ser restaurada com a imagem compatível; em produção com PostgreSQL faça também backup consistente da base de identidade (execute o script com `MUVI_BACKUP_DB=keycloak` e `MUVI_BACKUP_POSTGRES_CONTAINER` do servidor de identidade).

Teste de recuperação, sempre numa base nova:

```sh
python3 scripts/restore-check.py /caminho/do/backup --database muvi_restore_validacao --drop-after-check
```

O script valida hashes e percursos dos arquivos, recusa nomes fora de `muvi_restore_*`, nunca substitui uma base existente, restaura numa transacção e verifica tabelas essenciais e equilíbrio do journal. Só remove a sua base isolada após sucesso quando `--drop-after-check` foi pedido; em falha preserva-a para diagnóstico. A base original não é alterada. A recuperação dos volumes de ficheiros/identidade deve ser ensaiada em **volumes novos e vazios**, com as imagens registadas, antes de apontar uma aplicação isolada para eles; não extraia arquivos sobre volumes activos. Valide login, fotografias, permissões e referências dos pedidos antes de qualquer troca operacional.

Preserve `.env` e `MUVI_NOTIFICATION_SECRET_KEY` separadamente num cofre; os scripts não copiam segredos. Copie backups para armazenamento cifrado fora do host e defina retenção e frequência no agendador de infra-estrutura. Nenhum agendamento ou envio para armazenamento externo foi activado nesta implementação. Não apague cópias antigas até verificar uma recuperação recente.

O modo `--scope full` copia PostgreSQL, ficheiros e dados Keycloak. Inclua MongoDB e RabbitMQ nas cópias da infra-estrutura de comunicações. O PostgreSQL recupera o histórico apresentado pela API, mas restaurá-lo sozinho não volta a executar tarefas de arquivo concluídas. Preserve a base do MongoDB com `messages` e `email_receipts`, e o estado do broker com os emails pendentes e a fila de falhas.

## Monitorização privada

Active `observability` juntamente com o perfil da instalação. `MUVI_METRICS_ENABLED=true`, `MUVI_METRICS_TOKEN` (pelo menos 32 caracteres) e `MUVI_MANAGEMENT_PORT=9091` disponibilizam Prometheus na porta de gestão. O endereço padrão de gestão é loopback; em contentores, `MUVI_MANAGEMENT_ADDRESS=0.0.0.0` permite acesso apenas na rede interna, sem publicar a porta no host/proxy. O endpoint exige o token dedicado, independente do JWT dos utilizadores.

Métricas de negócio sem dados pessoais: `muvi_payments_pending`, `muvi_payments_pending_age` (segundos), `muvi_outbox_pending` e `muvi_outbox_failed`. As regras em `infra/monitoring/alerts.yaml` cobrem indisponibilidade, pagamentos incertos, falhas e acumulação de tarefas. `compose.monitoring.yaml` fornece um Prometheus opcional; configure `MUVI_PROMETHEUS_IMAGE` com versão fixa e `MUVI_METRICS_TOKEN_FILE` apontando para um ficheiro privado com o mesmo token (sem newline adicional). Valide com `docker compose -f compose.yaml -f compose.monitoring.yaml --profile app --profile monitoring config --quiet`. Não inclui envio de alertas a terceiros; seleccione/configure o receptor de Alertmanager quando houver serviço definido.

## Modelo de produção

`compose.production.yaml` é uma configuração independente para um **novo host/projecto**, com imagens fixadas por variáveis, PostgreSQL separado para Keycloak, armazenamento privado e HTTPS por Caddy em `MUVI_APP_DOMAIN` e `MUVI_AUTH_DOMAIN`. Não importa o realm local nem contas demo. Não aplique sobre os volumes locais e não use o `.env.example` de desenvolvimento como credencial de produção. Crie um `.env.production` privado, use um nome de projecto distinto e valide sem iniciar:

Para criar o realm, os papéis, os clientes e o SMTP do Keycloak de produção sem importar o realm local, use o Terraform em `infra/terraform/keycloak`; o procedimento está em [keycloak-producao.md](keycloak-producao.md).

```sh
docker compose --env-file .env.production -f compose.production.yaml config --quiet
```

Preencha todas as variáveis de imagem, domínios e credenciais exigidas; deixe pagamentos em `unconfigured` e email/SMS desligados até homologação. DNS/portas 80 e 443 são necessários para certificados. Provisione o realm `muvi`, clientes web/API, callbacks HTTPS, audience e papéis sem contas demo, configure o tema e a conta limitada de inscrição de vendedores. A API e MinIO não têm portas públicas. Valide primeiro em staging, incluindo criação de conta, compra, disputas, recuperação de credenciais e recuperação de backups. Ainda não existe domínio/fornecedor do utilizador e não foi feita publicação, nem emissão de certificados.

Referências operacionais: [pg_dump e recuperação PostgreSQL](https://www.postgresql.org/docs/17/backup.html), [consistência de exportações Keycloak](https://www.keycloak.org/server/importExport), [reintentos idempotentes](https://stripe.com/blog/idempotency) (princípio do contrato; não indica integração com Stripe).

Configuração do proxy e das métricas: [variáveis no Caddyfile](https://caddyserver.com/docs/caddyfile/concepts), [autenticação de scrape Prometheus](https://prometheus.io/docs/prometheus/latest/configuration/configuration/).

A confirmação assíncrona é apresentada no pedido e actualizada periodicamente enquanto houver cobrança, transferência ou reembolso pendente. O botão de cobrança externa só aparece quando o adapter está disponível e a sessão não é de simulação.
