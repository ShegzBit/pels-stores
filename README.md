# Pels Stores — Online Shopping Center

Flask + SQLite + Session Auth. Purple `#8802c2` + Gold `#f2cb07` theme.

## Features
- **Main page** large Product of the Week hero (auto by sales revenue, admin overrideable), product grid with search / category / price filter / sort / pagination (12/page)
- **Categories** customizable, seeded: Clothings, Home Appliances, Office Ware, Bags, Accessories, School Tools, Electronics, Baby Products, Others — admin can create/rename/delete (delete blocked if products exist)
- **Collapsible sidebar** desktop collapsed 64px ↔ 260px, mobile off-canvas with overlay, localStorage persistence
- **Product details** specs KV table + description + details + gallery (1-5 images), related products, discount badge, stock badge
- **Cart** session cart for guests, DB cart for logged-in (merged on login), qty update, stock validation
- **Checkout** guests must register/login before checkout, collects name/email/phone/address/notes, decrements stock, creates Order + OrderItems, sends structured email (see below), clears cart
- **Orders** saved in DB, customer My Orders + Order Detail, admin Orders list + status update
- **Admin Dashboard** stats, product CRUD (price, discount % + expiry, stock qty, images, specs KV, POTW override with until date), toggle out-of-stock, category management, user/admin creation (first admin `admin@gmail.com / Passw0rd` seeded), order status
- **Email** `instance/sent_emails/order_<id>_business.txt` + `order_<id>_customer.txt` stub always written; if `MAIL_SERVER`/`MAIL_USERNAME` env set, real SMTP via Flask-Mail is sent to `BUSINESS_EMAIL` and customer

## Quickstart — avoid black loading screen
> **Important:** Run with the project's venv, **not** system `python`. `python app.py` (system) lacks `Flask-SQLAlchemy` → server never starts → browser stuck on black loading.

```bash
bash run.sh
# or manually:
.venv/bin/python seed.py        # seeds categories + admin + 10 samples (only if instance/store.db missing)
.venv/bin/python app.py         # http://127.0.0.1:5000  (reloader OFF by default to avoid WSL fork hang)
# alternative port if 5000 busy:
PORT=5001 .venv/bin/python app.py
# legacy reloader (if you need auto-reload):
USE_RELOADER=true .venv/bin/python app.py
```

If you still see black screen:
1. Check terminal shows `Pels Stores starting on http://127.0.0.1:5000` — if ImportError, you used wrong python.
2. `curl -v http://127.0.0.1:5000/health` should return `{"status":"ok"}`
3. Hard refresh `Ctrl+Shift+R`, clear cache, try `http://127.0.0.1:5000` not `localhost` on WSL.
4. `rm instance/store.db && .venv/bin/python seed.py` if DB locked.

Seeded admin: **admin@gmail.com / Passw0rd** (creates other admins at /admin/users).  
Guests can browse, must register at checkout (session-based auth).

## Config
Env vars: `SECRET_KEY`, `DATABASE_URL`, `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_DEFAULT_SENDER`, `BUSINESS_EMAIL`.

## Structure
`app.py` factory, `models.py`, `utils.py` (auth, slug, POTW, cart), `email_service.py`, `routes/` (public, auth, cart, checkout, admin), `templates/` + `static/css/style.css` / `js/main.js`, `seed.py`, `instance/store.db`.

## POTW logic
`utils.get_potw_product()` → admin override (`is_potw_override` + optional `potw_override_until`) else `SUM(OrderItem.qty * unit_price)` revenue descending, then qty, then price. Clears expired override.

## Theming
CSS vars `--purple:#8802c2 --gold:#f2cb07`, purple header/sidebar/hero/buttons/shadows, gold price/badges/CTAs, light `#f8f5ff` content, responsive (900px breakpoint).

## Verification
```bash
.venv/bin/python -c "from app import create_app; print(create_app().url_map)"
# manual: browse /, add cart as guest, register, checkout, check instance/sent_emails, login admin, CRUD products/categories, override POTW
```
