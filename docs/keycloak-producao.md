# Implementação do Keycloak em produção

Guia para publicar o Keycloak do Muvi num novo host com o Terraform de `infra/terraform/keycloak`. Não importa o realm local nem contas demo, e mantém `muvi/` e `muvi-api/` como repositórios independentes.

> Estado: o Terraform foi escrito mas **ainda não foi validado** (`terraform validate`/`plan` não correram). Valide num ambiente de ensaio antes de produção e registe aqui a data e o resultado.

## O que o Terraform gere

| Recurso | Detalhe |
|---|---|
| Realm `muvi` | Tema `muvi` (login e email), sete idiomas com `pt` por omissão, registo com email como utilizador, verificação de email, recuperação de palavra-passe, SMTP com respostas para o apoio, `ssl_required=external`, bloqueio temporário por falhas de login |
| Papéis | `comprador` (por omissão), `vendedor`, `gestor`, `operator` (compatibilidade). `gestor` nunca é por omissão |
| Cliente `muvi-web` | Público, authorization code + PKCE S256, sem fluxos directos, mapper de audience `muvi-api`; redirect `https://MUVI_APP_DOMAIN/api/auth/callback` |
| Cliente `muvi-seller-onboarding` | Conta de serviço confidencial, sem papéis de administração; só mapeia o papel `vendedor` (script `scripts/configure-seller-permissions.py`) |
| Fornecedor `google` (opcional) | Só com `google_client_id`; segredo por `TF_VAR_google_client_secret`; email confiável e ligação a contas existentes com verificação. Ver [entrada com Google](login-google.md) |

Fora do âmbito: utilizadores, PostgreSQL do Keycloak, imagem/tema/provider de email e proxy HTTPS (ficam no `compose.production.yaml`).

## Pré-requisitos

1. Terraform ≥ 1.6 (ou OpenTofu), `python3` e acesso HTTPS ao Keycloak a partir de quem executa.
2. Stack de produção em cima: `compose.production.yaml` com `.env.production` preenchido a partir de `infra/production/env.example`; imagem Keycloak construída de `infra/keycloak/Dockerfile` e fixada em `MUVI_KEYCLOAK_IMAGE`; tema montado; `https://MUVI_AUTH_DOMAIN` a responder (Caddy).
3. Credenciais SMTP do bridge de email (`MUVI_KEYCLOAK_SMTP_PASSWORD`, mínimo 16 caracteres) e administrador inicial (`KEYCLOAK_ADMIN_*`).
4. Um backend de estado privado e cifrado (o estado guarda o segredo do cliente de onboarding).

## Passo a passo

1. **Estado remoto.** Configure o backend (por exemplo S3 com cifragem e bloqueio) num ficheiro local não versionado `backend.tf`, ou use `-backend-config`.
2. **Variáveis.**
   ```bash
   cd infra/terraform/keycloak
   cp terraform.tfvars.example terraform.tfvars
   export TF_VAR_admin_password='<KEYCLOAK_ADMIN_PASSWORD>'
   export TF_VAR_smtp_password='<MUVI_KEYCLOAK_SMTP_PASSWORD>'
   ```
   Preencha `keycloak_url`, `app_origin` e os dados SMTP. Use `extra_app_origins` só para staging.
3. **Validar.**
   ```bash
   terraform init
   terraform validate
   terraform plan -out=muvi.plan
   ```
   Reveja o plano: deve criar o realm, quatro papéis, dois clientes, mapper, escopos e a execução do script.
4. **Aplicar.**
   ```bash
   terraform apply muvi.plan
   ```
5. **Transferir os valores para a API.** Coloque no `.env.production` (nunca no Git):
   ```bash
   terraform output -raw issuer                # KEYCLOAK_ISSUER (API e web)
   terraform output seller_client_id           # MUVI_SELLER_CLIENT_ID
   terraform output -raw seller_client_secret  # MUVI_SELLER_CLIENT_SECRET
   terraform output seller_role_id             # MUVI_SELLER_ROLE_ID
   ```
   Defina `MUVI_SELLER_KEYCLOAK_URL` para o URL interno usado pela API (`http://keycloak:8080` no Compose) e reinicie a API e a web.
6. **Primeiro gestor.** Registe uma conta, verifique o email e atribua-lhe o papel `gestor` na consola Keycloak. Este é o único passo manual de contas.

## Verificação

- `https://MUVI_AUTH_DOMAIN/realms/muvi/.well-known/openid-configuration` devolve o issuer esperado.
- O login mostra o tema Muvi nos sete idiomas; o registo envia o email de confirmação; «Esqueceu-se da palavra-passe?» envia a ligação de recuperação.
- Um token do `muvi-web` contém `aud: muvi-api` e o papel `comprador`; o pedido a `/api/**` é aceite.
- Aprovar um pedido de vendedor em **Operações → Pedidos de vendedor** atribui `vendedor` sem erro (valida o cliente de onboarding).
- `terraform plan` seguinte não mostra alterações.

## Operação e recuperação

- **Alterações:** edite variáveis/ficheiros e repita `plan`/`apply`. Alterações manuais na consola aparecem como deriva no `plan`.
- **Segredo de onboarding:** para rodar, `terraform apply -replace=keycloak_openid_client.seller_onboarding`, actualize o `.env.production` e reinicie a API.
- **Realm já existente:** `terraform import keycloak_realm.muvi muvi` (e os clientes/papéis) antes do primeiro `apply`.
- **Sem execução do script:** `apply_seller_permissions=false`; execute depois o script com as variáveis `KEYCLOAK_URL`, `KEYCLOAK_ADMIN_*` e `SELLER_ONBOARDING_ID`.
- **Backups:** o Terraform recria configuração, não utilizadores. Mantenha o backup da base PostgreSQL do Keycloak (`scripts/backup.py`, ver [integrações e operação](integracoes-operacao.md)).
- **Reversão:** `terraform destroy` apaga o realm e todos os utilizadores. Nunca o execute em produção sem backup restaurado e testado.

## Segurança

- HTTPS obrigatório (validado nas variáveis); `ssl_required` nunca `none` fora do local.
- Segredos só por `TF_VAR_*`/variáveis de ambiente; `*.tfvars`, `*.tfstate` e `.terraform/` estão ignorados.
- Prefira um cliente de serviço dedicado (`admin_client_id`/`admin_client_secret`) à conta `admin`, e troque a palavra-passe inicial depois do primeiro `apply`.
- O cliente de onboarding nunca recebe `manage-users` nem `realm-admin`.
