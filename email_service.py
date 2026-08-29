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
"""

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

    business_body = render_template_string(ORDER_EMAIL_TEMPLATE_BUSINESS, order=order)
    customer_body = render_template_string(ORDER_EMAIL_TEMPLATE_CUSTOMER, order=order)

    # Always write to instance/sent_emails for dev verification
    try:
        emails_dir = os.path.join(current_app.root_path, 'instance', 'sent_emails')
        os.makedirs(emails_dir, exist_ok=True)
        with open(os.path.join(emails_dir, f'order_{order.id}_business.txt'), 'w') as f:
            f.write(f"To: {business_email}\nFrom: {default_sender}\nSubject: New Order #{order.id} - {order.customer_name}\n\n{business_body}")
        with open(os.path.join(emails_dir, f'order_{order.id}_customer.txt'), 'w') as f:
            f.write(f"To: {order.email}\nFrom: {default_sender}\nSubject: Order Confirmation #{order.id} - Pels Stores\n\n{customer_body}")
    except Exception as e:
        current_app.logger.error(f"Failed to write email stub: {e}")

    # If mail not configured, stub only
    if not mail_server or not current_app.config.get('MAIL_USERNAME'):
        current_app.logger.info(f"[DEV STUB] Emails written to instance/sent_emails for order {order.id}")
        print(f"[EMAIL STUB] Business email for order {order.id} -> {business_email}")
        print(business_body)
        print(f"[EMAIL STUB] Customer email for order {order.id} -> {order.email}")
        print(customer_body)
        return True

    try:
        msg_business = Message(
            subject=f"New Order #{order.id} - {order.customer_name}",
            recipients=[business_email],
            body=business_body,
            sender=default_sender
        )
        mail.send(msg_business)

        msg_customer = Message(
            subject=f"Order Confirmation #{order.id} - Pels Stores",
            recipients=[order.email],
            body=customer_body,
            sender=default_sender
        )
        mail.send(msg_customer)
        return True
    except Exception as e:
        current_app.logger.error(f"Email sending failed: {e}")
        # don't fail order because email failed
        return False
