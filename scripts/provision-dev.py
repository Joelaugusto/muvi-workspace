#!/usr/bin/env python3
"""Prepara o Muvi em /opt/apps/dev usando PostgreSQL e RabbitMQ partilhados."""

import argparse
import base64
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT / ".env.dev"
SELLER_CLIENT = "muvi-seller-onboarding"
POSTGRES = [
    "docker", "exec", "-i", "postgres-dev", "sh", "-c",
    'exec psql -Xq -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d postgres',
]
RABBIT = ["docker", "exec", "rabbitmq", "rabbitmqctl", "-q"]


def replace_file(path, contents, mode):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(contents)
    temporary.chmod(mode)
    temporary.replace(path)


def save_env(settings):
    replace_file(ENV_PATH, "".join(f"{key}={value}\n" for key, value in settings.items()), 0o600)


def load_env():
    return dict(line.split("=", 1) for line in ENV_PATH.read_text().splitlines() if line)


def provision_databases(settings):
    for name, key in (
        ("muvi_dev", "MUVI_DB_PASSWORD"),
        ("muvi_keycloak_dev", "MUVI_KEYCLOAK_DB_PASSWORD"),
    ):
        password = settings[key]
        if not re.fullmatch(r"[a-f0-9]{64}", password):
            raise SystemExit(f"Credencial inválida para {name}.")
        sql = rf"""
SELECT format('CREATE ROLE %I LOGIN PASSWORD %L', '{name}', '{password}')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{name}') \gexec
SELECT format('CREATE DATABASE %I OWNER %I', '{name}', '{name}')
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = '{name}') \gexec
DO $db$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_database
        WHERE datname = '{name}' AND pg_get_userbyid(datdba) = '{name}'
    ) THEN
        RAISE EXCEPTION 'A base % pertence a outro utilizador', '{name}';
    END IF;
END
$db$;
REVOKE CONNECT ON DATABASE {name} FROM PUBLIC;
"""
        subprocess.run(POSTGRES, input=sql, text=True, check=True)


def provision_broker(settings):
    vhosts = subprocess.check_output([*RABBIT, "list_vhosts", "--no-table-headers", "name"], text=True)
    if "muvi-dev" not in vhosts.splitlines():
        subprocess.run([*RABBIT, "add_vhost", "muvi-dev"], check=True)
    users = subprocess.check_output([*RABBIT, "list_users", "--no-table-headers"], text=True)
    command = "authenticate_user" if any(row.split()[0] == "muvi_dev" for row in users.splitlines() if row.strip()) else "add_user"
    subprocess.run(
        ["docker", "exec", "-i", "rabbitmq", "sh", "-c",
         'read -r password && exec rabbitmqctl -q "$1" muvi_dev "$password"', "sh", command],
        input=settings["MUVI_RABBITMQ_PASSWORD"] + "\n", text=True, check=True,
    )
    subprocess.run([*RABBIT, "set_permissions", "-p", "muvi-dev", "muvi_dev", ".*", ".*", ".*"], check=True)


def share_theme(folder):
    """Keycloak runs as another user and silently shows its default theme when it cannot read this one."""
    for path in (folder, *folder.rglob("*")):
        path.chmod(0o755 if path.is_dir() else 0o644)


