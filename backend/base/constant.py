WELCOME_EMAIL_SUBJECT = "Welcome to Ecommerce App 🎉"

WELCOME_EMAIL_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Welcome</title>
</head>
<body>
    <h2>Hello {{ full_name }},</h2>

    <p>
        Welcome to <strong>Ecommerce App</strong>!<br>
        Your registration was successful.
    </p>

    <p>
        We're excited to have you with us.
    </p>

    <br>
    <p>Thanks & Regards,<br>
    Ecommerce Team</p>
</body>
</html>
"""

ORDER_CONFIRMATION_SUBJECT = "Order Confirmed 🎉 | Order #{{ order_number }}"

ORDER_CONFIRMATION_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#f4f4f4;font-family:Arial,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f4;padding:30px 0;">
  <tr><td align="left" style="padding:0 30px;">
    <table width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;background:#ffffff;border-radius:8px;overflow:hidden;box-shadow:0 2px 12px rgba(0,0,0,0.08);">

      <!-- Header -->
      <tr>
        <td style="background:linear-gradient(135deg,#6366f1,#8b5cf6);padding:28px 32px;text-align:left;">
          <p style="margin:0 0 4px 0;font-size:22px;font-weight:700;color:#ffffff;text-align:left;">&#128722; Order Confirmed!</p>
          <p style="margin:0;font-size:13px;color:#e0e7ff;text-align:left;">Thanks for shopping with us, {{ full_name }}.</p>
        </td>
      </tr>

      <!-- Body -->
      <tr>
        <td style="padding:28px 32px;text-align:left;">

          <p style="margin:0 0 8px 0;font-size:16px;color:#111827;text-align:left;">Hi <strong>{{ full_name }}</strong>,</p>
          <p style="margin:0 0 24px 0;font-size:14px;color:#4b5563;text-align:left;">We&#39;ve received your order and it&#39;s being processed. Here&#39;s a summary of what you ordered:</p>

          <!-- Order Number Box -->
          <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:24px;">
            <tr>
              <td style="background:#f5f3ff;border-left:4px solid #6366f1;padding:12px 16px;text-align:left;">
                <p style="margin:0 0 4px 0;font-size:11px;color:#6b7280;text-transform:uppercase;letter-spacing:1px;text-align:left;">Order Number</p>
                <p style="margin:0;font-size:24px;font-weight:900;color:#4f46e5;letter-spacing:2px;text-align:left;"><strong>#{{ order_number }}</strong></p>
              </td>
            </tr>
          </table>

          <p style="margin:0 0 20px 0;font-size:13px;color:#6b7280;text-align:left;">Order placed on <strong>{{ order_date }}</strong></p>

          <p style="margin:0 0 12px 0;font-size:13px;font-weight:700;color:#374151;text-transform:uppercase;letter-spacing:0.5px;border-bottom:2px solid #e5e7eb;padding-bottom:6px;text-align:left;">Items Ordered</p>

          {{ items_rows }}

          <p style="margin:24px 0 0 0;font-size:14px;color:#4b5563;line-height:1.7;text-align:left;">
            We&#39;ll keep you updated on your order status. If you have any questions or concerns, feel free to reach out to our support team.<br><br>
            Happy Shopping! &#128717;
          </p>

        </td>
      </tr>

      <!-- Footer -->
      <tr>
        <td style="background:#f9fafb;border-top:1px solid #e5e7eb;padding:18px 32px;text-align:left;">
          <p style="margin:0 0 4px 0;font-size:12px;color:#9ca3af;text-align:left;">Thank you for choosing <strong style="color:#6366f1;">Ecommerce App</strong>.</p>
          <p style="margin:0;font-size:12px;color:#9ca3af;text-align:left;">This is an automated email &mdash; please do not reply to this email.</p>
        </td>
      </tr>

    </table>
  </td></tr>
</table>
</body>
</html>
"""
