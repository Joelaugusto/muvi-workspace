#!/usr/bin/env python3
"""Configure papéis no Keycloak local sem recriar utilizadores nem remover atribuições."""
import argparse
import json
from pathlib import Path
import sys
import urllib.error
import urllib.parse
import urllib.request

ROLES = ("comprador", "vendedor", "gestor")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user", help="Utilizador existente a quem acrescentar papéis")
    parser.add_argument("--roles", nargs="+", choices=ROLES)
    args = parser.parse_args()
    if bool(args.user) != bool(args.roles):
        parser.error("Utilize --user e --roles em conjunto.")
    root = Path(__file__).resolve().parent.parent
    values = {}
    for raw in (root / ".env").read_text().splitlines():
        line = raw.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key] = value.strip().strip("\"'")
    if not values.get("KEYCLOAK_ADMIN_PASSWORD"):
        raise SystemExit("Configure KEYCLOAK_ADMIN_PASSWORD no .env local.")
    base = "http://localhost:8081"
    body = urllib.parse.urlencode({
        "client_id": "admin-cli", "grant_type": "password",
        "username": values.get("KEYCLOAK_ADMIN_USERNAME", "admin"),
        "password": values["KEYCLOAK_ADMIN_PASSWORD"],
    }).encode()
    with urllib.request.urlopen(urllib.request.Request(
        base + "/realms/master/protocol/openid-connect/token", data=body
    ), timeout=15) as response:
        token = json.load(response)["access_token"]

    def api(path, method="GET", data=None):
        request = urllib.request.Request(
            base + "/admin/realms/muvi" + path, method=method,
            data=None if data is None else json.dumps(data).encode(),
            headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=15) as response:
            raw = response.read()
            return json.loads(raw) if raw else None

    representations = {}
    for role in ROLES:
        try:
            representations[role] = api("/roles/" + role)
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
            api("/roles", "POST", {"name": role, "description": "Papel Muvi: " + role})
            representations[role] = api("/roles/" + role)

    # Acrescente comprador ao papel por omissão; nunca acrescente gestor.
    realm = api("")
    default_role = realm["defaultRole"]["name"]
    default_path = "/roles/" + urllib.parse.quote(default_role, safe="") + "/composites"
    api(default_path, "POST", [representations["comprador"]])
    if "comprador" not in {role["name"] for role in api(default_path)}:
        raise SystemExit("O papel de comprador não ficou configurado por omissão.")

    def grant(username, roles, required=False):
        users = api("/users?" + urllib.parse.urlencode({"username": username, "exact": "true"}))
        if not users:
            if required:
                raise SystemExit("Utilizador não encontrado: " + username)
            return
        mapping = "/users/" + users[0]["id"] + "/role-mappings/realm"
        api(mapping, "POST",
            [representations[role] for role in roles])
        assigned = {role["name"] for role in api(mapping + "/composite")}
        if not set(roles).issubset(assigned):
            raise SystemExit("Não foi possível confirmar os papéis de " + username)
        print(username + ": " + ", ".join(roles))

    grant("comprador", ["comprador"])
    grant("vendedor", ["vendedor"])
    grant("operador", ["gestor"])
    if args.user:
        grant(args.user, args.roles, required=True)
    print("Papéis configurados. Volte a entrar na aplicação para actualizar a sessão.")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as error:
        sys.exit(f"Não foi possível configurar os papéis: HTTP {error.code}.")
    except urllib.error.URLError:
        sys.exit("Não foi possível contactar o Keycloak local em localhost:8081.")
