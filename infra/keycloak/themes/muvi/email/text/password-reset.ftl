<#ftl output_format="plainText">
<#if muviExpiresTime??><#assign expiresLabel = (muviExpiresSameDay!true)?then(msg("muviPasswordResetToday", muviExpiresTime), msg("muviPasswordResetOnDate", muviExpiresTime, muviExpiresDate!""))></#if>
<#assign email = (user.email)!""><#assign local = email?keep_before("@")><#assign masked = email>
<#if local?has_content && email?contains("@")><#assign masked = local?substring(0, (local?length gt 4)?then(4, 1)) + "•••@" + email?keep_after("@")></#if>
${msg("muviPasswordResetHeading")}

<#if (user.firstName)?has_content>${msg("muviPasswordResetGreeting", user.firstName)} </#if><#if masked?has_content>${msg("muviPasswordResetIntro", masked)}<#else>${msg("muviPasswordResetIntroNoEmail")}</#if>

${msg("muviPasswordResetAction")}:
${link}

<#if expiresLabel??>${msg("muviPasswordResetValidity", expiresLabel, linkExpirationFormatter(linkExpiration))}<#else>${msg("muviPasswordResetValidityNoTime", linkExpirationFormatter(linkExpiration))}</#if>
<#if muviRequestedAt?? || muviBrowser?? || muviLocation??>

${msg("muviPasswordResetDetails")}
<#if muviRequestedAt??>- ${msg("muviPasswordResetWhen")}: ${msg("muviPasswordResetWhenValue", muviRequestedAt)}
</#if><#if muviBrowser?? && muviSystem??>- ${msg("muviPasswordResetDevice")}: ${msg("muviPasswordResetDeviceValue", muviBrowser, muviSystem)}
</#if><#if muviLocation??>- ${msg("muviPasswordResetLocation")}: ${msg("muviPasswordResetLocationValue", muviLocation)}
</#if></#if>

${msg("muviPasswordResetNotYou")}
${msg("muviPasswordResetNotYouBody", msg("muviPasswordResetProtect"))}<#if muviAccountSecurityUrl??>
${muviAccountSecurityUrl}</#if>

<#assign support = (properties.muviSupportEmail!"")?trim><#if support?has_content>${msg("muviPasswordResetHelp", support)}
</#if>${msg("muviPasswordResetWhy")}
<#assign legal = [(properties.muviLegalName!"")?trim, (properties.muviLegalAddress!"")?trim]?filter(v -> v?has_content)><#if legal?has_content>Muvi · ${legal?join(" · ")}
</#if><#if (properties.muviTermsUrl!"")?trim?has_content>${msg("muviPasswordResetTerms")}: ${properties.muviTermsUrl?trim}
</#if><#if (properties.muviPrivacyUrl!"")?trim?has_content>${msg("muviPasswordResetPrivacy")}: ${properties.muviPrivacyUrl?trim}
</#if>
