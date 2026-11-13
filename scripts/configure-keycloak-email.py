#!/usr/bin/env python3
"""Configura a verificação de email e a recuperação de conta num realm Muvi existente."""
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.parse
import urllib.request


def main():
    local = Path(__file__).resolve().parent.parent / ".env"
    settings = {}
    if local.exists():
        for line in local.read_text().splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and key and not key.startswith("#"):
                settings[key] = value.strip().strip("\"'")
    settings.update(os.environ)
    reset_password = settings.get("MUVI_KEYCLOAK_RESET_PASSWORD", "true").lower()
    if reset_password not in ("true", "false"):
        raise SystemExit("Use true ou false em MUVI_KEYCLOAK_RESET_PASSWORD.")
    base = settings.get("MUVI_KEYCLOAK_ADMIN_URL", "http://localhost:8081").rstrip("/")
    if not base.startswith("https://") and urllib.parse.urlsplit(base).hostname not in (
        "localhost", "127.0.0.1", "::1"
    ):
        raise SystemExit("Use HTTPS para administrar um Keycloak remoto.")

    realm = urllib.parse.quote(settings.get("MUVI_KEYCLOAK_REALM") or settings.get("MUVI_SELLER_REALM", "muvi"), safe="")
    admin_password = settings.get("KEYCLOAK_ADMIN_PASSWORD") or settings.get("KC_BOOTSTRAP_ADMIN_PASSWORD")
    token = settings.get("MUVI_KEYCLOAK_ADMIN_TOKEN")
    if not token:
        if not admin_password:
            raise SystemExit("Configure a credencial de administração do Keycloak.")
        form = urllib.parse.urlencode({
            "client_id": "admin-cli",
            "grant_type": "password",
            "username": settings.get("KEYCLOAK_ADMIN_USERNAME", "admin"),
            "password": admin_password,
        }).encode()
        with urllib.request.urlopen(
            base + "/realms/master/protocol/openid-connect/token", data=form, timeout=15
        ) as response:
            token = json.load(response)["access_token"]

    password = settings.get("MUVI_KEYCLOAK_SMTP_PASSWORD")
    if not password and urllib.parse.urlsplit(base).hostname in ("localhost", "127.0.0.1", "::1"):
        password = "muvi-local-keycloak-smtp"
    if not password or len(password) < 16:
        raise SystemExit("Configure MUVI_KEYCLOAK_SMTP_PASSWORD com pelo menos 16 caracteres.")
    smtp = {
        "host": settings.get("MUVI_KEYCLOAK_SMTP_HOST", "chat"),
        "port": settings.get("MUVI_KEYCLOAK_SMTP_PORT", "2525"),
        "from": settings.get("MUVI_KEYCLOAK_EMAIL_FROM", "accounts@muvi.test"),
        "fromDisplayName": "Muvi",
        "auth": "true",
        "user": settings.get("MUVI_KEYCLOAK_SMTP_USER", "keycloak"),
        "password": password,
        "ssl": "false",
        "starttls": "false",
    }
    support = settings.get("MUVI_SUPPORT_EMAIL", "").strip()
    if support:
        if "@" not in support or any(c.isspace() for c in support):
            raise SystemExit("Indique um endereço válido em MUVI_SUPPORT_EMAIL.")
        # O email de recuperação convida a responder; as respostas vão para o apoio.
        smtp["replyTo"] = support
        smtp["replyToDisplayName"] = "Apoio Muvi"
    changes = {
        "verifyEmail": True,
        "emailTheme": "muvi",
        "smtpServer": smtp,
        "resetPasswordAllowed": reset_password == "true",
    }
    request = urllib.request.Request(
        base + "/admin/realms/" + realm,
        data=json.dumps(changes).encode(),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        method="PUT",
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        if response.status != 204:
            raise SystemExit("O Keycloak não confirmou a configuração SMTP.")
    print("SMTP, confirmação de email e opção de recuperação configurados no Keycloak.")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as error:
        sys.exit(f"O Keycloak respondeu com HTTP {error.code}.")
    except (urllib.error.URLError, TimeoutError):
        sys.exit("Não foi possível contactar o Keycloak.")
