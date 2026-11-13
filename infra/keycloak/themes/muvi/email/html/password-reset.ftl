<#ftl output_format="HTML" auto_esc=true>
<!doctype html>
<html lang="${locale.language}" dir="${ltr?then('ltr', 'rtl')}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${msg("passwordResetSubject")}</title>
</head>
<body bgcolor="#f4f7fa" style="margin:0;padding:0;background:#f4f7fa;font-family:Arial,Helvetica,sans-serif;color:#122a43;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" bgcolor="#f4f7fa" style="width:100%;background:#f4f7fa;">
    <tr>
      <td align="center" style="padding:32px 16px;">
        <!--[if mso]><table role="presentation" width="560" cellspacing="0" cellpadding="0" border="0"><tr><td><![endif]-->
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" bgcolor="#ffffff" style="width:100%;max-width:560px;background:#ffffff;border:1px solid #dae4ee;border-radius:16px;">
          <tr>
            <td style="padding:24px 24px 20px;border-bottom:1px solid #e3eaef;">
              <span style="font-size:25px;line-height:30px;font-weight:bold;letter-spacing:-0.6px;color:#0d2a52;">Muvi<span style="color:#008c7f;">.</span></span>
            </td>
          </tr>
          <tr>
            <td style="padding:28px 24px 24px;">
              <h1 style="margin:0 0 14px;font-size:28px;line-height:34px;font-weight:bold;color:#0d2a52;">${msg("muviPasswordResetHeading")}</h1>
              <p style="margin:0 0 24px;font-size:16px;line-height:25px;color:#43576c;">${msg("muviPasswordResetIntro")}</p>
              <table role="presentation" cellspacing="0" cellpadding="0" border="0">
                <tr>
                  <td align="center" bgcolor="#0d2a52" style="background:#0d2a52;border-radius:8px;mso-padding-alt:14px 22px;">
                    <a href="${link}" style="display:inline-block;padding:14px 22px;mso-padding-alt:0;font-size:16px;line-height:22px;font-weight:bold;color:#ffffff;text-decoration:none;">${msg("muviPasswordResetAction")}</a>
                  </td>
                </tr>
              </table>
              <p style="margin:24px 0 0;padding:14px 16px;background:#edf7f6;border-radius:8px;font-size:14px;line-height:22px;color:#26534e;">${msg("muviPasswordResetValidity", linkExpirationFormatter(linkExpiration))}</p>
            </td>
          </tr>
          <tr>
            <td style="padding:18px 24px 22px;border-top:1px solid #e3eaef;font-size:14px;line-height:22px;color:#536578;">${msg("muviPasswordResetIgnore")}</td>
          </tr>
        </table>
        <!--[if mso]></td></tr></table><![endif]-->
      </td>
    </tr>
  </table>
</body>
</html>
