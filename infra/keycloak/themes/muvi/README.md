# Tema Muvi para o Keycloak

Tema de autenticação baseado no Keycloak **26.7.4**, com os logótipos originais e a paleta da aplicação. Abrange login, registo, recuperação de acesso, erros e os restantes passos que usam o layout de autenticação.

Os formulários, acções, validações, acessibilidade e scripts de autenticação são herdados do tema `keycloak`. Apenas `login/template.ftl` altera a estrutura visual comum, partindo do template `theme/base/login/template.ftl` incluído no JAR 26.7.4. Compare este ficheiro com o template da nova versão antes de actualizar o Keycloak. Não copie os formulários para este tema.

Os recursos são locais: `full-logo.png` e `symbol.png` vêm de `muvi/public/brand/`; o favicon vem de `muvi/app/favicon.ico`. Não há fontes, bibliotecas ou imagens carregadas de terceiros. `muvi.css` mantém os tokens de `muvi/app/globals.css`. Mantenha as cópias da marca sincronizadas quando substituir os originais.

## Aplicar localmente

O Compose monta esta pasta como `/opt/keycloak/themes/muvi`, apenas para leitura. `MUVI_APP_ORIGIN` em `.env` determina o endereço dos links “Voltar ao mercado” e do logótipo; use a mesma origem pública da aplicação. O exemplo usa `http://localhost:3000`; o proxy local usa `http://localhost:8088`.

```sh
docker compose up -d --no-deps keycloak
# Aguarde até o Keycloak responder em localhost:8081.
python3 scripts/configure-keycloak-theme.py
```

Execute os comandos na raiz do workspace. O script usa as credenciais administrativas locais de `.env` sem as imprimir. Actualiza apenas o tema e a configuração de idiomas do realm `muvi`, preservando contas, clientes, permissões, callbacks e configurações de recuperação. É seguro voltar a executá-lo. Instalações novas recebem o tema e o idioma através de `infra/keycloak/muvi-realm.json`; a importação não substitui um realm existente.

O Compose é para desenvolvimento e desactiva a cache de temas para permitir alterações imediatas. Em produção, empacote o tema com a versão do Keycloak, mantenha os ficheiros sem permissão de escrita para a aplicação e active a cache de temas. A pasta `email` contém os modelos HTML e de texto simples da recuperação de conta e as traduções dos idiomas do Muvi. O script `scripts/configure-keycloak-email.py` activa o tema de email e configura o SMTP num realm existente.

## Verificação

```sh
cd muvi
PLAYWRIGHT_BASE_URL=http://localhost:8088 PLAYWRIGHT_CHROMIUM_PATH=/usr/bin/google-chrome pnpm test:e2e tests/e2e/auth-theme.spec.ts
```

O teste do tema valida login, registo, recuperação e apresentação em desktop e telemóvel. Para o percurso de envio, execute também `tests/e2e/account-recovery.spec.ts` com `PLAYWRIGHT_KEYCLOAK_ADMIN_PASSWORD` e, se necessário, `PLAYWRIGHT_KEYCLOAK_ADMIN_USERNAME`, `PLAYWRIGHT_KEYCLOAK_ISSUER` e `PLAYWRIGHT_MAILHOG_URL`. Use serviços locais de teste. O cenário cria uma conta descartável, lê o email no MailHog e remove a conta e o email ao terminar.

[Documentação oficial de temas](https://www.keycloak.org/ui-customization/themes).
