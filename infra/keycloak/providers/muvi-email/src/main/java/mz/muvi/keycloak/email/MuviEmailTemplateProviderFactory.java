package mz.muvi.keycloak.email;

import java.time.Clock;
import java.time.ZoneId;
import org.keycloak.Config;
import org.keycloak.email.EmailTemplateProvider;
import org.keycloak.email.freemarker.FreeMarkerEmailTemplateProviderFactory;
import org.keycloak.models.KeycloakSession;

/** Activado com {@code --spi-email-template--provider=muvi}. */
public class MuviEmailTemplateProviderFactory extends FreeMarkerEmailTemplateProviderFactory {

    public static final String ID = "muvi";

    private RequestLocation location = RequestLocation.open(null);
    private ZoneId zone = ZoneId.of("Africa/Maputo");

    @Override
    public void init(Config.Scope config) {
        super.init(config);
        String database = config.get("geoipDatabase", System.getenv("MUVI_GEOIP_DATABASE"));
        location = RequestLocation.open(database);
        zone = ZoneId.of(config.get("timeZone", "Africa/Maputo"));
    }

    @Override
    public EmailTemplateProvider create(KeycloakSession session) {
        return new MuviEmailTemplateProvider(session, location, zone, Clock.systemUTC());
    }

    @Override
    public void close() {
        location.close();
        super.close();
    }

    @Override
    public String getId() {
        return ID;
    }
}
