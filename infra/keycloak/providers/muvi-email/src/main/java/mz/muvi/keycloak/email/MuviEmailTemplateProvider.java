package mz.muvi.keycloak.email;

import jakarta.ws.rs.core.HttpHeaders;
import java.time.Clock;
import java.time.ZoneId;
import java.util.Locale;
import org.keycloak.common.ClientConnection;
import org.keycloak.email.EmailException;
import org.keycloak.email.freemarker.FreeMarkerEmailTemplateProvider;
import org.keycloak.models.KeycloakContext;
import org.keycloak.models.KeycloakSession;
import org.keycloak.services.Urls;

/**
 * Acrescenta ao email de recuperação os dados que o layout Muvi mostra e que o Keycloak não entrega:
 * hora de expiração, quando e de onde o pedido foi feito, e a página de segurança da conta.
 */
public class MuviEmailTemplateProvider extends FreeMarkerEmailTemplateProvider {

    private final RequestLocation location;
    private final ZoneId zone;
    private final Clock clock;

    public MuviEmailTemplateProvider(KeycloakSession session, RequestLocation location, ZoneId zone, Clock clock) {
        super(session);
        this.location = location;
        this.zone = zone;
        this.clock = clock;
    }

    @Override
    public void sendPasswordReset(String link, long expirationInMinutes) throws EmailException {
        KeycloakContext context = session.getContext();
        Locale locale = context.resolveLocale(user, false);
        RecoveryTimes times = RecoveryTimes.of(clock.instant(), expirationInMinutes, zone, locale);
        setAttribute("muviRequestedAt", times.requestedAt());
        setAttribute("muviExpiresTime", times.expiresTime());
        setAttribute("muviExpiresDate", times.expiresDate());
        setAttribute("muviExpiresSameDay", times.expiresSameDay());

        HttpHeaders headers = context.getRequestHeaders();
        String userAgent = headers == null ? null : headers.getHeaderString(HttpHeaders.USER_AGENT);
        UserAgentSummary.parse(userAgent).ifPresent(device -> {
            setAttribute("muviBrowser", device.browser());
            setAttribute("muviSystem", device.system());
        });

        ClientConnection connection = context.getConnection();
        if (connection != null) {
            location.lookup(connection.getRemoteAddr(), locale)
                    .ifPresent(place -> setAttribute("muviLocation", place));
        }

        if (context.getUri() != null && realm != null) {
            String account = Urls.accountBase(context.getUri().getBaseUri()).build(realm.getName()).toString();
            setAttribute("muviAccountSecurityUrl", account + "/account-security/signing-in");
        }
        super.sendPasswordReset(link, expirationInMinutes);
    }
}
