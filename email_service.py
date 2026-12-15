import os
from flask import current_app, render_template_string
from flask_mail import Message
from extensions import mail

ORDER_EMAIL_TEMPLATE_BUSINESS = """
New Order Received - Pels Stores
================================

Order ID: {{ order.id }}
Date: {{ order.created_at }}
Status: {{ order.status }}

Customer Information:
---------------------
Name: {{ order.customer_name }}
Email: {{ order.email }}
Phone: {{ order.phone or 'N/A' }}
Shipping Address: {{ order.shipping_address }}
Notes: {{ order.notes or 'None' }}

Items Ordered:
--------------
{% for item in order.items %}
- {{ item.product_name_snapshot }} (x{{ item.quantity }}) @ ${{ '%.2f'|format(item.unit_price) }} = ${{ '%.2f'|format(item.line_total) }}
{% endfor %}

Summary:
--------
Subtotal: ${{ '%.2f'|format(order.subtotal) }}
Discount: ${{ '%.2f'|format(order.discount_total) }}
Total: ${{ '%.2f'|format(order.total) }}

Please process this order promptly.
"""

ORDER_EMAIL_TEMPLATE_CUSTOMER = """
Thank you for your order at Pels Stores!

Order ID: {{ order.id }}
Date: {{ order.created_at }}

Hi {{ order.customer_name }},

We have received your order and will process it shortly.

Items:
{% for item in order.items %}
- {{ item.product_name_snapshot }} (x{{ item.quantity }}) @ ${{ '%.2f'|format(item.unit_price) }} = ${{ '%.2f'|format(item.line_total) }}
{% endfor %}

Total: ${{ '%.2f'|format(order.total) }}
Shipping to: {{ order.shipping_address }}

We will contact you at {{ order.email }} or {{ order.phone }} for delivery updates.

Thank you for shopping with Pels Stores!

View your order: {{ order_url if order_url is defined else '' }}
My orders: {{ my_orders_url if my_orders_url is defined else '' }}
"""

