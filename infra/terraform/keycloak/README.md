# Keycloak em produção com Terraform

Guia completo de implementação: [docs/keycloak-producao.md](../../../docs/keycloak-producao.md).

Cria o realm `muvi` (tema, sete idiomas, registo com email, SMTP, recuperação de conta, protecção contra força bruta), os papéis `comprador`/`vendedor`/`gestor`/`operator`, o cliente público `muvi-web` (PKCE S256, audience `muvi-api`) e a conta de serviço `muvi-seller-onboarding`. Não cria utilizadores nem contas demo e não usa o `sslRequired: none` do realm local.

## Procedimento

1. Suba o Keycloak com `compose.production.yaml` (imagem com o provider de email e tema `muvi` montado) e confirme `https://MUVI_AUTH_DOMAIN`.
2. Preencha as variáveis:
   ```bash
   cd infra/terraform/keycloak
   cp terraform.tfvars.example terraform.tfvars   # ignorado pelo Git
   export TF_VAR_admin_password='<KEYCLOAK_ADMIN_PASSWORD>'
   export TF_VAR_smtp_password='<MUVI_KEYCLOAK_SMTP_PASSWORD>'
   ```
3. Aplique:
   ```bash
   terraform init
   terraform plan
   terraform apply
   ```
4. Copie para o `.env.production` os valores que a API usa (o segredo nunca vai para o Git):
   ```bash
   terraform output -raw issuer                # KEYCLOAK_ISSUER
   terraform output seller_client_id           # MUVI_SELLER_CLIENT_ID
   terraform output -raw seller_client_secret  # MUVI_SELLER_CLIENT_SECRET
   terraform output seller_role_id             # MUVI_SELLER_ROLE_ID
   ```
5. Crie o primeiro gestor na consola Keycloak e atribua-lhe o papel `gestor` (nunca é atribuído por omissão).

## Notas

- O provider `keycloak/keycloak` não gere as permissões de administração finas; `scripts/configure-seller-permissions.py` aplica-as (só `map-roles` do papel `vendedor`, sem `manage-users`). Precisa de `python3` e acesso ao Keycloak. Desactive com `apply_seller_permissions=false` e execute o script manualmente.
- O estado Terraform contém o segredo do cliente: use um backend privado e cifrado (por exemplo S3 com cifragem/bloqueio) e nunca versione `*.tfstate`.
- Para administrar sem a conta `admin`, crie um cliente de serviço e use `admin_client_id`/`admin_client_secret`.
- Num Keycloak já existente use `terraform import` (por exemplo `terraform import keycloak_realm.muvi muvi`) antes do primeiro `apply`, ou será recusado por já existir.
- O realm local (`infra/keycloak/muvi-realm.json`) e os scripts `configure-keycloak-*.py` continuam a servir só o desenvolvimento.
