package mz.muvi.keycloak.email;

import java.util.Optional;

/** Resume o cabeçalho User-Agent em navegador e sistema, sem guardar o texto original. */
public final class UserAgentSummary {

    public record Device(String browser, String system) {}

    private UserAgentSummary() {}

    public static Optional<Device> parse(String userAgent) {
        if (userAgent == null || userAgent.isBlank()) {
            return Optional.empty();
        }
        String browser = browser(userAgent);
        String system = system(userAgent);
        if (browser == null || system == null) {
            return Optional.empty();
        }
        return Optional.of(new Device(browser, system));
    }

    private static String browser(String ua) {
        if (ua.contains("Edg/") || ua.contains("EdgA/") || ua.contains("EdgiOS/")) return "Edge";
        if (ua.contains("OPR/") || ua.contains("Opera")) return "Opera";
        if (ua.contains("SamsungBrowser/")) return "Samsung Internet";
        if (ua.contains("Firefox/") || ua.contains("FxiOS/")) return "Firefox";
        if (ua.contains("Chrome/") || ua.contains("CriOS/") || ua.contains("Chromium/")) return "Chrome";
        if (ua.contains("Safari/") && ua.contains("Version/")) return "Safari";
        return null;
    }

    private static String system(String ua) {
        if (ua.contains("iPhone") || ua.contains("iPad") || ua.contains("iPod")) return "iOS";
        if (ua.contains("Android")) return "Android";
        if (ua.contains("CrOS")) return "ChromeOS";
        if (ua.contains("Windows")) return "Windows";
        if (ua.contains("Macintosh") || ua.contains("Mac OS X")) return "macOS";
        if (ua.contains("Linux") || ua.contains("X11")) return "Linux";
        return null;
    }
}