# --- HTML Atelier templates (inline, email-safe, dark) ---
ORDER_HTML_TEMPLATE_BUSINESS = """<!doctype html>
<html><head><meta charset="utf-8"><meta name="color-scheme" content="dark light"><meta name="supported-color-schemes" content="dark light"></head>
<body style="margin:0; padding:0; background:#140a1a;">
<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="background:#140a1a; padding:24px 0;">
<tr><td align="center">
<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="640" style="max-width:640px; width:100%; background:#1d1024; border:1px solid rgba(242,203,7,0.22); border-radius:2px; overflow:hidden;">
<tr><td style="height:1px; line-height:1px; background:linear-gradient(90deg, rgba(242,203,7,0.22), transparent); font-size:0;">&nbsp;</td></tr>
<tr><td style="padding:28px 28px 0;">
  <div style="font-family: 'IBM Plex Mono', monospace; font-size:11px; letter-spacing:0.16em; text-transform:uppercase; color:#a9902f; display:flex; align-items:center; gap:10px;">
    <span style="display:inline-block; width:20px; height:1px; background:#a9902f; vertical-align:middle;"></span> Pels Store — Atelier No.VIII
  </div>
  <h1 style="margin:14px 0 6px; font-family: Georgia, 'Fraunces', serif; font-weight:400; font-size:24px; line-height:1.2; color:#f4eee1;">New order <span style="color:#f2cb07;">#{{ order.id }}</span> — action required</h1>
  <p style="margin:0; font-family: Inter, Arial, sans-serif; font-size:13px; line-height:1.6; color:#a698b4;">Order placed {{ order.created_at.strftime('%Y-%m-%d %H:%M') if order.created_at else '' }} • Status <span style="display:inline-block; background:#f2cb07; color:#140a1a; padding:3px 8px; border-radius:20px; font-family: 'IBM Plex Mono', monospace; font-size:11px; font-weight:700; text-transform:uppercase;">{{ order.status }}</span></p>
</td></tr>
<tr><td style="padding:20px 28px 0;">
  <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="border:1px solid rgba(242,203,7,0.22); border-radius:2px; overflow:hidden;">
    <tr><td style="background:#241330; padding:12px 14px; font-family:'IBM Plex Mono', monospace; font-size:10.5px; letter-spacing:0.10em; text-transform:uppercase; color:#a9902f;">Customer</td></tr>
    <tr><td style="padding:14px; font-family: Inter, Arial, sans-serif; font-size:13px; line-height:1.7; color:#f4eee1;">
      <strong>{{ order.customer_name }}</strong> &nbsp;<span style="color:#a698b4;">{{ order.email }}</span><br>
      <span style="color:#7d7189; font-family:'IBM Plex Mono', monospace; font-size:11px;">Phone:</span> <span style="color:#f4eee1;">{{ order.phone or '—' }}</span><br>
      <span style="color:#7d7189; font-family:'IBM Plex Mono', monospace; font-size:11px;">Ship to:</span> <span style="color:#a698b4;">{{ order.shipping_address }}</span><br>
      {% if order.notes %}<span style="color:#7d7189; font-family:'IBM Plex Mono', monospace; font-size:11px;">Notes:</span> <span style="color:#a698b4;">{{ order.notes }}</span>{% endif %}
    </td></tr>
  </table>
</td></tr>
<tr><td style="padding:18px 28px 0;">
  <div style="font-family:'IBM Plex Mono', monospace; font-size:10.5px; letter-spacing:0.10em; text-transform:uppercase; color:#a9902f; margin-bottom:8px;">Items ordered</div>
  <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="border:1px solid rgba(242,203,7,0.22); border-radius:2px; border-collapse:collapse;">
    <tr style="background:#241330;"><th align="left" style="padding:10px 12px; font-family:'IBM Plex Mono', monospace; font-size:10.5px; color:#a9902f; border-bottom:1px solid rgba(242,203,7,0.22);">Product</th><th align="center" style="padding:10px 12px; font-family:'IBM Plex Mono', monospace; font-size:10.5px; color:#a9902f; border-bottom:1px solid rgba(242,203,7,0.22);">Qty</th><th align="right" style="padding:10px 12px; font-family:'IBM Plex Mono', monospace; font-size:10.5px; color:#a9902f; border-bottom:1px solid rgba(242,203,7,0.22);">Unit</th><th align="right" style="padding:10px 12px; font-family:'IBM Plex Mono', monospace; font-size:10.5px; color:#a9902f; border-bottom:1px solid rgba(242,203,7,0.22);">Line</th></tr>
    {% for item in order.items %}
    <tr><td style="padding:10px 12px; font-family: Inter, Arial, sans-serif; font-size:13px; color:#f4eee1; border-bottom:1px solid rgba(242,203,7,0.12);">{{ item.product_name_snapshot }}</td><td align="center" style="padding:10px 12px; font-family:'IBM Plex Mono', monospace; font-size:12px; color:#a698b4; border-bottom:1px solid rgba(242,203,7,0.12);">{{ item.quantity }}</td><td align="right" style="padding:10px 12px; font-family:'IBM Plex Mono', monospace; font-size:12px; color:#a698b4; border-bottom:1px solid rgba(242,203,7,0.12);">${{ '%.2f'|format(item.unit_price) }}</td><td align="right" style="padding:10px 12px; font-family:'IBM Plex Mono', monospace; font-size:12px; color:#f2cb07; font-weight:700; border-bottom:1px solid rgba(242,203,7,0.12);">${{ '%.2f'|format(item.line_total) }}</td></tr>
    {% endfor %}
    <tr><td colspan="3" align="right" style="padding:10px 12px; font-family:'IBM Plex Mono', monospace; font-size:11px; color:#7d7189;">Subtotal</td><td align="right" style="padding:10px 12px; font-family:'IBM Plex Mono', monospace; font-size:12px; color:#a698b4;">${{ '%.2f'|format(order.subtotal) }}</td></tr>
    <tr><td colspan="3" align="right" style="padding:6px 12px; font-family:'IBM Plex Mono', monospace; font-size:11px; color:#7d7189;">Discount</td><td align="right" style="padding:6px 12px; font-family:'IBM Plex Mono', monospace; font-size:11px; color:#6aa68a;">- ${{ '%.2f'|format(order.discount_total) }}</td></tr>
    <tr><td colspan="3" align="right" style="padding:10px 12px; font-family:'IBM Plex Mono', monospace; font-size:11px; letter-spacing:0.06em; text-transform:uppercase; color:#f4eee1; border-top:1px solid rgba(242,203,7,0.22);">Total</td><td align="right" style="padding:10px 12px; font-family: Georgia, serif; font-size:16px; color:#f2cb07; border-top:1px solid rgba(242,203,7,0.22);">${{ '%.2f'|format(order.total) }}</td></tr>
  </table>
</td></tr>
<tr><td style="padding:18px 28px 28px; text-align:center;">
  <a href="{{ admin_url }}" style="display:inline-block; background:#f2cb07; color:#140a1a; text-decoration:none; font-family:'IBM Plex Mono', monospace; font-size:11px; font-weight:700; letter-spacing:0.06em; text-transform:uppercase; padding:12px 22px; border-radius:2px;">View order in admin →</a>
  <p style="margin:12px 0 0; font-family:'IBM Plex Mono', monospace; font-size:11px; color:#7d7189;">Or reply directly to {{ order.email }} — reply-to is set.</p>
</td></tr>
<tr><td style="border-top:1px solid rgba(242,203,7,0.22); padding:14px 28px; text-align:center; font-family:'IBM Plex Mono', monospace; font-size:10px; color:#7d7189;">Pel's Store — Atelier No.VIII • 14 Vellum Lane, London EC1 • Mon–Sat 9:00–19:00 GMT</td></tr>
</table>
</td></tr></table>
</body></html>"""

