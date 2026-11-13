<#ftl output_format="HTML" auto_esc=true>
<#-- Layout: canvas "Auditoria da página inicial Muvi", artboard "E-mail: recuperação da palavra-passe". -->
<#-- Escreve a mensagem traduzida com o valor {0} realçado, escapando ambos. -->
<#macro emphasis key value style>
<#assign parts = msg(key, "@@MUVI@@")?split("@@MUVI@@")>${parts[0]}<strong style="${style}">${value}</strong><#if parts?size gt 1>${parts[1]}</#if></#macro>
<#assign appUrl = (properties.muviAppUrl!"")?remove_ending("/")>
<#assign start = ltr?then("left", "right")>
<#assign font = "Inter,'Segoe UI',Roboto,Helvetica,Arial,sans-serif">
<#assign email = (user.email)!"">
<#assign local = email?keep_before("@")>
<#assign masked = email>
<#if local?has_content && email?contains("@")>
  <#assign masked = local?substring(0, (local?length gt 4)?then(4, 1)) + "•••@" + email?keep_after("@")>
</#if>
<#if muviExpiresTime??>
  <#assign expiresLabel = (muviExpiresSameDay!true)?then(msg("muviPasswordResetToday", muviExpiresTime), msg("muviPasswordResetOnDate", muviExpiresTime, muviExpiresDate!""))>
</#if>
<!doctype html>
<html lang="${locale.language}" dir="${ltr?then('ltr', 'rtl')}" xmlns="http://www.w3.org/1999/xhtml">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="x-apple-disable-message-reformatting">
  <meta name="color-scheme" content="light">
  <meta name="supported-color-schemes" content="light">
  <title>${msg("passwordResetSubject")}</title>
  <style>
    @media (max-width: 600px) {
      .muvi-outer { padding: 16px 8px !important; }
      .muvi-pad { padding-left: 24px !important; padding-right: 24px !important; }
      .muvi-side { padding-left: 24px !important; padding-right: 24px !important; }
      .muvi-h1 { font-size: 24px !important; line-height: 30px !important; }
      .muvi-button a { display: block !important; }
      .muvi-label { display: block !important; width: auto !important; padding-bottom: 0 !important; }
      .muvi-value { display: block !important; padding-top: 2px !important; }
    }
  </style>
