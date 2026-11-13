# Comunicações Muvi

O serviço Go guarda mensagens de conversas sobre ofertas e de pedidos no MongoDB e entrega emails por SMTP. As portas da aplicação estão em `internal/application`, os modelos em `internal/domain` e os adaptadores em `internal/adapter`.

## Ambiente local

A partir da raiz do workspace, execute:

```sh
docker compose --profile app up -d --build
python3 scripts/configure-keycloak-email.py
```

O script aplica SMTP e verificação de email a um realm existente. Uma nova importação aplica as definições do realm automaticamente. Abra [MailHog](http://localhost:8025) para ler os emails de teste. O MongoDB e o RabbitMQ ficam na rede do Compose. O SMTP que recebe emails do Keycloak só está disponível nessa rede. O HTTP interno exige o token em `MUVI_CHAT_RELAY_TOKEN`.

Para executar apenas as comunicações ao lado da API e do frontend locais, use `docker compose --profile app up -d --build chat`. Configure `MUVI_CHAT_RELAY_URL=http://127.0.0.1:8091` e o mesmo token no ambiente da API e do frontend. O Keycloak do Compose usa `chat:2525` e as credenciais privadas `MUVI_KEYCLOAK_SMTP_*`.

Se o volume RabbitMQ foi criado antes de o Compose fixar o nome do nó, copie o hostname do contentor existente para `MUVI_LOCAL_RABBITMQ_HOSTNAME` antes de o recriar. Consulte-o com `docker inspect --format '{{.Config.Hostname}}' muvi-local-rabbitmq-1`. O RabbitMQ associa os dados das filas quorum ao nome do nó. [Backup e recuperação do RabbitMQ](https://www.rabbitmq.com/docs/backup).

O registo envia sempre a confirmação de identidade. Avisos comerciais por email usam um contacto confirmado em **Conta → Notificações** e exigem consentimento. Para os activar no perfil local, defina `MUVI_EMAIL_ENABLED=true`, `MUVI_EMAIL_FROM` e uma chave de 32 bytes em Base64 em `MUVI_NOTIFICATION_SECRET_KEY`. Os restantes canais mantêm as definições existentes.

## Persistência e entrega

- A API grava a mensagem e a referência da outbox na mesma transacção. O worker envia a mensagem e os metadados para o chat. A migração V67 enfileira também as mensagens anteriores. Os anexos continuam no armazenamento privado e o MongoDB guarda apenas as referências.
- A API continua a autorizar e consultar o histórico transaccional em PostgreSQL. O MongoDB é o arquivo assíncrono do serviço de comunicações. O identificador é único e um reenvio igual não cria outra cópia. Depois de gravar uma mensagem de conversa, o serviço sinaliza a actualização aos participantes via SSE.
- O Keycloak cria o link de confirmação e envia o email original por SMTP autenticado. O chat publica-o numa fila durável do RabbitMQ e só confirma a recepção após confirmação do broker. A API usa o mesmo mecanismo para emails de verificação de contacto e avisos comerciais.
- O consumidor confirma a entrega ao broker após aceitação SMTP e grava um recibo sem destinatário ou conteúdo no MongoDB. Os recibos expiram em 30 dias. Reentregas com recibo são ignoradas. Uma interrupção entre a aceitação pelo servidor SMTP e a gravação do recibo pode resultar num email duplicado.
- O RabbitMQ limita as tentativas e encaminha falhas para `<fila>.failed`. A fila contém dados privados, incluindo links de verificação. Restrinja acesso ao broker e defina a política de retenção da fila de falhas antes da implantação.
- A API processa arquivo, verificações de contacto e avisos externos numa tarefa agendada independente das operações comerciais. Os códigos de confirmação de contacto levam a data de expiração até ao consumidor de email.

## Produção

Use `infra/production/env.example` com uma base MongoDB privada, RabbitMQ com AMQPS e SMTP com STARTTLS ou TLS. Mantenha a entrada SMTP do chat numa rede privada com autenticação. No realm existente, configure o SMTP para `chat:2525` e active a verificação de email com o script. Para administração remota, configure `MUVI_KEYCLOAK_ADMIN_URL` em HTTPS e use uma credencial administrativa ou `MUVI_KEYCLOAK_ADMIN_TOKEN`.

Actualize o chat antes da API ao publicar a versão que envia `expiresAt` nos emails de confirmação de contacto. O consumidor aceita também trabalhos já enfileirados sem esse campo. Consulte o [âmbito dos backups](../docs/integracoes-operacao.md#backups-e-recuperação).

## Testes

```sh
cd muvi-chat
go test ./...
go vet ./...
```
