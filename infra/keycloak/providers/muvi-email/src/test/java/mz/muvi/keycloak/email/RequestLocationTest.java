package mz.muvi.keycloak.email;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Locale;
import org.junit.jupiter.api.Test;

class RequestLocationTest {

    private static final Locale PT = Locale.forLanguageTag("pt");

    @Test
    void semBaseConfiguradaNaoIndicaLocal() {
        assertTrue(RequestLocation.open(null).lookup("41.220.192.10", PT).isEmpty());
        assertTrue(RequestLocation.open("").lookup("41.220.192.10", PT).isEmpty());
        assertTrue(RequestLocation.open("/inexistente/GeoLite2-City.mmdb").lookup("41.220.192.10", PT).isEmpty());
    }

    @Test
    void ignoraEnderecosLocaisOuInvalidos() {
        assertTrue(RequestLocation.isPublic("41.220.192.10"));
        assertTrue(!RequestLocation.isPublic("127.0.0.1"));
        assertTrue(!RequestLocation.isPublic("10.0.0.4"));
        assertTrue(!RequestLocation.isPublic("172.18.0.1"));
        assertTrue(!RequestLocation.isPublic("192.168.1.20"));
        assertTrue(!RequestLocation.isPublic("::1"));
        assertTrue(!RequestLocation.isPublic("fd00::1"));
        assertTrue(!RequestLocation.isPublic("nao-e-um-ip"));
        assertTrue(!RequestLocation.isPublic(null));
    }

    @Test
    void traduzOPaisPeloCodigoIsoNaLinguaDoEmail() {
        assertEquals("Maputo, Moçambique", RequestLocation.label("Maputo", "MZ", "Mozambique", PT));
        assertEquals("Maputo, Mozambique", RequestLocation.label("Maputo", "MZ", "Mozambique", Locale.ENGLISH));
        assertEquals("Moçambique", RequestLocation.label(null, "MZ", null, PT));
        assertEquals("", RequestLocation.label(null, null, null, PT));
    }
}
