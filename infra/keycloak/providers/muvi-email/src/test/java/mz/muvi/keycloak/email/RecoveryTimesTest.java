package mz.muvi.keycloak.email;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.time.Instant;
import java.time.ZoneId;
import java.util.Locale;
import org.junit.jupiter.api.Test;

class RecoveryTimesTest {

    private static final ZoneId MAPUTO = ZoneId.of("Africa/Maputo");

    @Test
    void calculaAHoraDeExpiracaoNoFusoDeMaputo() {
        // 08:32 UTC = 10:32 em Maputo.
        var times = RecoveryTimes.of(Instant.parse("2026-11-13T08:32:00Z"), 30, MAPUTO, Locale.forLanguageTag("pt"));
        assertEquals("11:02", times.expiresTime());
        assertTrue(times.expiresSameDay());
        assertTrue(times.requestedAt().contains("13"), times.requestedAt());
        assertTrue(times.requestedAt().contains("2026"), times.requestedAt());
        assertTrue(times.requestedAt().endsWith("10:32"), times.requestedAt());
    }

    @Test
    void indicaADataQuandoAExpiracaoPassaParaOutroDia() {
        var times = RecoveryTimes.of(Instant.parse("2026-11-13T21:50:00Z"), 30, MAPUTO, Locale.forLanguageTag("pt"));
        assertEquals("00:20", times.expiresTime());
        assertFalse(times.expiresSameDay());
        assertTrue(times.expiresDate().contains("14"), times.expiresDate());
    }

    @Test
    void formataNaLinguaDoEmail() {
        var english = RecoveryTimes.of(Instant.parse("2026-11-13T08:32:00Z"), 30, MAPUTO, Locale.ENGLISH);
        assertTrue(english.requestedAt().contains("November"), english.requestedAt());
        var arabic = RecoveryTimes.of(Instant.parse("2026-11-13T08:32:00Z"), 30, MAPUTO, Locale.forLanguageTag("ar"));
        assertFalse(arabic.requestedAt().isBlank());
        assertFalse(arabic.requestedAt().contains("November"));
    }
}
