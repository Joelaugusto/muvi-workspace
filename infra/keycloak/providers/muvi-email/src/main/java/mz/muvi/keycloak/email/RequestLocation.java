package mz.muvi.keycloak.email;

import com.maxmind.db.CHMCache;
import com.maxmind.geoip2.DatabaseReader;
import java.io.File;
import java.io.IOException;
import java.net.InetAddress;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jboss.logging.Logger;

/** Local aproximado de um endereço IP, a partir de uma base GeoLite2-City local e opcional. */
public final class RequestLocation implements AutoCloseable {

    private static final Logger LOG = Logger.getLogger(RequestLocation.class);
    private static final Pattern IPV4 = Pattern.compile("\\d{1,3}(\\.\\d{1,3}){3}");
    private static final Pattern IPV6 = Pattern.compile("[0-9a-fA-F:.]+");

    private final DatabaseReader reader;

    private RequestLocation(DatabaseReader reader) {
        this.reader = reader;
    }

    public static RequestLocation open(String databasePath) {
        if (databasePath == null || databasePath.isBlank()) {
            return new RequestLocation(null);
        }
        File database = new File(databasePath);
        if (!database.isFile()) {
            LOG.warnf("Base GeoLite2 não encontrada em %s; o email não indica o local.", databasePath);
            return new RequestLocation(null);
        }
        try {
            return new RequestLocation(new DatabaseReader.Builder(database).withCache(new CHMCache()).build());
        } catch (IOException e) {
            LOG.warnf(e, "Não foi possível abrir a base GeoLite2 em %s.", databasePath);
            return new RequestLocation(null);
        }
    }

    public Optional<String> lookup(String address, Locale locale) {
        if (reader == null || !isPublic(address)) {
            return Optional.empty();
        }
        try {
            return reader.tryCity(InetAddress.getByName(address)).map(city -> label(
                    name(city.getCity().getNames(), locale),
                    city.getCountry().getIsoCode(),
                    city.getCountry().getName(),
                    locale)).filter(label -> !label.isEmpty());
        } catch (Exception e) {
            LOG.debugf(e, "Falha ao localizar o pedido de recuperação.");
            return Optional.empty();
        }
    }

    static boolean isPublic(String address) {
        if (address == null) return false;
        boolean literal = IPV4.matcher(address).matches() || (address.contains(":") && IPV6.matcher(address).matches());
        if (!literal) return false;
        try {
            InetAddress ip = InetAddress.getByName(address);
            byte[] bytes = ip.getAddress();
            boolean uniqueLocal = bytes.length == 16 && (bytes[0] & 0xfe) == 0xfc;
            boolean carrierNat = bytes.length == 4 && (bytes[0] & 0xff) == 100 && (bytes[1] & 0xc0) == 64;
            return !(ip.isLoopbackAddress() || ip.isSiteLocalAddress() || ip.isLinkLocalAddress()
                    || ip.isAnyLocalAddress() || ip.isMulticastAddress() || uniqueLocal || carrierNat);
        } catch (IOException e) {
            return false;
        }
    }

    static String label(String city, String countryCode, String countryName, Locale locale) {
        String country = countryName;
        if (countryCode != null && !countryCode.isBlank()) {
            String localized = Locale.of("", countryCode).getDisplayCountry(locale);
            if (!localized.isBlank() && !localized.equalsIgnoreCase(countryCode)) {
                country = localized;
            }
        }
        boolean hasCity = city != null && !city.isBlank();
        boolean hasCountry = country != null && !country.isBlank();
        if (hasCity && hasCountry) return city + ", " + country;
        if (hasCountry) return country;
        return hasCity ? city : "";
    }

    private static String name(Map<String, String> names, Locale locale) {
        if (names == null || names.isEmpty()) return null;
        String language = locale.getLanguage();
        for (String key : List.of(locale.toLanguageTag(), language, "pt".equals(language) ? "pt-BR" : language,
                "zh".equals(language) ? "zh-CN" : language, "en")) {
            String value = names.get(key);
            if (value != null && !value.isBlank()) return value;
        }
        return names.values().iterator().next();
    }

    @Override
    public void close() {
        if (reader != null) {
            try {
                reader.close();
            } catch (IOException ignored) {
                // A base é só de leitura; não há estado a recuperar.
            }
        }
    }
}
