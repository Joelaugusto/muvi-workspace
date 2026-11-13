terraform {
  required_version = ">= 1.6.0"

  required_providers {
    keycloak = {
      source  = "keycloak/keycloak"
      version = "~> 5.0"
    }
  }
}

# Autentica-se com o administrador inicial (admin-cli, password grant) ou, de
# preferência, com um cliente de serviço dedicado (client_credentials).
provider "keycloak" {
  url       = var.keycloak_url
  base_path = "" # Keycloak 17+ não usa o prefixo /auth.

  client_id     = var.admin_client_id
  client_secret = var.admin_client_secret
  username      = var.admin_client_secret == null ? var.admin_username : null
  password      = var.admin_client_secret == null ? var.admin_password : null
}
