<#-- Shell adapted from Keycloak 26.7.4. Keep inherited authentication forms and security scripts. -->
<#import "footer.ftl" as loginFooter>
<#import "theme-resources.ftl" as themeResourceTags>
<#macro registrationLayout bodyClass="" displayInfo=false displayMessage=true displayRequiredFields=false>
<#local muviSocialFirst = (pageId == "login" || pageId == "register") && realm.password && social?? && social.providers?has_content>
<#local accountUpdated = pageId == "info" && (messageHeader!"") == "accountUpdatedTitle" && message?? && message.type == "success">
<!DOCTYPE html>
<html class="${properties.kcHtmlClass!}" lang="${lang}"<#if realm.internationalizationEnabled> dir="${(locale.rtl)?then('rtl','ltr')}"</#if>>

<head>
    <meta charset="utf-8">
    <meta name="referrer" content="no-referrer">
    <meta http-equiv="Content-Type" content="text/html; charset=UTF-8" />

    <#if properties.meta?has_content>
        <#list properties.meta?split(' ') as meta>
            <meta name="${meta?split('==')[0]}" content="${meta?split('==')[1]}"/>
        </#list>
    </#if>
    <title>${title!}</title>
    <#if themeResources?? && themeResources.favicons?has_content>
        <@themeResourceTags.renderFavicons themeResources.favicons url.resourcesPath />
    <#else>
        <link rel="icon" href="${url.resourcesPath}/img/favicon.ico" />
    </#if>
    <#if themeResources?? && themeResources.stylesCommon?has_content>
        <@themeResourceTags.renderStyles themeResources.stylesCommon url.resourcesCommonPath />
    <#elseif properties.stylesCommon?has_content>
        <#list properties.stylesCommon?split(' ') as style>
            <link href="${url.resourcesCommonPath}/${style}" rel="stylesheet" />
        </#list>
    </#if>
    <#if themeResources?? && themeResources.styles?has_content>
        <@themeResourceTags.renderStyles themeResources.styles url.resourcesPath />
    <#elseif properties.styles?has_content>
        <#list properties.styles?split(' ') as style>
            <link href="${url.resourcesPath}/${style}" rel="stylesheet" />
        </#list>
    </#if>
    <#if themeResources?? && themeResources.scripts?has_content>
        <@themeResourceTags.renderScripts themeResources.scripts url.resourcesPath "text/javascript" />
    <#elseif properties.scripts?has_content>
        <#list properties.scripts?split(' ') as script>
            <script src="${url.resourcesPath}/${script}" type="text/javascript"></script>
        </#list>
    </#if>
    <script type="importmap">
        {
            "imports": {
                "rfc4648": "${url.resourcesCommonPath}/vendor/rfc4648/rfc4648.js"
            }
        }
    </script>
    <script src="${url.resourcesPath}/js/menu-button-links.js" type="module"></script>
    <#if scripts??>
        <#list scripts as script>
            <script src="${script}" type="text/javascript"></script>
        </#list>
    </#if>
    <script type="module">
        <#outputformat "JavaScript">
        import { startSessionPolling } from ${(url.resourcesPath + "/js/authChecker.js")?c};

        startSessionPolling(
            ${url.ssoLoginInOtherTabsUrl?c}
        );
        </#outputformat>
    </script>
    <script type="module">
        document.addEventListener("click", (event) => {
            const link = event.target.closest("a[data-once-link]");

            if (!link) {
                return;
            }

            if (link.getAttribute("aria-disabled") === "true") {
                event.preventDefault();
                return;
            }

            const { disabledClass } = link.dataset;

            if (disabledClass) {
                link.classList.add(...disabledClass.trim().split(/\s+/));
            }

            link.setAttribute("role", "link");
            link.setAttribute("aria-disabled", "true");
        });
    </script>
    <#if authenticationSession??>
        <script type="module">
            <#outputformat "JavaScript">
            import { checkAuthSession } from ${(url.resourcesPath + "/js/authChecker.js")?c};

            checkAuthSession(
                ${authenticationSession.authSessionIdHash?c}
            );
            </#outputformat>
        </script>
    </#if>
