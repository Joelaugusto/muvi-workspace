#!/usr/bin/env python3
"""Configura a entrada com Google (identity provider) num realm Muvi existente.

Lê `.env` e variáveis de ambiente, cria ou actualiza o fornecedor `google` sem
recriar contas, clientes ou ligações já feitas. `--disable` desliga a entrada
com Google e preserva as contas ligadas.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.parse
import urllib.request

LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")


def settings():
    local = Path(__file__).resolve().parent.parent / ".env"
    values = {}
    if local.exists():
        for line in local.read_text().splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and key and not key.startswith("#"):
                values[key] = value.strip().strip("\"'")
    values.update(os.environ)
    return values


def admin_token(base, values):
    token = values.get("MUVI_KEYCLOAK_ADMIN_TOKEN")
    if token:
        return token
    password = values.get("KEYCLOAK_ADMIN_PASSWORD") or values.get("KC_BOOTSTRAP_ADMIN_PASSWORD")
    if not password:
        raise SystemExit("Configure a credencial de administração do Keycloak.")
    form = urllib.parse.urlencode({
        "client_id": "admin-cli",
        "grant_type": "password",
        "username": values.get("KEYCLOAK_ADMIN_USERNAME", "admin"),
        "password": password,
    }).encode()
    with urllib.request.urlopen(
        base + "/realms/master/protocol/openid-connect/token", data=form, timeout=15
    ) as response:
        return json.load(response)["access_token"]


def call(method, url, token, body=None):
    request = urllib.request.Request(
        url,
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        raw = response.read()
        return json.loads(raw) if raw else None


def current_provider(endpoint, token):
    try:
        return call("GET", endpoint, token)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--disable", action="store_true", help="Desliga a entrada com Google")
    args = parser.parse_args()
    values = settings()

    base = values.get("MUVI_KEYCLOAK_ADMIN_URL", "http://localhost:8081").rstrip("/")
    if not base.startswith("https://") and urllib.parse.urlsplit(base).hostname not in LOCAL_HOSTS:
        raise SystemExit("Use HTTPS para administrar um Keycloak remoto.")
    realm = urllib.parse.quote(values.get("MUVI_KEYCLOAK_REALM", "muvi"), safe="")
    token = admin_token(base, values)
    instances = f"{base}/admin/realms/{realm}/identity-provider/instances"
    endpoint = instances + "/google"
    existing = current_provider(endpoint, token)

    if args.disable:
        if not existing:
            print("A entrada com Google não está configurada; nada a desligar.")
            return
        call("PUT", endpoint, token, {**existing, "enabled": False})
        print("Entrada com Google desligada; as contas ligadas foram preservadas.")
        return

    client_id = values.get("MUVI_GOOGLE_CLIENT_ID", "").strip()
    client_secret = values.get("MUVI_GOOGLE_CLIENT_SECRET", "").strip()
    if not client_id.endswith(".apps.googleusercontent.com"):
        raise SystemExit("Indique em MUVI_GOOGLE_CLIENT_ID o ID do cliente OAuth do Google.")
    if len(client_secret) < 16:
        raise SystemExit("Indique em MUVI_GOOGLE_CLIENT_SECRET o segredo do cliente OAuth do Google.")
    hosted_domain = values.get("MUVI_GOOGLE_HOSTED_DOMAIN", "").strip()

    config = {
        **((existing or {}).get("config") or {}),
        "clientId": client_id,
        "clientSecret": client_secret,
        "defaultScope": "openid profile email",
        "syncMode": "IMPORT",
        "guiOrder": "1",
        "acceptsPromptNoneForwardFromClient": "false",
        "offlineAccess": "false",
        "userIp": "false",
    }
    if hosted_domain:
        config["hostedDomain"] = hosted_domain
    else:
        config.pop("hostedDomain", None)
    provider = {
        **(existing or {}),
        "alias": "google",
        "providerId": "google",
        "displayName": "Google",
        "enabled": True,
        # O Google verifica o email: contas novas não recebem a verificação do realm.
        # Ligar a uma conta Muvi existente continua a exigir o email dessa conta ou a palavra-passe.
        "trustEmail": True,
        "storeToken": False,
        "addReadTokenRoleOnCreate": False,
        "linkOnly": False,
        "hideOnLogin": False,
        "firstBrokerLoginFlowAlias": "first broker login",
        "config": config,
    }
    if existing:
        call("PUT", endpoint, token, provider)
    else:
        call("POST", instances, token, provider)

    saved = current_provider(endpoint, token) or {}
    if not saved.get("enabled") or saved.get("config", {}).get("clientId") != client_id:
        raise SystemExit("A entrada com Google não ficou aplicada como esperado.")
    redirect = f"{base}/realms/{urllib.parse.unquote(realm)}/broker/google/endpoint"
    print("Entrada com Google activa.")
    print(f"URI de redireccionamento autorizado no Google Cloud: {redirect}")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as error:
        sys.exit(f"Não foi possível configurar a entrada com Google: HTTP {error.code}.")
    except urllib.error.URLError:
        sys.exit("Não foi possível contactar o Keycloak.")
