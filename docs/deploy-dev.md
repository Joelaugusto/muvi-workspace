# Deploy do Muvi em desenvolvimento

Em `/opt/apps/dev/muvi`, o Compose publica a aplicação e o Keycloak pelo Traefik partilhado. O chat, o armazenamento, o antivírus e o OSRM só aceitam ligações internas. A publicação da API é opcional. O PostgreSQL `postgres-dev` aloja as bases `muvi_dev` e `muvi_keycloak_dev`, cada uma com o seu utilizador. O RabbitMQ partilhado aloja o vhost `muvi-dev`. O Keycloak do Muvi carrega o tema e o módulo de email próprios.

## Primeira publicação

Copie as fontes de `muvi`, `muvi-api`, `muvi-chat`, `infra/keycloak` e `infra/monitoring`, assim como os scripts e o Compose. Exclua ficheiros de ambiente, dependências, builds e dados locais.

```sh
cd /opt/apps/dev/muvi
python3 scripts/provision-dev.py \
  --app-domain muvi.84-12-112-51.sslip.io \
  --auth-domain muvi-auth.84-12-112-51.sslip.io
docker compose --env-file .env.dev -f compose.dev.yaml config --quiet
docker compose --env-file .env.dev -f compose.dev.yaml build
python3 scripts/prepare-osrm.py
docker compose --env-file .env.dev -f compose.dev.yaml up -d --no-build
```

Assim que a autenticação responder em HTTPS, aplique as permissões de activação de vendedores e recarregue a API.

```sh
python3 scripts/provision-dev.py --identity
docker compose --env-file .env.dev -f compose.dev.yaml up -d --no-build muvi-api
```

`compose.yml` e `.env` apontam para `compose.dev.yaml` e `.env.dev` no servidor. A partir da pasta do projecto, `docker compose ps` mostra o estado dos serviços.

`.env.dev` tem as credenciais do ambiente, incluindo a palavra-passe inicial do administrador `muvi-admin` do Keycloak. O primeiro gestor é configurado no realm `muvi` após o registo e a verificação de email. Para actualizar a aplicação, transfira a nova versão das fontes e repita a construção e o arranque. As bases, os volumes e o realm existente persistem.

## Tema e línguas do login

O login usa o tema `muvi` em português, inglês, francês, árabe, hindi, turco e chinês simplificado. O Keycloak corre com outro utilizador: se não conseguir ler `infra/keycloak/themes`, mostra o tema genérico sem avisar. `provision-dev.py` dá essa permissão de leitura. Depois de copiar uma versão nova do tema, repita-a e recrie o serviço, porque os temas ficam em cache.

```sh
chmod -R u=rwX,go=rX infra/keycloak/themes
docker compose up -d --no-build --no-deps --force-recreate muvi-auth
```

## API HTTPS para um frontend externo

Defina `MUVI_API_DOMAIN` em `.env.dev` com um domínio próprio que aponte para o Traefik. Instale `compose.dev.api.yaml` junto do ficheiro base e ligue-o como `compose.override.yaml` para que `docker compose` o use por omissão.

```sh
ln -s compose.dev.api.yaml compose.override.yaml
docker compose config --quiet
docker compose up -d --no-deps muvi-api
```

O Traefik encaminha apenas `/api/`. Use `https://<MUVI_API_DOMAIN>` como `API_URL` no servidor do frontend e `https://<MUVI_AUTH_DOMAIN>/realms/muvi` como `KEYCLOAK_ISSUER`. Para activar o login no novo domínio, registe o URL exacto de `/api/auth/callback` e a origem do frontend no cliente `muvi-web` do Keycloak.

## Email de teste

O chat entrega mensagens e emails de verificação e recuperação ao Mailpit do servidor. Abra um túnel SSH até à porta de loopback `18025` e aceda a [localhost:18025](http://localhost:18025). Use contas e endereços de teste. Pagamentos e SMS externos ficam desligados neste ambiente.

O Prometheus também só está disponível por túnel SSH, na porta de loopback `19090`.