def prepare_realm(settings):
    target = ROOT / "var" / "deploy" / "muvi-realm.json"
    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    target.parent.chmod(0o700)
    realm = json.loads((ROOT / "infra" / "keycloak" / "muvi-realm.json").read_text())
    realm.pop("users", None)
    realm.update(sslRequired="external", bruteForceProtected=True, failureFactor=10)
    origin = "https://" + settings["MUVI_APP_DOMAIN"]
    web = next(client for client in realm["clients"] if client["clientId"] == "muvi-web")
    web.update(rootUrl=origin, redirectUris=[origin + "/api/auth/callback"], webOrigins=[origin])
    realm["clients"].append({
        "clientId": SELLER_CLIENT,
        "enabled": True,
        "protocol": "openid-connect",
        "publicClient": False,
        "clientAuthenticatorType": "client-secret",
        "secret": "${MUVI_SELLER_CLIENT_SECRET}",
        "serviceAccountsEnabled": True,
        "standardFlowEnabled": False,
        "implicitFlowEnabled": False,
        "directAccessGrantsEnabled": False,
        "fullScopeAllowed": False,
    })
    replace_file(target, json.dumps(realm, ensure_ascii=False, indent=2) + "\n", 0o644)
    replace_file(target.with_name("muvi-metrics-token"), settings["MUVI_METRICS_TOKEN"], 0o444)


def configure_identity(settings):
    base = "https://" + settings["MUVI_AUTH_DOMAIN"]
    credentials = {
        "KEYCLOAK_URL": base,
        "KEYCLOAK_ADMIN_USER": "muvi-admin",
        "KEYCLOAK_ADMIN_PASS": settings["KEYCLOAK_ADMIN_PASSWORD"],
        "SELLER_ONBOARDING_ID": SELLER_CLIENT,
    }
    subprocess.run(
        [sys.executable, ROOT / "scripts" / "configure-seller-permissions.py"],
        env={**os.environ, **credentials}, check=True,
    )
    form = urlencode({
        "client_id": "admin-cli", "grant_type": "password",
        "username": credentials["KEYCLOAK_ADMIN_USER"], "password": credentials["KEYCLOAK_ADMIN_PASS"],
    }).encode()
    with urlopen(Request(base + "/realms/master/protocol/openid-connect/token", data=form), timeout=15) as response:
        token = json.load(response)["access_token"]
    request = Request(base + "/admin/realms/muvi/roles/vendedor", headers={"Authorization": "Bearer " + token})
    with urlopen(request, timeout=15) as response:
        settings["MUVI_SELLER_ROLE_ID"] = json.load(response)["id"]
    save_env(settings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-domain")
    parser.add_argument("--auth-domain")
    parser.add_argument("--identity", action="store_true", help="Aplica as permissões após o arranque do Keycloak")
    args = parser.parse_args()
    if args.identity:
        configure_identity(load_env())
        return

    domains = {"MUVI_APP_DOMAIN": args.app_domain, "MUVI_AUTH_DOMAIN": args.auth_domain}
    if args.app_domain == args.auth_domain or not all(
        value and re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", value) for value in domains.values()
    ):
        parser.error("Indique dois domínios DNS distintos com --app-domain e --auth-domain.")
    if ENV_PATH.exists():
        settings = load_env()
        if any(settings.get(key) != value for key, value in domains.items()):
            parser.error("Os domínios diferem dos que já foram provisionados em .env.dev.")
    else:
        settings = {**domains, **{name: secrets.token_hex(32) for name in (
            "MUVI_DB_PASSWORD", "MUVI_KEYCLOAK_DB_PASSWORD", "MUVI_RABBITMQ_PASSWORD",
            "KEYCLOAK_ADMIN_PASSWORD", "MUVI_KEYCLOAK_SMTP_PASSWORD", "MUVI_S3_SECRET_KEY",
            "MUVI_CHAT_RELAY_TOKEN", "MUVI_SELLER_CLIENT_SECRET",
        )}}
        settings["MUVI_NOTIFICATION_SECRET_KEY"] = base64.b64encode(secrets.token_bytes(32)).decode()
    if "MUVI_METRICS_TOKEN" not in settings:
        settings["MUVI_METRICS_TOKEN"] = secrets.token_hex(32)
        save_env(settings)
    provision_databases(settings)
    provision_broker(settings)
    prepare_realm(settings)
    share_theme(ROOT / "infra" / "keycloak" / "themes")
    print("Bases, vhost e configuração privada do Muvi preparados.")


if __name__ == "__main__":
    main()
