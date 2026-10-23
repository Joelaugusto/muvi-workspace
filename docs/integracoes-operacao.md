# Integrações e operação

## Email e SMS

Os serviços estão desligados por omissão. A API lê variáveis do processo: os exemplos do `.env` da raiz são encaminhados pelo Compose; se usar o serviço systemd local, acrescente as mesmas variáveis ao ambiente desse serviço antes de reiniciar. Não coloque segredos em `NEXT_PUBLIC_*` nem no Git.

Configure `MUVI_NOTIFICATION_SECRET_KEY` com 32 bytes aleatórios em Base64 (`openssl rand -base64 32`), guarde-a num cofre e preserve-a nas cópias de segurança. Não rode a chave sem um plano para substituir os desafios pendentes. A aplicação recusa activar canais sem esta chave.

- Email: `MUVI_EMAIL_ENABLED`, `MUVI_SMTP_HOST`, `MUVI_SMTP_PORT`, `MUVI_SMTP_USERNAME`, `MUVI_SMTP_PASSWORD`, `MUVI_SMTP_AUTH`, `MUVI_SMTP_STARTTLS`, `MUVI_SMTP_SSL`, `MUVI_EMAIL_FROM`.
- SMS: `MUVI_SMS_ENABLED`, `MUVI_SMS_GATEWAY_URL` e `MUVI_SMS_GATEWAY_TOKEN`. O gateway é um contrato configurável a adaptar ao fornecedor que vier a ser escolhido.
- `MUVI_INTEGRATIONS_ALLOW_HTTP=true` permite HTTP e SMTP sem TLS apenas nos perfis local/test para servidores de captura. Em produção use HTTPS/TLS.

Contrato SMS: `POST` no URL configurado, `Authorization: Bearer <token>`, `Idempotency-Key: <UUID estável>`, JSON `{ "id": "UUID", "to": "+258…", "message": "texto" }`. O gateway deve deduplicar pelo ID e responder 200, 202 ou 204 após aceitação durável. Redireccionamentos não são seguidos. Timeout ou erro provoca reintento durável, com mensagem de erro sanitizada. O fornecedor deve suportar esse contrato directamente ou através de uma ponte própria.

O utilizador confirma cada contacto em Conta → Notificações e activa avisos explicitamente. Cinco códigos errados bloqueiam o desafio; cada código expira em dez minutos. Há um intervalo mínimo de um minuto entre desafios. O aviso externo informa apenas que existe uma actualização; os detalhes permanecem na aplicação. O contacto do perfil não é automaticamente subscrito. Uma alteração de contacto desactiva avisos até nova confirmação. Trabalhos pendentes verificam novamente preferência, contacto e participação antes da entrega.

A outbox guarda referências, sem códigos nem contactos. O envio SMTP usa Message-ID estável e pode duplicar se a confirmação de aceitação se perder; não há garantia de entrega exactamente uma vez. Avisos internos permanecem disponíveis mesmo se o transporte externo falhar. A gestão pode consultar/repetir trabalhos falhados com motivo, sem obter os códigos.

## Recuperação de palavra-passe

É gerida pelo Keycloak, sem guardar palavras-passe na aplicação. Depois de preparar SMTP, configure `MUVI_KEYCLOAK_RESET_PASSWORD=true` e execute `python3 scripts/configure-keycloak-email.py` no servidor. O script lê `.env` e variáveis de ambiente, usa a credencial administrativa existente e actualiza somente SMTP e a opção de recuperação no realm. `MUVI_KEYCLOAK_ADMIN_URL` e `MUVI_SELLER_REALM` seleccionam a instância/realm. Não alarga a conta de serviço de inscrição de vendedores. Verifique entrega com uma conta de teste antes de disponibilizar recuperação. Não foi aplicado ao realm local porque ainda não existe fornecedor configurado.

Referências: [SMTP no Spring Boot](https://docs.spring.io/spring-boot/reference/io/email.html), [administração e email no Keycloak](https://www.keycloak.org/docs/latest/server_admin/index.html).
