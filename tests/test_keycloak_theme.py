import importlib.util
import re
import stat
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MESSAGES = ROOT / "infra/keycloak/themes/muvi/login/messages"
LOCALES = ("pt", "en", "fr", "ar", "hi", "tr", "zh_CN")
# Email verification and profile steps that Keycloak 26.7.4 leaves in English in Portuguese and Arabic.
PARTIAL = """
emailVerifyInstruction4 emailVerifyResend emailVerifySend emailVerifySendCooldown
emailVerificationPending emailVerificationCancelled emailVerifiedMessageHeader
emailVerifiedAlreadyMessageHeader confirmAccountLinkingBody invalidPasswordNotContainsUsernameMessage
error-non-ascii-local-part-email requiredAction.UPDATE_EMAIL requiredAction.VERIFY_PROFILE
""".split()
# Keycloak has no Hindi, so the theme carries every screen a Muvi account goes through.
HINDI = PARTIAL + """
loginTitle loginTitleHtml doContinue doBack doYes doNo doAccept doDecline doTryAgain doTryAnotherWay
doClickHere doLogout loginChooseAuthenticator alreadyLoggedIn reauthenticate resetPasswordMessage
emailVerifyTitle emailVerifyInstruction1 emailVerifyInstruction2 emailVerifyInstruction3 verifyEmailMessage
emailVerifiedMessage emailVerifiedAlreadyMessage staleEmailVerificationLink emailSendErrorMessage
updatePasswordTitle updatePasswordMessage logoutOtherSessions accountPasswordUpdatedMessage
loginProfileTitle updateProfileMessage loginIdpReviewProfileTitle updateEmailTitle updateEmailMessage
pageExpiredTitle pageExpiredMsg1 pageExpiredMsg2 pageNotFound errorTitleHtml internalServerError
expiredCodeMessage expiredActionMessage expiredActionTokenNoSessionMessage
expiredActionTokenSessionExistsMessage staleCodeMessage invalidCodeMessage sessionNotActiveMessage
cookieNotFoundMessage invalidRequestMessage invalidParameterMessage invalidRedirectUriMessage
invalidUsernameMessage invalidUsernameOrEmailMessage notMatchPasswordMessage
accountTemporarilyDisabledMessage accountPermanentlyDisabledMessage registrationNotAllowedMessage
invalidPasswordMessage invalidPasswordExistingMessage invalidPasswordGenericMessage
invalidPasswordMinLengthMessage invalidPasswordMaxLengthMessage invalidPasswordMinDigitsMessage
invalidPasswordMinLowerCaseCharsMessage invalidPasswordMinUpperCaseCharsMessage
invalidPasswordMinSpecialCharsMessage invalidPasswordNotUsernameMessage invalidPasswordNotEmailMessage
invalidPasswordHistoryMessage invalidPasswordBlacklistedMessage
error-empty error-invalid-blank error-invalid-email error-invalid-length error-invalid-length-too-short
error-invalid-length-too-long error-invalid-value error-pattern-no-match
error-person-name-invalid-character error-username-invalid-character error-user-attribute-required
logoutConfirmTitle logoutConfirmHeader successLogout failedLogout
confirmLinkIdpTitle confirmLinkIdpReviewProfile confirmLinkIdpContinue federatedIdentityConfirmLinkMessage
federatedIdentityConfirmReauthenticateMessage emailLinkIdpTitle emailLinkIdp1 emailLinkIdp2 emailLinkIdp3
emailLinkIdp4 emailLinkIdp5 identity-provider-login-label identityProviderLinkSuccess confirmAccountLinking
identityProviderUnexpectedErrorMessage identityProviderAuthenticationFailedMessage
confirmExecutionOfActions proceedWithAction requiredAction.VERIFY_EMAIL requiredAction.UPDATE_PASSWORD
requiredAction.UPDATE_PROFILE locale_pt locale_en locale_fr locale_ar
""".split()


def messages(locale):
    result = {}
    for line in (MESSAGES / f"messages_{locale}.properties").read_text("utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            key, value = line.split("=", 1)
            if key in result:
                raise AssertionError(f"{locale}: {key} repetida")
            result[key] = value.strip()
    return result


class LoginLanguages(unittest.TestCase):
    def setUp(self):
        self.catalogues = {locale: messages(locale) for locale in LOCALES}

    def test_every_language_has_all_the_muvi_texts(self):
        for locale, texts in self.catalogues.items():
            with self.subTest(locale):
                self.assertEqual([], sorted(set(self.catalogues["pt"]) - set(PARTIAL) - set(texts)))

    def test_screens_without_keycloak_translation_are_covered(self):
        for locale, keys in (("pt", PARTIAL), ("ar", PARTIAL), ("hi", HINDI)):
            with self.subTest(locale):
                self.assertEqual([], [key for key in keys if not self.catalogues[locale].get(key)])

    def test_no_language_repeats_the_portuguese_text(self):
        same = {"muviCountry", "email"}
        for locale in LOCALES[1:]:
            with self.subTest(locale):
                self.assertEqual([], [
                    key for key, text in self.catalogues[locale].items()
                    if text == self.catalogues["pt"].get(key) and key not in same and not key.startswith("locale_")
                ])

    def test_placeholders_match(self):
        for locale in LOCALES[1:]:
            for key, text in self.catalogues[locale].items():
                if key in self.catalogues["pt"]:
                    with self.subTest(f"{locale}: {key}"):
                        self.assertEqual(
                            sorted(re.findall(r"\{\d", self.catalogues["pt"][key])), sorted(re.findall(r"\{\d", text))
                        )

    def test_apostrophes_are_safe_in_message_format(self):
        for locale, texts in self.catalogues.items():
            for key, text in texts.items():
                with self.subTest(f"{locale}: {key}"):
                    self.assertNotIn("'", text.replace("''", ""))


class ThemePermissions(unittest.TestCase):
    def test_keycloak_can_read_a_theme_copied_with_a_private_umask(self):
        spec = importlib.util.spec_from_file_location("provision_dev", ROOT / "scripts/provision-dev.py")
        provision = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(provision)
        with tempfile.TemporaryDirectory() as folder:
            theme = Path(folder) / "themes"
            (theme / "muvi/login").mkdir(parents=True)
            text = theme / "muvi/login/theme.properties"
            text.write_text("parent=keycloak\n")
            text.chmod(0o640)
            for directory in (theme / "muvi/login", theme / "muvi", theme):
                directory.chmod(0o750)
            provision.share_theme(theme)
            self.assertEqual(0o644, stat.S_IMODE(text.stat().st_mode))
            for directory in (theme, theme / "muvi", theme / "muvi/login"):
                self.assertEqual(0o755, stat.S_IMODE(directory.stat().st_mode))


if __name__ == "__main__":
    unittest.main()