ORDER_HTML_TEMPLATE_CUSTOMER = """<!doctype html>
<html><head><meta charset="utf-8"><meta name="color-scheme" content="dark light"><meta name="supported-color-schemes" content="dark light"></head>
<body style="margin:0; padding:0; background:#140a1a;">
<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="background:#140a1a; padding:24px 0;">
<tr><td align="center">
<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="640" style="max-width:640px; width:100%; background:#1d1024; border:1px solid rgba(242,203,7,0.22); border-radius:2px; overflow:hidden;">
<tr><td style="height:1px; line-height:1px; background:linear-gradient(90deg, rgba(242,203,7,0.22), transparent); font-size:0;">&nbsp;</td></tr>
<tr><td align="center" style="padding:28px 28px 0;">
  <table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr><td align="center" style="width:64px; height:64px; background:#140a1a; border:1px solid rgba(242,203,7,0.22); border-radius:50%; text-align:center; vertical-align:middle;">
    <span style="font-size:22px; line-height:64px; color:#f2cb07;">✓</span>
  </td></tr></table>
  <!-- line-drawn circle+check fallback as SVG would be stripped in some clients; text ✓ in gold circle mimics admin-empty-icon -->
  <div style="margin-top:16px; font-family:'IBM Plex Mono', monospace; font-size:11px; letter-spacing:0.16em; text-transform:uppercase; color:#a9902f;">Order confirmed</div>
  <h1 style="margin:10px 0 8px; font-family: Georgia, 'Fraunces', serif; font-weight:400; font-size:24px; color:#f4eee1;">Thank you, {{ order.customer_name }} — order <span style="color:#f2cb07;">#{{ order.id }}</span></h1>
  <p style="margin:0; font-family: Inter, Arial, sans-serif; font-size:13.5px; line-height:1.7; color:#a698b4; max-width:36em;">We’ve received your order and will soon prepare your package. You’ll get a confirmation and shipping update at <strong style="color:#f4eee1;">{{ order.email }}</strong>{% if order.phone %} or {{ order.phone }}{% endif %}.</p>
</td></tr>
<tr><td style="padding:20px 28px 0;">
  <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="border:1px solid rgba(242,203,7,0.22); border-radius:2px; overflow:hidden;">
    <tr><td style="background:#241330; padding:12px 14px; font-family:'IBM Plex Mono', monospace; font-size:10.5px; letter-spacing:0.10em; text-transform:uppercase; color:#a9902f;">Your order — #{{ order.id }} • {{ order.created_at.strftime('%Y-%m-%d %H:%M') if order.created_at else '' }}</td></tr>
    <tr><td style="padding:14px;">
      {% for item in order.items %}
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="margin-bottom:8px; border-bottom:1px solid rgba(242,203,7,0.12); padding-bottom:8px;"><tr>
        <td style="font-family: Inter, Arial, sans-serif; font-size:13px; color:#f4eee1; padding:6px 0;">{{ item.product_name_snapshot }} <span style="font-family:'IBM Plex Mono', monospace; font-size:11px; color:#7d7189;">× {{ item.quantity }}</span></td>
        <td align="right" style="font-family:'IBM Plex Mono', monospace; font-size:12px; color:#a698b4; padding:6px 0;">${{ '%.2f'|format(item.line_total) }}</td>
      </tr></table>
      {% endfor %}
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="margin-top:10px;">
        <tr><td style="font-family:'IBM Plex Mono', monospace; font-size:11px; color:#7d7189; padding:6px 0;">Shipping to</td><td align="right" style="font-family: Inter, Arial, sans-serif; font-size:12px; color:#a698b4; padding:6px 0; max-width:220px;">{{ order.shipping_address }}</td></tr>
        <tr><td style="font-family:'IBM Plex Mono', monospace; font-size:11px; letter-spacing:0.06em; text-transform:uppercase; color:#f4eee1; padding:10px 0; border-top:1px solid rgba(242,203,7,0.22);">Total</td><td align="right" style="font-family: Georgia, serif; font-size:18px; color:#f2cb07; padding:10px 0; border-top:1px solid rgba(242,203,7,0.22);">${{ '%.2f'|format(order.total) }}</td></tr>
      </table>
    </td></tr>
  </table>
</td></tr>
<tr><td align="center" style="padding:18px 28px 6px;">
  <a href="{{ order_url }}" style="display:inline-block; background:#f2cb07; color:#140a1a; text-decoration:none; font-family:'IBM Plex Mono', monospace; font-size:11px; font-weight:700; letter-spacing:0.06em; text-transform:uppercase; padding:12px 22px; border-radius:2px; margin:4px;">View your order →</a>
  <a href="{{ my_orders_url }}" style="display:inline-block; background:transparent; border:1px solid rgba(178,79,230,0.28); color:#a698b4; text-decoration:none; font-family:'IBM Plex Mono', monospace; font-size:11px; font-weight:700; letter-spacing:0.06em; text-transform:uppercase; padding:11px 18px; border-radius:2px; margin:4px;">My orders</a>
</td></tr>
<tr><td style="padding:6px 28px 28px; text-align:center; font-family: Inter, Arial, sans-serif; font-size:12px; line-height:1.6; color:#a698b4;">
  Questions? Reply to this email — it goes directly to the atelier.<br>
  <span style="font-family:'IBM Plex Mono', monospace; font-size:10px; color:#7d7189;">14 Vellum Lane, London EC1 • Mon–Sat 9:00–19:00 GMT</span>
</td></tr>
</table>
</td></tr></table>
</body></html>"""

