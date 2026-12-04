# Entrada com Google

A conta Google entra no Muvi através do Keycloak (identity brokering). A aplicação continua a usar apenas o cliente `muvi-web` com Authorization Code + PKCE, cookies HttpOnly e o BFF; a API continua a validar tokens do realm `muvi` com audience `muvi-api`. Nenhum código da API muda: um utilizador Google é um utilizador Keycloak como os outros.

## Comportamento

O Google é a **forma principal de entrar**: aparece sempre primeiro e com mais destaque; email e palavra-passe ficam como alternativa.

- **Página do Keycloak (entrada e registo)**: com o fornecedor `google` configurado, o `template.ftl` do tema Muvi mostra «Continuar com Google» antes do formulário, seguido de «ou entre com o seu email» (ou «ou registe-se com o seu email» no registo). O botão de envio do formulário passa a secundário. O bloco `socialProviders` herdado deixa de ser mostrado nessas páginas para não duplicar o botão.
- **Cabeçalho da app** (visitantes, com `GOOGLE_LOGIN_ENABLED=true`): «Entrar com Google» substitui «Criar conta» como acção principal, porque o primeiro acesso cria a conta; «Entrar» continua a abrir a página do Keycloak. Em ecrãs estreitos fica só o «G» (nome acessível «Entrar com Google») ao lado de «Entrar».
- **Ecrã de entrada obrigatória e cartão da conta**: «Continuar com Google» em primeiro, depois «ou» e «Entrar ou criar conta com email» como botão secundário.
- **Cores**: os botões Google usam as variantes permitidas pela marca Google: escuro (`#131314`) no tema claro e branco no tema escuro, com o «G» original. Não mudar para as cores da Muvi.
- **Atalho directo**: os botões da app abrem `/api/auth/login?provider=google`; o BFF acrescenta `kc_idp_hint=google` e o Keycloak segue directamente para o Google. O regresso à página de origem (state PKCE + `muvi_login_return`) é o mesmo do login normal.
- **Lista fechada**: o BFF só aceita fornecedores activados (`lib/identity-providers.ts`). Valores desconhecidos ou desligados abrem o login normal, sem erro.
- **Contas novas**: o primeiro login cria a conta Keycloak com o email Google como utilizador (`registrationEmailAsUsername`), nome e apelido do perfil Google e o papel por omissão `comprador`. `vendedor` continua a exigir pedido e decisão de outro gestor; `gestor` nunca é atribuído.
- **Email confiável**: `trustEmail=true`, porque o Google verifica o email. A conta nova fica com email verificado e não recebe o email de confirmação do realm; os avisos que usam o email verificado do Keycloak funcionam logo.
- **Conta Muvi existente com o mesmo email**: o fluxo `first broker login` pede para ligar as contas e exige prova de controlo da conta existente: a ligação enviada para o email dessa conta ou a palavra-passe. No Keycloak 26.7.4 `trustEmail` não salta este passo, por isso uma conta criada por terceiros com o email de outra pessoa não fica automaticamente ligada. Depois da ligação a pessoa pode entrar pelos dois métodos.
- **Sessão e logout**: tokens e renovação são os do Keycloak; `/api/auth/logout` termina a sessão Muvi, não a sessão Google do navegador. Não guardamos tokens do Google (`storeToken=false`).
- **Domínio restrito (opcional)**: `MUVI_GOOGLE_HOSTED_DOMAIN` (script) ou `google_hosted_domain` (Terraform) limita a entrada a um Google Workspace.

## Criar o cliente OAuth no Google Cloud

1. Na [Google Cloud Console](https://console.cloud.google.com/apis/credentials), escolha ou crie o projecto Muvi.
2. Configure o ecrã de consentimento OAuth (*Google Auth Platform → Branding*): nome «Muvi», logótipo, email de apoio, domínio da app e ligações de privacidade/termos. Scopes: `openid`, `email` e `profile` (não exigem verificação da Google).
3. Em *Clients → Create client*, escolha **Web application**.
4. Em **Authorized redirect URIs** registe o endpoint do broker de cada Keycloak:
   - local: `http://localhost:8081/realms/muvi/broker/google/endpoint`
   - produção/staging: `https://MUVI_AUTH_DOMAIN/realms/muvi/broker/google/endpoint` (o Terraform devolve-o em `google_redirect_uri`)
   **Authorized JavaScript origins** não são necessárias.
5. Guarde o *Client ID* (`….apps.googleusercontent.com`) e o *Client secret*. Não os coloque no Git.
6. Em modo *Testing* só entram as contas indicadas em *Test users*; publique a app (*In production*) antes de abrir ao público.

## Activar localmente

Num realm existente (as contas são preservadas):

```sh
# .env local (fora do Git)
MUVI_GOOGLE_CLIENT_ID=….apps.googleusercontent.com
MUVI_GOOGLE_CLIENT_SECRET=…
MUVI_GOOGLE_LOGIN_ENABLED=true

python3 scripts/configure-keycloak-google.py
```

O script cria ou actualiza o fornecedor `google` e é seguro repeti-lo. Usa `MUVI_KEYCLOAK_ADMIN_URL` (por omissão `http://localhost:8081`, HTTPS obrigatório fora de localhost) e `MUVI_KEYCLOAK_REALM`, como os outros scripts. Para desligar sem apagar as contas ligadas: `python3 scripts/configure-keycloak-google.py --disable` e `GOOGLE_LOGIN_ENABLED=false` no `muvi`.

Com o Compose, `MUVI_GOOGLE_LOGIN_ENABLED` chega à app como `GOOGLE_LOGIN_ENABLED`. Fora do Compose, defina `GOOGLE_LOGIN_ENABLED=true` em `muvi/.env.local` e reinicie o Next.js. O realm versionado (`infra/keycloak/muvi-realm.json`) não inclui o fornecedor, porque exigiria credenciais.

## Produção

Com o Terraform de `infra/terraform/keycloak` (ver [Keycloak em produção](keycloak-producao.md)):

```sh
# terraform.tfvars
google_client_id = "….apps.googleusercontent.com"
# google_hosted_domain = "exemplo.com"

export TF_VAR_google_client_secret='…'
terraform plan -out=muvi.plan && terraform apply muvi.plan
terraform output google_redirect_uri   # registar no cliente OAuth do Google
```

Depois, `MUVI_GOOGLE_LOGIN_ENABLED=true` em `.env.production` e reinicie a web. `google_client_id` vazio (por omissão) não cria o fornecedor. Para rodar o segredo, gere um novo no Google Cloud, actualize `TF_VAR_google_client_secret` e aplique; só depois apague o antigo.

## Verificação

- `/api/auth/login?provider=google` redirecciona para o Keycloak com `kc_idp_hint=google`, e o Keycloak para `accounts.google.com` com `scope=openid profile email` e o `redirect_uri` do broker.
- Uma conta Google nova regressa à página de origem com sessão, papel `comprador` e email verificado em `/api/accounts/me`.
- Uma conta Google com o email de uma conta Muvi existente vê «Ligar conta» e só entra depois de confirmar pelo email ou pela palavra-passe.
- `provider=` com outro valor ou com `GOOGLE_LOGIN_ENABLED=false` abre o login normal.
