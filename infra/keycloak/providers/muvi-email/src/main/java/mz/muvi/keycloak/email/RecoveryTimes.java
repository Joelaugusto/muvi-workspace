package mz.muvi.keycloak.email;

import java.time.Instant;
import java.time.ZoneId;
import java.time.ZonedDateTime;
import java.time.format.DateTimeFormatter;
import java.time.format.FormatStyle;
import java.util.Locale;

/** Instantes do pedido de recuperação, formatados no fuso comercial e na língua do email. */
public record RecoveryTimes(String requestedAt, String expiresTime, String expiresDate, boolean expiresSameDay) {

    public static RecoveryTimes of(Instant requested, long validityMinutes, ZoneId zone, Locale locale) {
        ZonedDateTime start = requested.atZone(zone);
        ZonedDateTime end = start.plusMinutes(validityMinutes);
        DateTimeFormatter date = DateTimeFormatter.ofLocalizedDate(FormatStyle.LONG).withLocale(locale);
        DateTimeFormatter time = DateTimeFormatter.ofPattern("HH:mm", locale);
        return new RecoveryTimes(
                date.format(start) + ", " + time.format(start),
                time.format(end),
                date.format(end),
                start.toLocalDate().equals(end.toLocalDate()));
    }
}