</head>
<body bgcolor="#EEF2F7" style="margin:0;padding:0;background:#EEF2F7;font-family:${font};color:#052551;-webkit-text-size-adjust:100%;">
  <div style="display:none;max-height:0;overflow:hidden;opacity:0;mso-hide:all;font-size:1px;line-height:1px;color:#EEF2F7;"><#if muviExpiresTime??>${msg("muviPasswordResetPreheader", muviExpiresTime)}<#else>${msg("muviPasswordResetPreheaderNoTime")}</#if>&#8199;&#847;&#8199;&#847;&#8199;&#847;&#8199;&#847;&#8199;&#847;&#8199;&#847;&#8199;&#847;&#8199;&#847;</div>
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" bgcolor="#EEF2F7" style="width:100%;background:#EEF2F7;">
    <tr>
      <td class="muvi-outer" align="center" style="padding:40px 16px 48px;">
        <!--[if mso]><table role="presentation" width="640" cellspacing="0" cellpadding="0" border="0"><tr><td><![endif]-->
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" bgcolor="#FFFFFF" style="width:100%;max-width:640px;background:#FFFFFF;border:1px solid #E3E8EF;border-radius:16px;border-collapse:separate;">
          <tr>
            <td class="muvi-pad" align="${start}" style="padding:28px 40px;border-bottom:1px solid #EEF2F7;">
              <#if appUrl?has_content>
                <a href="${appUrl}" style="text-decoration:none;"><img src="${appUrl}/brand/full-logo.png" width="90" height="30" alt="Muvi" style="display:block;width:90px;height:30px;border:0;outline:none;font-size:24px;font-weight:800;color:#052551;"></a>
              <#else>
                <span style="font-size:24px;line-height:30px;font-weight:800;color:#052551;">Muvi</span>
              </#if>
            </td>
          </tr>
          <tr>
            <td class="muvi-pad" align="${start}" style="padding:36px 40px 32px;">
              <#if appUrl?has_content>
                <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 20px;">
                  <tr><td width="52" height="52" align="center" valign="middle" bgcolor="#E6F3FD" style="width:52px;height:52px;background:#E6F3FD;border-radius:14px;"><img src="${appUrl}/brand/email/lock.png" width="26" height="26" alt="" style="display:block;width:26px;height:26px;border:0;"></td></tr>
                </table>
              </#if>
              <h1 class="muvi-h1" style="margin:0 0 20px;font-family:${font};font-size:28px;line-height:34px;font-weight:800;letter-spacing:-0.28px;color:#052551;">${msg("muviPasswordResetHeading")}</h1>
              <p style="margin:0 0 20px;font-family:${font};font-size:16px;line-height:26px;color:#2B3A4D;"><#if (user.firstName)?has_content>${msg("muviPasswordResetGreeting", user.firstName)} </#if><#if masked?has_content><@emphasis key="muviPasswordResetIntro" value=masked style="color:#052551;"/><#else>${msg("muviPasswordResetIntroNoEmail")}</#if></p>
              <table role="presentation" class="muvi-button" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 10px;">
                <tr>
                  <td align="center" bgcolor="#052551" style="background:#052551;border-radius:12px;mso-padding-alt:15px 28px;">
                    <a href="${link}" style="display:inline-block;padding:15px 28px;mso-padding-alt:0;font-family:${font};font-size:16px;line-height:22px;font-weight:700;color:#FFFFFF;text-decoration:none;border-radius:12px;">${msg("muviPasswordResetAction")}</a>
                  </td>
                </tr>
              </table>
              <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 20px;">
                <tr>
                  <#if appUrl?has_content>
                    <td valign="top" width="24" style="width:24px;padding-top:3px;"><img src="${appUrl}/brand/email/clock.png" width="16" height="16" alt="" style="display:block;width:16px;height:16px;border:0;"></td>
                  </#if>
                  <td style="font-family:${font};font-size:14px;line-height:22px;color:#2B3A4D;"><#if expiresLabel??><#assign parts = msg("muviPasswordResetValidity", "@@MUVI@@", linkExpirationFormatter(linkExpiration))?split("@@MUVI@@")>${parts[0]}<strong style="color:#052551;">${expiresLabel}</strong><#if parts?size gt 1>${parts[1]}</#if><#else>${msg("muviPasswordResetValidityNoTime", linkExpirationFormatter(linkExpiration))}</#if></td>
                </tr>
              </table>
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" bgcolor="#F6F8FB" style="width:100%;background:#F6F8FB;border:1px solid #EEF2F7;border-radius:10px;border-collapse:separate;">
                <tr>
                  <td style="padding:14px 16px;">
                    <p style="margin:0 0 6px;font-family:${font};font-size:13px;line-height:20px;color:#526174;">${msg("muviPasswordResetFallback")}</p>
                    <p dir="ltr" style="margin:0;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:13px;line-height:20px;word-break:break-all;"><a href="${link}" style="color:#0B5CAD;text-decoration:none;">${link}</a></p>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <#if muviRequestedAt?? || muviBrowser?? || muviLocation??>
          <tr>
            <td class="muvi-side" style="padding:0 40px;">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="width:100%;border-top:1px solid #EEF2F7;">
                <tr><td colspan="2" align="${start}" style="padding:20px 0 12px;font-family:${font};font-size:12px;line-height:16px;font-weight:700;letter-spacing:0.96px;text-transform:uppercase;color:#526174;">${msg("muviPasswordResetDetails")}</td></tr>
                <#if muviRequestedAt??>
                <tr>
                  <td class="muvi-label" valign="top" width="110" style="width:110px;padding:0 14px 8px 0;font-family:${font};font-size:14px;line-height:20px;color:#526174;">${msg("muviPasswordResetWhen")}</td>
                  <td class="muvi-value" valign="top" style="padding:0 0 8px;font-family:${font};font-size:14px;line-height:20px;font-weight:500;color:#052551;">${msg("muviPasswordResetWhenValue", muviRequestedAt)}</td>
                </tr>
                </#if>
                <#if muviBrowser?? && muviSystem??>
                <tr>
                  <td class="muvi-label" valign="top" width="110" style="width:110px;padding:0 14px 8px 0;font-family:${font};font-size:14px;line-height:20px;color:#526174;">${msg("muviPasswordResetDevice")}</td>
                  <td class="muvi-value" valign="top" style="padding:0 0 8px;font-family:${font};font-size:14px;line-height:20px;font-weight:500;color:#052551;">${msg("muviPasswordResetDeviceValue", muviBrowser, muviSystem)}</td>
                </tr>
                </#if>
                <#if muviLocation??>
                <tr>
                  <td class="muvi-label" valign="top" width="110" style="width:110px;padding:0 14px 8px 0;font-family:${font};font-size:14px;line-height:20px;color:#526174;">${msg("muviPasswordResetLocation")}</td>
                  <td class="muvi-value" valign="top" style="padding:0 0 8px;font-family:${font};font-size:14px;line-height:20px;font-weight:500;color:#052551;">${msg("muviPasswordResetLocationValue", muviLocation)}</td>
                </tr>
                </#if>
                <tr><td colspan="2" style="height:12px;line-height:12px;font-size:1px;">&nbsp;</td></tr>
              </table>
            </td>
          </tr>
          </#if>
          <tr>
            <td class="muvi-side" style="padding:8px 40px 32px;">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" bgcolor="#FFF3E0" style="width:100%;background:#FFF3E0;border-radius:12px;border-collapse:separate;">
                <tr>
                  <#if appUrl?has_content>
                    <td valign="top" width="36" style="width:36px;padding:19px 0 18px 20px;"><img src="${appUrl}/brand/email/shield.png" width="22" height="22" alt="" style="display:block;width:22px;height:22px;border:0;"></td>
                  </#if>
                  <td valign="top" style="padding:18px 20px;">
                    <p style="margin:0 0 6px;font-family:${font};font-size:15px;line-height:22px;font-weight:700;color:#5C3200;">${msg("muviPasswordResetNotYou")}</p>
                    <p style="margin:0;font-family:${font};font-size:14px;line-height:22px;color:#5C3200;"><#assign parts = msg("muviPasswordResetNotYouBody", "@@MUVI@@")?split("@@MUVI@@")>${parts[0]}<#if muviAccountSecurityUrl??><a href="${muviAccountSecurityUrl}" style="color:#5C3200;font-weight:700;text-decoration:underline;">${msg("muviPasswordResetProtect")}</a><#else><strong>${msg("muviPasswordResetProtect")}</strong></#if><#if parts?size gt 1>${parts[1]}</#if></p>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <tr>
            <td class="muvi-pad" bgcolor="#F6F8FB" style="padding:24px 40px 28px;background:#F6F8FB;border-top:1px solid #EEF2F7;border-radius:0 0 16px 16px;font-family:${font};font-size:13px;line-height:20px;color:#526174;">
              <#assign support = (properties.muviSupportEmail!"")?trim>
              <#if support?has_content>
                <p style="margin:0 0 10px;"><#assign parts = msg("muviPasswordResetHelp", "@@MUVI@@")?split("@@MUVI@@")>${parts[0]}<a href="mailto:${support}" style="color:#0B5CAD;">${support}</a><#if parts?size gt 1>${parts[1]}</#if></p>
              </#if>
              <p style="margin:0;">${msg("muviPasswordResetWhy")}</p>
              <#assign legalName = (properties.muviLegalName!"")?trim>
              <#assign legalAddress = (properties.muviLegalAddress!"")?trim>
              <#assign termsUrl = (properties.muviTermsUrl!"")?trim>
              <#assign privacyUrl = (properties.muviPrivacyUrl!"")?trim>
              <#if legalName?has_content || legalAddress?has_content || termsUrl?has_content || privacyUrl?has_content>
                <p style="margin:10px 0 0;">Muvi<#if legalName?has_content> · ${legalName}</#if><#if legalAddress?has_content> · ${legalAddress}</#if><#if termsUrl?has_content> · <a href="${termsUrl}" style="color:#0B5CAD;">${msg("muviPasswordResetTerms")}</a></#if><#if privacyUrl?has_content> · <a href="${privacyUrl}" style="color:#0B5CAD;">${msg("muviPasswordResetPrivacy")}</a></#if></p>
              </#if>
            </td>
          </tr>
        </table>
        <!--[if mso]></td></tr></table><![endif]-->
      </td>
    </tr>
  </table>
</body>
</html>
