variable "keycloak_url" {
  description = "URL pública do Keycloak, por exemplo https://auth.exemplo.com (HTTPS obrigatório)."
  type        = string

  validation {
    condition     = can(regex("^https://", var.keycloak_url))
    error_message = "Use HTTPS para administrar o Keycloak de produção."
  }
}

variable "admin_client_id" {
  description = "admin-cli (utilizador/palavra-passe) ou um cliente de serviço com permissões de administração."
  type        = string
  default     = "admin-cli"
}

variable "admin_client_secret" {
  description = "Segredo do cliente de serviço. Deixe nulo para usar admin_username/admin_password."
  type        = string
  default     = null
  sensitive   = true
}

variable "admin_username" {
  type    = string
  default = "admin"
}

variable "admin_password" {
  description = "KEYCLOAK_ADMIN_PASSWORD de produção. Prefira TF_VAR_admin_password; nunca o grave em ficheiros."
  type        = string
  default     = null
  sensitive   = true
}

variable "realm_name" {
  type    = string
  default = "muvi"
}

variable "app_origin" {
  description = "Origem pública da aplicação web (https://MUVI_APP_DOMAIN), sem barra final."
  type        = string

  validation {
    condition     = can(regex("^https://[^/]+$", var.app_origin))
    error_message = "Use https://dominio, sem caminho nem barra final."
  }
}

variable "extra_app_origins" {
  description = "Origens adicionais autorizadas (por exemplo staging). Devem ser HTTPS."
  type        = list(string)
  default     = []
}

variable "ssl_required" {
  description = "none | external | all. Em produção use external ou all."
  type        = string
  default     = "external"
}

variable "default_locale" {
  type    = string
  default = "pt"
}

variable "supported_locales" {
  type    = list(string)
  default = ["pt", "en", "fr", "zh-CN", "ar", "hi", "tr"]
}

variable "login_theme" {
  type    = string
  default = "muvi"
}

variable "email_theme" {
  type    = string
  default = "muvi"
}

variable "reset_password_allowed" {
  type    = bool
  default = true
}

variable "smtp_host" {
  description = "Servidor SMTP (MUVI_KEYCLOAK_SMTP_HOST)."
  type        = string
}

variable "smtp_port" {
  type    = number
  default = 2525
}

variable "smtp_from" {
  description = "Remetente (MUVI_KEYCLOAK_EMAIL_FROM)."
  type        = string
}

variable "smtp_reply_to" {
  description = "Endereço de apoio para respostas (MUVI_SUPPORT_EMAIL). Vazio desactiva."
  type        = string
  default     = ""
}

variable "smtp_user" {
  type    = string
  default = "keycloak"
}

variable "smtp_password" {
  description = "MUVI_KEYCLOAK_SMTP_PASSWORD (mínimo 16 caracteres)."
  type        = string
  sensitive   = true

  validation {
    condition     = length(var.smtp_password) >= 16
    error_message = "Use pelo menos 16 caracteres."
  }
}

variable "smtp_ssl" {
  type    = bool
  default = false
}

variable "smtp_starttls" {
  type    = bool
  default = false
}

variable "brute_force_protection" {
  description = "Bloqueio temporário após falhas repetidas de login."
  type        = bool
  default     = true
}

variable "apply_seller_permissions" {
  description = "Aplica, via scripts/configure-seller-permissions.py, as permissões mínimas (map-roles do papel vendedor) que o provider não cobre. Requer python3 e acesso ao Keycloak."
  type        = bool
  default     = true
}

variable "google_client_id" {
  description = "ID do cliente OAuth do Google (….apps.googleusercontent.com). Vazio desactiva a entrada com Google."
  type        = string
  default     = ""

  validation {
    condition     = var.google_client_id == "" || endswith(var.google_client_id, ".apps.googleusercontent.com")
    error_message = "Use o ID do cliente OAuth do Google (termina em .apps.googleusercontent.com)."
  }
}

variable "google_client_secret" {
  description = "Segredo do cliente OAuth do Google. Use TF_VAR_google_client_secret; nunca o grave em ficheiros."
  type        = string
  default     = null
  sensitive   = true
}

variable "google_hosted_domain" {
  description = "Domínio Google Workspace opcional para restringir as contas aceites. Vazio aceita qualquer conta Google."
  type        = string
  default     = ""
}
