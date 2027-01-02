# Tema Muvi para o Keycloak

Tema de autenticação baseado no Keycloak **26.7.4**, com os logótipos originais e a paleta da aplicação. Abrange login, registo, recuperação de acesso, erros e os restantes passos que usam o layout de autenticação.

Os formulários, acções, validações, acessibilidade e scripts de autenticação são herdados do tema `keycloak`. Apenas `login/template.ftl` altera a estrutura visual comum, partindo do template `theme/base/login/template.ftl` incluído no JAR 26.7.4. Compare este ficheiro com o template da nova versão antes de actualizar o Keycloak. Não copie os formulários para este tema.

Nas páginas de entrada e registo, `template.ftl` mostra os fornecedores externos (Google) antes do formulário, como entrada principal, e deixa de mostrar o bloco `socialProviders` herdado. As restantes páginas mantêm o bloco herdado; `theme.properties` troca o ícone FontAwesome por `muvi-google-mark`, um «G» local em `muvi.css`. Ver [entrada com Google](../../../../docs/login-google.md).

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

## Email de recuperação

O modelo segue o artboard “E-mail: recuperação da palavra-passe” do canvas de design. O Keycloak não entrega ao modelo a hora de expiração, o dispositivo, o local do pedido nem a página de segurança da conta; o provider `infra/keycloak/providers/muvi-email` acrescenta esses dados apenas ao email de recuperação. A imagem do Keycloak é construída por `infra/keycloak/Dockerfile` e o provider é activado com `--spi-email-template--provider=muvi`. Em produção, publique essa imagem e use-a em `MUVI_KEYCLOAK_IMAGE`.

- Horas em `Africa/Maputo`, formatadas na língua do email. O dispositivo resume o User-Agent (navegador e sistema); o texto original não é guardado.
- O local aproximado usa uma base MaxMind GeoLite2-City local e opcional. Descarregue `GeoLite2-City.mmdb` com uma conta MaxMind e coloque-a em `var/geoip/` (fora do Git), ou indique outro caminho em `MUVI_GEOIP_DATABASE`. Sem base, ou para IPs privados, a linha “Local” é omitida. Atrás do proxy, o Keycloak precisa de `KC_PROXY_HEADERS` para ver o IP real.
- Logótipo e ícones vêm de `MUVI_APP_ORIGIN/brand/` (`full-logo.png` e `email/*.png` do repositório `muvi`), por isso a origem tem de ser pública em produção.
- Rodapé: `MUVI_SUPPORT_EMAIL`, `MUVI_LEGAL_NAME`, `MUVI_LEGAL_ADDRESS`, `MUVI_TERMS_URL` e `MUVI_PRIVACY_URL`; cada parte só aparece quando definida. Com `MUVI_SUPPORT_EMAIL`, `scripts/configure-keycloak-email.py` define também o `replyTo` do SMTP.
- A validade da ligação vem do realm (*Email action token lifespan*); o layout assume 30 minutos.

Testes unitários do provider:

```sh
docker run --rm -v "$PWD/infra/keycloak/providers/muvi-email":/src -w /src maven:3.9.11-eclipse-temurin-25 mvn -B test
```

## Línguas

Cada `login/messages/messages_*.properties` tem todos os textos do tema. O Keycloak não traz hindi, por isso `messages_hi` inclui também os ecrãs de verificação, palavra-passe, erros, saída e ligação de contas. Códigos de uso único, chaves de acesso e dispositivos, que o Muvi não activa, continuam por traduzir em hindi e aparecem em português. Use o apóstrofo tipográfico (`’`): o Keycloak apaga o simples. `python3 -m unittest tests.test_keycloak_theme` confirma que nenhum texto do tema falta ou ficou em português noutra língua.

## Verificação

```sh
cd muvi
PLAYWRIGHT_BASE_URL=http://localhost:8088 PLAYWRIGHT_CHROMIUM_PATH=/usr/bin/google-chrome pnpm test:e2e tests/e2e/auth-theme.spec.ts
```

O teste do tema valida login, registo, recuperação e apresentação em desktop e telemóvel. Para o percurso de envio, execute também `tests/e2e/account-recovery.spec.ts` com `PLAYWRIGHT_KEYCLOAK_ADMIN_PASSWORD` e, se necessário, `PLAYWRIGHT_KEYCLOAK_ADMIN_USERNAME`, `PLAYWRIGHT_KEYCLOAK_ISSUER` e `PLAYWRIGHT_MAILHOG_URL`. Use serviços locais de teste. O cenário cria uma conta descartável, lê o email no MailHog e remove a conta e o email ao terminar.

[Documentação oficial de temas](https://www.keycloak.org/ui-customization/themes).
