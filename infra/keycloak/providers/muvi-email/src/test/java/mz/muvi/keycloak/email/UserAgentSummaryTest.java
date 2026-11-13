package mz.muvi.keycloak.email;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class UserAgentSummaryTest {

    @Test
    void reconheceChromeNoLinux() {
        var device = UserAgentSummary.parse(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36");
        assertEquals("Chrome", device.orElseThrow().browser());
        assertEquals("Linux", device.orElseThrow().system());
    }

    @Test
    void distingueEdgeEOperaDoChrome() {
        assertEquals("Edge", UserAgentSummary.parse(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0")
                .orElseThrow().browser());
        assertEquals("Opera", UserAgentSummary.parse(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 OPR/120.0.0.0")
                .orElseThrow().browser());
    }

    @Test
    void reconheceSafariNoIPhoneEFirefoxNoAndroid() {
        var safari = UserAgentSummary.parse(
                "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1")
                .orElseThrow();
        assertEquals("Safari", safari.browser());
        assertEquals("iOS", safari.system());
        var firefox = UserAgentSummary.parse(
                "Mozilla/5.0 (Android 15; Mobile; rv:144.0) Gecko/144.0 Firefox/144.0").orElseThrow();
        assertEquals("Firefox", firefox.browser());
        assertEquals("Android", firefox.system());
    }

    @Test
    void reconheceChromeNoAndroidEMacOs() {
        assertEquals("Android", UserAgentSummary.parse(
                "Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Mobile Safari/537.36")
                .orElseThrow().system());
        assertEquals("macOS", UserAgentSummary.parse(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15")
                .orElseThrow().system());
    }

    @Test
    void omiteAgentesDesconhecidosOuVazios() {
        assertTrue(UserAgentSummary.parse(null).isEmpty());
        assertTrue(UserAgentSummary.parse("  ").isEmpty());
        assertTrue(UserAgentSummary.parse("curl/8.10.1").isEmpty());
    }
}