INQUIRY_EMAIL_TEMPLATE = """
New Product Inquiry — Pel's Store Atelier
==========================================

Product: {{ inquiry.product.name if inquiry.product else 'Deleted product' }} (ID: {{ inquiry.product_id }})
Product link: {{ product_url }}
Date: {{ inquiry.created_at }}

From:
-----
Name: {{ inquiry.name }}
Email: {{ inquiry.email or '—' }}
WhatsApp: {{ inquiry.whatsapp or '—' }}
{% if inquiry.user %}Linked user: #{{ inquiry.user.id }} — {{ inquiry.user.email }}{% endif %}

Question:
---------
{{ inquiry.question }}

— View in admin: {{ admin_url }}
"""

def send_inquiry_email(inquiry):
    business_email = current_app.config.get('BUSINESS_EMAIL')
    default_sender = current_app.config.get('MAIL_DEFAULT_SENDER')
    mail_server = current_app.config.get('MAIL_SERVER')
    # build urls best-effort
    try:
        from flask import url_for
        product_url = url_for('public.product_detail', slug=inquiry.product.slug, _external=True) if inquiry.product else '—'
        admin_url = url_for('admin.inquiry_detail', qid=inquiry.id, _external=True)
    except Exception:
        product_url = f"product_id={inquiry.product_id}"
        admin_url = f"inquiry_id={inquiry.id}"
    body = render_template_string(INQUIRY_EMAIL_TEMPLATE, inquiry=inquiry, product_url=product_url, admin_url=admin_url)
    # stub
    try:
        emails_dir = os.path.join(current_app.root_path, 'instance', 'sent_emails')
        os.makedirs(emails_dir, exist_ok=True)
        with open(os.path.join(emails_dir, f'inquiry_{inquiry.id}.txt'), 'w') as f:
            f.write(f"To: {business_email}\nFrom: {default_sender}\nSubject: New inquiry #{inquiry.id} — {inquiry.product.name if inquiry.product else 'product'} — {inquiry.name}\n\n{body}")
    except Exception as e:
        current_app.logger.error(f"Failed to write inquiry stub: {e}")
    if not mail_server or not current_app.config.get('MAIL_USERNAME'):
        current_app.logger.info(f"[DEV STUB] Inquiry {inquiry.id} written to sent_emails")
        return True
    try:
        msg = Message(
            subject=f"New inquiry #{inquiry.id} — {inquiry.product.name if inquiry.product else 'product'} — {inquiry.name}",
            recipients=[business_email],
            body=body,
            sender=default_sender,
            reply_to=inquiry.email if inquiry.email else None
        )
        mail.send(msg)
        return True
    except Exception as e:
        current_app.logger.error(f"Inquiry email failed: {e}")
        return False

