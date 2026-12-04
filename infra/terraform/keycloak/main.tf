locals {
  app_origins = concat([var.app_origin], var.extra_app_origins)
}

resource "keycloak_realm" "muvi" {
  realm        = var.realm_name
  enabled      = true
  display_name = "Muvi"

  login_theme = var.login_theme
  email_theme = var.email_theme

  ssl_required                = var.ssl_required
  registration_allowed        = true
  registration_email_as_username = true
  verify_email                = true
  reset_password_allowed      = var.reset_password_allowed

  internationalization {
    supported_locales = var.supported_locales
    default_locale    = var.default_locale
  }

  smtp_server {
    host                  = var.smtp_host
    port                  = var.smtp_port
    from                  = var.smtp_from
    from_display_name     = "Muvi"
    reply_to              = var.smtp_reply_to != "" ? var.smtp_reply_to : null
    reply_to_display_name = var.smtp_reply_to != "" ? "Apoio Muvi" : null
    ssl                   = var.smtp_ssl
    starttls              = var.smtp_starttls

    auth {
      username = var.smtp_user
      password = var.smtp_password
    }
  }

  security_defenses {
    brute_force_detection {
      permanent_lockout                = false
      max_login_failures               = var.brute_force_protection ? 10 : 0
      wait_increment_seconds           = 60
      max_failure_wait_seconds         = 900
      failure_reset_time_seconds       = 43200
      quick_login_check_milli_seconds  = 1000
      minimum_quick_login_wait_seconds = 60
    }
  }
}

# Papéis do realm, iguais aos do realm local (infra/keycloak/muvi-realm.json).
locals {
  roles = {
    comprador = "Iniciar compras e publicar procuras"
    vendedor  = "Vender individualmente ou por uma empresa"
    gestor    = "Administrar as operações da plataforma"
    operator  = "Compatibilidade com o papel anterior de gestor"
  }
}

resource "keycloak_role" "muvi" {
  for_each    = local.roles
  realm_id    = keycloak_realm.muvi.id
  name        = each.key
  description = each.value
}

# Todo o utilizador novo é comprador; gestor nunca é atribuído por omissão.
resource "keycloak_default_roles" "muvi" {
  realm_id      = keycloak_realm.muvi.id
  default_roles = ["offline_access", "uma_authorization", keycloak_role.muvi["comprador"].name]
}

# Cliente público da aplicação web (authorization code + PKCE S256).
resource "keycloak_openid_client" "web" {
  realm_id  = keycloak_realm.muvi.id
  client_id = "muvi-web"
  name      = "Muvi"
  enabled   = true

  access_type                  = "PUBLIC"
  standard_flow_enabled        = true
  implicit_flow_enabled        = false
  direct_access_grants_enabled = false
  pkce_code_challenge_method   = "S256"
  full_scope_allowed           = true

  root_url            = var.app_origin
  valid_redirect_uris = [for origin in local.app_origins : "${origin}/api/auth/callback"]
  web_origins         = local.app_origins
}

resource "keycloak_openid_client_default_scopes" "web" {
  realm_id  = keycloak_realm.muvi.id
  client_id = keycloak_openid_client.web.id

  default_scopes = ["web-origins", "acr", "profile", "roles", "email", "basic"]
}

# A API só aceita tokens com audience muvi-api.
resource "keycloak_openid_audience_protocol_mapper" "api_audience" {
  realm_id  = keycloak_realm.muvi.id
  client_id = keycloak_openid_client.web.id
  name      = "muvi-api-audience"

  included_custom_audience = "muvi-api"
  add_to_id_token          = false
  add_to_access_token      = true
}

# Conta de serviço para activar vendedores. Sem papéis de administração:
# as permissões mínimas são aplicadas pelo script abaixo.
resource "keycloak_openid_client" "seller_onboarding" {
  realm_id  = keycloak_realm.muvi.id
  client_id = "muvi-seller-onboarding"
  name      = "Activação de vendedores Muvi"
  enabled   = true

  access_type                  = "CONFIDENTIAL"
  service_accounts_enabled     = true
  standard_flow_enabled        = false
  implicit_flow_enabled        = false
  direct_access_grants_enabled = false
  full_scope_allowed           = false
}

resource "terraform_data" "seller_permissions" {
  count = var.apply_seller_permissions ? 1 : 0

  triggers_replace = [
    keycloak_openid_client.seller_onboarding.id,
    keycloak_role.muvi["vendedor"].id,
    filesha256("${path.module}/../../../scripts/configure-seller-permissions.py"),
  ]

  provisioner "local-exec" {
    command = "python3 ${path.module}/../../../scripts/configure-seller-permissions.py"
    environment = {
      KEYCLOAK_URL           = var.keycloak_url
      KEYCLOAK_REALM         = keycloak_realm.muvi.realm
      KEYCLOAK_ADMIN_CLIENT  = var.admin_client_id
      KEYCLOAK_ADMIN_SECRET  = var.admin_client_secret == null ? "" : var.admin_client_secret
      KEYCLOAK_ADMIN_USER    = var.admin_username
      KEYCLOAK_ADMIN_PASS    = var.admin_password == null ? "" : var.admin_password
      SELLER_ONBOARDING_ID   = keycloak_openid_client.seller_onboarding.client_id
    }
  }
}

# Entrada com Google (opcional). O Google verifica o email; ligar a uma conta
# existente continua a exigir o email dessa conta ou a palavra-passe.
resource "keycloak_oidc_google_identity_provider" "google" {
  count = var.google_client_id != "" ? 1 : 0

  realm         = keycloak_realm.muvi.id
  enabled       = true
  client_id     = var.google_client_id
  client_secret = var.google_client_secret
  hosted_domain = var.google_hosted_domain != "" ? var.google_hosted_domain : null

  default_scopes                          = "openid profile email"
  trust_email                             = true
  store_token                             = false
  sync_mode                               = "IMPORT"
  first_broker_login_flow_alias           = "first broker login"
  accepts_prompt_none_forward_from_client = false
  gui_order                               = "1"

  lifecycle {
    precondition {
      condition     = try(length(var.google_client_secret) >= 16, false)
      error_message = "Defina TF_VAR_google_client_secret quando google_client_id estiver preenchido."
    }
  }
}
