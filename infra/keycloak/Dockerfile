# Keycloak com o provider de email Muvi. O tema continua montado pelo Compose.
FROM maven:3.9.11-eclipse-temurin-25 AS providers
WORKDIR /build
COPY providers/muvi-email/pom.xml ./
RUN mvn -B -q dependency:go-offline
COPY providers/muvi-email/src ./src
RUN mvn -B -q package

FROM quay.io/keycloak/keycloak:26.7.4
COPY --from=providers /build/target/muvi-email-1.0.0.jar /opt/keycloak/providers/muvi-email.jar
