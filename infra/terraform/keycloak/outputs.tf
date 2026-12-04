output "issuer" {
  description = "KEYCLOAK_ISSUER da API e da aplicação web."
  value       = "${var.keycloak_url}/realms/${keycloak_realm.muvi.realm}"
}

output "web_client_id" {
  value = keycloak_openid_client.web.client_id
}

output "seller_client_id" {
  description = "MUVI_SELLER_CLIENT_ID"
  value       = keycloak_openid_client.seller_onboarding.client_id
}

output "seller_client_secret" {
  description = "MUVI_SELLER_CLIENT_SECRET. Leia com: terraform output -raw seller_client_secret"
  value       = keycloak_openid_client.seller_onboarding.client_secret
  sensitive   = true
}

output "seller_role_id" {
  description = "MUVI_SELLER_ROLE_ID"
  value       = keycloak_role.muvi["vendedor"].id
}

output "google_redirect_uri" {
  description = "URI de redireccionamento autorizado a registar no cliente OAuth do Google."
  value       = "${var.keycloak_url}/realms/${keycloak_realm.muvi.realm}/broker/google/endpoint"
}
