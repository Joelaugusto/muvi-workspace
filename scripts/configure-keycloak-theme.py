#!/usr/bin/env python3
"""Active o tema Muvi num realm local existente, sem recriar contas ou clientes."""
import json
from pathlib import Path
import sys
import urllib.error
import urllib.parse
import urllib.request


def main():
    root = Path(__file__).resolve().parent.parent
    values = {}
    for raw in (root / ".env").read_text().splitlines():
        line = raw.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key] = value.strip().strip("\"'")
    password = values.get("KEYCLOAK_ADMIN_PASSWORD")
    if not password:
        raise SystemExit("Configure KEYCLOAK_ADMIN_PASSWORD no .env local.")
    base = "http://localhost:8081"
    body = urllib.parse.urlencode({
        "client_id": "admin-cli",
        "grant_type": "password",
        "username": values.get("KEYCLOAK_ADMIN_USERNAME", "admin"),
        "password": password,
    }).encode()
    with urllib.request.urlopen(urllib.request.Request(
        base + "/realms/master/protocol/openid-connect/token", data=body
    ), timeout=15) as response:
        token = json.load(response)["access_token"]
    headers = {"Authorization": "Bearer " + token}
    with urllib.request.urlopen(urllib.request.Request(
        base + "/admin/serverinfo", headers=headers
    ), timeout=15) as response:
        themes = json.load(response).get("themes", {}).get("login", [])
    if not any(theme["name"] == "muvi" for theme in themes):
        raise SystemExit("Monte o tema Muvi no contentor Keycloak antes de o activar.")
    endpoint = base + "/admin/realms/muvi"
    with urllib.request.urlopen(urllib.request.Request(endpoint, headers=headers), timeout=15) as response:
        realm = json.load(response)
    locales = list(dict.fromkeys([*(realm.get("supportedLocales") or []), "pt", "en", "fr", "zh-CN", "ar", "hi", "tr"]))
    changes = {
        "loginTheme": "muvi",
        "registrationEmailAsUsername": True,
        "internationalizationEnabled": True,
        "defaultLocale": "pt",
        "supportedLocales": locales,
    }
    request = urllib.request.Request(
        endpoint, method="PUT", data=json.dumps(changes).encode(),
        headers={**headers, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        if response.status != 204:
            raise SystemExit("O Keycloak não confirmou a alteração do tema.")
    with urllib.request.urlopen(urllib.request.Request(endpoint, headers=headers), timeout=15) as response:
        saved = json.load(response)
    if any(
        (set(saved.get(key) or []) != set(value)) if key == "supportedLocales"
        else saved.get(key) != value
        for key, value in changes.items()
    ):
        raise SystemExit("A configuração do tema não ficou aplicada como esperado.")
    print("Tema Muvi activo com pt, en, fr, zh-CN, ar, hi e tr; português por omissão.")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as error:
        sys.exit(f"Não foi possível configurar o tema: HTTP {error.code}.")
    except urllib.error.URLError:
        sys.exit("Não foi possível contactar o Keycloak local em localhost:8081.")