</head>

<body class="${properties.kcBodyClass!}" data-page-id="login-${pageId}">
<a class="muvi-skip-link" href="#kc-content">${msg("muviSkip")}</a>
<div class="muvi-topbar"><div class="muvi-container"><span>${msg("muviTagline")}</span><span>${msg("muviCountry")}</span></div></div>
<header class="muvi-header">
    <div class="muvi-container">
        <a href="${properties.muviAppUrl}" aria-label="${msg('muviHomeLabel')}"><img class="muvi-logo" src="${url.resourcesPath}/img/full-logo.png" alt="Muvi" width="132" height="44" /></a>
        <a class="muvi-back-link" href="${properties.muviAppUrl}"><span aria-hidden="true">←</span> ${msg("muviBackToMarket")}</a>
    </div>
</header>
<main class="${properties.kcLoginClass!}">
    <aside class="muvi-welcome" aria-labelledby="muvi-welcome-title">
        <p class="muvi-eyebrow"><span></span>${msg("muviWelcomeEyebrow")}</p>
        <h2 id="muvi-welcome-title">${msg("muviWelcomeTitleOne")}<br />${msg("muviWelcomeTitleTwo")}<br /><span>${msg("muviWelcomeTitleAccent")}</span></h2>
        <p class="muvi-welcome-description">${msg("muviWelcomeDescription")}</p>
        <div class="muvi-brand-art" aria-hidden="true"><div class="muvi-orbit muvi-orbit-one"></div><div class="muvi-orbit muvi-orbit-two"></div><img src="${url.resourcesPath}/img/symbol.png" alt="" width="360" height="270" /><div class="muvi-art-note"><span>↗</span><div><strong>${msg("muviArtTitle")}</strong><small>${msg("muviArtDescription")}</small></div></div></div>
        <p class="muvi-welcome-note"><span aria-hidden="true">✓</span>${msg("muviWelcomeNote")}</p>
    </aside>
    <div class="muvi-form-column">
    <div class="${properties.kcFormCardClass!}">
        <header class="${properties.kcFormHeaderClass!}">
            <#if realm.internationalizationEnabled  && locale.supported?size gt 1>
                <div class="${properties.kcLocaleMainClass!}" id="kc-locale">
                    <div id="kc-locale-wrapper" class="${properties.kcLocaleWrapperClass!}">
                        <div id="kc-locale-dropdown" class="menu-button-links ${properties.kcLocaleDropDownClass!}">
                            <button tabindex="1" id="kc-current-locale-link" aria-label="${msg("languages")}" aria-haspopup="true" aria-expanded="false" aria-controls="language-switch1">${locale.current}</button>
                            <ul role="menu" tabindex="-1" aria-labelledby="kc-current-locale-link" aria-activedescendant="" id="language-switch1" class="${properties.kcLocaleListClass!}">
                                <#assign i = 1>
                                <#list locale.supported as l>
                                    <li class="${properties.kcLocaleListItemClass!}" role="none">
                                        <a role="menuitem" id="language-${i}" class="${properties.kcLocaleItemClass!}" href="${l.url}">${l.label}</a>
                                    </li>
                                    <#assign i++>
                                </#list>
                            </ul>
                        </div>
                    </div>
                </div>
            </#if>
        <p class="muvi-eyebrow muvi-form-eyebrow">${msg("muviYourSpace")}</p>
        <#if !(auth?has_content && auth.showUsername() && !auth.showResetCredentials())>
            <#if displayRequiredFields>
                <div class="${properties.kcContentWrapperClass!}">
                    <div class="${properties.kcLabelWrapperClass!} subtitle">
                        <span class="subtitle"><span class="required">*</span> ${msg("requiredFields")}</span>
                    </div>
                    <div class="col-md-10">
                        <h1 id="kc-page-title"><#nested "header"></h1>
                    </div>
                </div>
            <#else>
                <h1 id="kc-page-title"><#nested "header"></h1>
            </#if>
        <#else>
            <#if displayRequiredFields>
                <div class="${properties.kcContentWrapperClass!}">
                    <div class="${properties.kcLabelWrapperClass!} subtitle">
                        <span class="subtitle"><span class="required">*</span> ${msg("requiredFields")}</span>
                    </div>
                    <div class="col-md-10">
                        <#nested "show-username">
                        <div id="kc-username" class="${properties.kcFormGroupClass!}">
                            <label id="kc-attempted-username">${auth.attemptedUsername}</label>
                            <a id="reset-login" href="${url.loginRestartFlowUrl}" aria-label="${msg("restartLoginTooltip")}">
                                <div class="kc-login-tooltip">
                                    <i class="${properties.kcResetFlowIcon!}"></i>
                                    <span class="kc-tooltip-text">${msg("restartLoginTooltip")}</span>
                                </div>
                            </a>
                        </div>
                    </div>
                </div>
            <#else>
                <#nested "show-username">
                <div id="kc-username" class="${properties.kcFormGroupClass!}">
                    <label id="kc-attempted-username">${auth.attemptedUsername}</label>
                    <a id="reset-login" href="${url.loginRestartFlowUrl}" aria-label="${msg("restartLoginTooltip")}">
                        <div class="kc-login-tooltip">
                            <i class="${properties.kcResetFlowIcon!}"></i>
                            <span class="kc-tooltip-text">${msg("restartLoginTooltip")}</span>
                        </div>
                    </a>
                </div>
            </#if>
        </#if>
        <#if pageId == "login">
            <p class="muvi-form-description">${msg("muviLoginDescription")}</p>
        <#elseif pageId == "register">
            <p class="muvi-form-description">${msg("muviRegisterDescription")}</p>
        <#elseif pageId == "login-reset-password">
            <p class="muvi-form-description">${msg("muviResetDescription")}</p>
        </#if>
      </header>
      <div id="kc-content" tabindex="-1"<#if muviSocialFirst> class="muvi-social-led"</#if>>
        <div id="kc-content-wrapper">

          <#-- App-initiated actions should not see warning messages about the need to complete the action -->
          <#-- during login.                                                                               -->
          <#if displayMessage && message?has_content && (message.type != 'warning' || !isAppInitiatedAction??)>
              <div class="alert-${message.type} ${properties.kcAlertClass!} pf-m-<#if message.type = 'error'>danger<#else>${message.type}</#if>">
                  <div class="pf-c-alert__icon">
                      <#if message.type = 'success'><span class="${properties.kcFeedbackSuccessIcon!}"></span></#if>
                      <#if message.type = 'warning'><span class="${properties.kcFeedbackWarningIcon!}"></span></#if>
                      <#if message.type = 'error'><span class="${properties.kcFeedbackErrorIcon!}"></span></#if>
                      <#if message.type = 'info'><span class="${properties.kcFeedbackInfoIcon!}"></span></#if>
                  </div>
                      <span class="${properties.kcAlertTitleClass!}">${kcSanitize(message.summary)?no_esc}</span>
              </div>
          </#if>

          <#if accountUpdated>
              <div class="muvi-auth-success">
                  <span class="muvi-auth-success-icon" aria-hidden="true">✓</span>
                  <span role="status">${msg("muviAccountUpdatedNextStep")}</span>
              </div>
              <a id="muvi-recovery-login" class="${properties.kcButtonClass!} ${properties.kcButtonPrimaryClass!} ${properties.kcButtonBlockClass!}" href="${properties.muviAppUrl?remove_ending('/')}/api/auth/login">${msg("backToLogin")}</a>
          <#else>
              <#-- Entrada externa (Google) primeiro: é a forma principal de entrar na Muvi. -->
              <#if muviSocialFirst>
                  <div id="muvi-social-first" class="muvi-social-first">
                      <#list social.providers as p>
                          <a data-once-link id="social-${p.alias}" class="muvi-social-button muvi-social-${p.alias}" href="${p.loginUrl}">
                              <span class="muvi-social-logo muvi-social-logo-${p.alias}" aria-hidden="true"></span>
                              <span>${msg("muviContinueWith", p.displayName!)}</span>
                          </a>
                      </#list>
                      <p class="muvi-auth-divider"><span>${msg((pageId == "register")?then("muviOrRegisterWithEmail", "muviOrWithEmail"))}</span></p>
                  </div>
              </#if>
              <#nested "form">
          </#if>

          <#if pageId == "login-update-password">
              <p id="muvi-password-progress" role="status" data-saving="${msg('muviPasswordSaving')}"></p>
              <script type="module" src="${url.resourcesPath}/js/muvi-password-progress.js"></script>
          <#elseif pageId == "error" && realm.resetPasswordAllowed && message?? &&
              [msg("expiredActionMessage"), msg("expiredActionTokenNoSessionMessage"), msg("expiredActionTokenSessionExistsMessage"), msg("staleCodeMessage"), msg("invalidCodeMessage")]?seq_contains(message.summary)>
              <p><a class="${properties.kcButtonClass!} ${properties.kcButtonPrimaryClass!} ${properties.kcButtonBlockClass!}" href="${properties.muviAppUrl?remove_ending('/')}/recover-account">${msg("doForgotPassword")}</a></p>
          </#if>

          <#if auth?has_content && auth.showTryAnotherWayLink()>
              <form id="kc-select-try-another-way-form" action="${url.loginAction}" method="post">
                  <div class="${properties.kcFormGroupClass!}">
                      <input type="hidden" name="tryAnotherWay" value="on"/>
                      <a href="#" id="try-another-way"
                         onclick="document.forms['kc-select-try-another-way-form'].requestSubmit();return false;">${msg("doTryAnotherWay")}</a>
                  </div>
              </form>
          </#if>

          <#if switchOrganizationEnabled?? && switchOrganizationEnabled>
              <form id="kc-switch-organization-form" action="${url.loginAction}" method="post">
                  <div class="${properties.kcFormGroupClass!}">
                      <input type="hidden" name="switchOrganization" value="true"/>
                      <a href="#" id="switch-organization"
                         onclick="document.forms['kc-switch-organization-form'].requestSubmit();return false;">${msg("doSwitchOrganization")}</a>
                  </div>
              </form>
          </#if>

          <#if !muviSocialFirst>
              <#nested "socialProviders">
          </#if>

          <#if displayInfo>
              <div id="kc-info" class="${properties.kcSignUpClass!}">
                  <div id="kc-info-wrapper" class="${properties.kcInfoAreaWrapperClass!}">
                      <#nested "info">
                  </div>
              </div>
          </#if>
        </div>
      </div>

      <@loginFooter.content/>
    </div>
    <p class="muvi-auth-note"><svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M12 2 3 6v6c0 5 9 10 9 10s9-5 9-10V6l-9-4Z"/><path d="m8 12 3 3 5-6"/></svg>${msg("muviAuthNote")}</p>
    </div>
</main>
<footer class="muvi-footer"><div class="muvi-container"><div><strong>Muvi.</strong><span>${msg("muviFooterTagline")}</span></div><span>${msg("muviFooterDescription")}</span></div></footer>
<#if accountUpdated>
    <div id="muvi-recovery-toast" class="muvi-recovery-toast">
        <span class="muvi-auth-success-icon" aria-hidden="true">✓</span>
        <strong role="status">${msg("muviRecoveryToast")}</strong>
        <button type="button" aria-label="${msg('muviDismissToast')}" hidden>×</button>
    </div>
    <script type="module" src="${url.resourcesPath}/js/muvi-recovery-toast.js"></script>
</#if>
</body>
</html>
</#macro>