def send_order_emails(order):
    business_email = current_app.config.get('BUSINESS_EMAIL')
    default_sender = current_app.config.get('MAIL_DEFAULT_SENDER')
    mail_server = current_app.config.get('MAIL_SERVER')

    # Build URLs best-effort for HTML CTAs
    try:
        from flask import url_for
        admin_url = url_for('admin.order_detail', oid=order.id, _external=True)
        order_url = url_for('checkout.order_detail', order_id=order.id, _external=True)
        my_orders_url = url_for('checkout.my_orders', _external=True)
    except Exception:
        admin_url = f"order_id={order.id}"
        order_url = f"order_id={order.id}"
        my_orders_url = "my-orders"

    # Distinct bodies — explicit variables, never swapped
    business_body_plain = render_template_string(ORDER_EMAIL_TEMPLATE_BUSINESS, order=order)
    customer_body_plain = render_template_string(ORDER_EMAIL_TEMPLATE_CUSTOMER, order=order, order_url=order_url, my_orders_url=my_orders_url)
    business_body_html = render_template_string(ORDER_HTML_TEMPLATE_BUSINESS, order=order, admin_url=admin_url)
    customer_body_html = render_template_string(ORDER_HTML_TEMPLATE_CUSTOMER, order=order, order_url=order_url, my_orders_url=my_orders_url)

    # Safety: ensure they are distinct
    if business_body_plain == customer_body_plain:
        current_app.logger.error(f"Order {order.id} email bodies unexpectedly identical — rendering error")

    business_subject = f"[Pels Atelier] New order #{order.id} — {order.customer_name} — ${order.total:.2f} (action required)"
    customer_subject = f"[Pels Atelier] Order confirmed #{order.id} — your package is coming"

    # Always write to instance/sent_emails for dev verification (plain + HTML marker)
    try:
        emails_dir = os.path.join(current_app.root_path, 'instance', 'sent_emails')
        os.makedirs(emails_dir, exist_ok=True)
        with open(os.path.join(emails_dir, f'order_{order.id}_business.txt'), 'w') as f:
            f.write(f"To: {business_email}\nFrom: {default_sender}\nReply-To: {order.email}\nSubject: {business_subject}\n\n{business_body_plain}\n\n---HTML---\n{business_body_html}")
        with open(os.path.join(emails_dir, f'order_{order.id}_customer.txt'), 'w') as f:
            f.write(f"To: {order.email}\nFrom: {default_sender}\nReply-To: {business_email}\nSubject: {customer_subject}\n\n{customer_body_plain}\n\n---HTML---\n{customer_body_html}")
    except Exception as e:
        current_app.logger.error(f"Failed to write email stub: {e}")

    # If mail not configured, stub only
    if not mail_server or not current_app.config.get('MAIL_USERNAME'):
        current_app.logger.info(f"[DEV STUB] Emails written to instance/sent_emails for order {order.id} business->{business_email} {len(business_body_plain)} customer->{order.email} {len(customer_body_plain)}")
        print(f"[EMAIL STUB] Business email for order {order.id} -> {business_email} subject={business_subject}")
        print(business_body_plain[:500])
        print(f"[EMAIL STUB] Customer email for order {order.id} -> {order.email} subject={customer_subject}")
        print(customer_body_plain[:500])
        return True

    try:
        msg_business = Message(
            subject=business_subject,
            recipients=[business_email],
            body=business_body_plain,
            html=business_body_html,
            sender=default_sender,
            reply_to=order.email
        )
        mail.send(msg_business)
        current_app.logger.info(f"Order {order.id} business email sent to {business_email}")

        msg_customer = Message(
            subject=customer_subject,
            recipients=[order.email],
            body=customer_body_plain,
            html=customer_body_html,
            sender=default_sender,
            reply_to=business_email
        )
        mail.send(msg_customer)
        current_app.logger.info(f"Order {order.id} customer email sent to {order.email}")
        return True
    except Exception as e:
        current_app.logger.error(f"Email sending failed for order {order.id}: {e}")
        # don't fail order because email failed
        return False
