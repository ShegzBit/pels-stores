from app import create_app
from extensions import db
from models import User, Category, Product, ProductSpec, ProductImage
from utils import slugify

def seed():
    app = create_app()
    with app.app_context():
        db.create_all()

        # Seed categories
        default_cats = [
            ("Clothings", 1),
            ("Home Appliances", 2),
            ("Office Ware", 3),
            ("Bags", 4),
            ("Accessories", 5),
            ("School Tools", 6),
            ("Electronics", 7),
            ("Baby Products", 8),
            ("Others", 9),
        ]
        for name, order in default_cats:
            if not Category.query.filter_by(name=name).first():
                slug = slugify(name)
                db.session.add(Category(name=name, slug=slug, display_order=order))
        db.session.commit()
        print("Categories seeded.")

        # Seed admin
        if not User.query.filter_by(email='admin@gmail.com').first():
            admin = User(email='admin@gmail.com', name='Admin', is_admin=True, phone='000-0000', address='Pels Stores HQ')
            admin.set_password('Passw0rd')
            db.session.add(admin)
            db.session.commit()
            print("Admin seeded: admin@gmail.com / Passw0rd")
        else:
            print("Admin already exists.")

        # Seed sample products if none
        if Product.query.count() == 0:
            cats = {c.name: c for c in Category.query.all()}
            samples = [
                {"name": "Classic Cotton Shirt", "cat": "Clothings", "price": 29.99, "stock": 50, "discount": 10, "desc": "Comfortable 100% cotton shirt for daily wear.", "details": "Sizes: S,M,L,XL. Color: White, Blue. Weight: 200g", "specs": [("Material","Cotton"), ("Fit","Regular"), ("Care","Machine wash")]},
                {"name": "Stainless Steel Blender", "cat": "Home Appliances", "price": 89.99, "stock": 20, "discount": 15, "desc": "Powerful 800W blender for smoothies and soups.", "details": "Capacity: 1.5L, Power: 800W, Weight: 3.5kg", "specs": [("Power","800W"), ("Capacity","1.5L"), ("Warranty","2 years")]},
                {"name": "Ergonomic Office Chair", "cat": "Office Ware", "price": 199.99, "stock": 15, "discount": 0, "desc": "Ergonomic mesh chair with lumbar support.", "details": "Dimensions: 60x60x110cm, Material: Mesh + Steel", "specs": [("Material","Mesh"), ("Weight Capacity","120kg"), ("Adjustable","Yes")]},
                {"name": "Leather Travel Bag", "cat": "Bags", "price": 59.99, "stock": 30, "discount": 20, "desc": "Genuine leather travel bag with multiple compartments.", "details": "Dimensions: 45x30x20cm, Weight: 1.2kg", "specs": [("Material","Leather"), ("Compartments","5"), ("Color","Brown")]},
                {"name": "Wireless Earbuds", "cat": "Electronics", "price": 49.99, "stock": 100, "discount": 5, "desc": "Bluetooth 5.0 earbuds with 20h battery.", "details": "Battery: 20h, Charging: USB-C, Weight: 45g", "specs": [("Bluetooth","5.0"), ("Battery","20h"), ("Waterproof","IPX4")]},
                {"name": "Gold Plated Necklace", "cat": "Accessories", "price": 39.99, "stock": 40, "discount": 0, "desc": "Elegant gold plated necklace for special occasions.", "details": "Length: 45cm, Material: Gold plated", "specs": [("Material","Gold Plated"), ("Length","45cm"), ("Style","Elegant")]},
                {"name": "Complete School Set", "cat": "School Tools", "price": 24.99, "stock": 80, "discount": 12, "desc": "All-in-one school tools kit for students.", "details": "Includes: Pencils, Pens, Ruler, Eraser", "specs": [("Pieces","24"), ("Age","6+"), ("Case","Included")]},
                {"name": "Baby Soft Blanket", "cat": "Baby Products", "price": 19.99, "stock": 60, "discount": 0, "desc": "Ultra soft baby blanket, hypoallergenic.", "details": "Size: 100x75cm, Material: Fleece", "specs": [("Material","Fleece"), ("Size","100x75cm"), ("Washable","Yes")]},
                {"name": "Desk Organizer Wooden", "cat": "Office Ware", "price": 14.99, "stock": 0, "discount": 0, "desc": "Wooden desk organizer for office essentials.", "details": "Dimensions: 30x15x10cm", "specs": [("Material","Wood"), ("Compartments","4")]},
                {"name": "Smartphone Stand", "cat": "Accessories", "price": 9.99, "stock": 120, "discount": 0, "desc": "Adjustable phone stand for desk.", "details": "Compatible: All phones", "specs": [("Material","Aluminum"), ("Adjustable","Yes")]},
            ]
            for s in samples:
                cat = cats.get(s["cat"])
                slug = slugify(s["name"])
                # ensure unique
                base = slug
                i = 1
                while Product.query.filter_by(slug=slug).first():
                    slug = f"{base}-{i}"
                    i+=1
                p = Product(name=s["name"], slug=slug, category_id=cat.id, price=s["price"], stock_quantity=s["stock"], discount_percent=s["discount"], description=s["desc"], details=s["details"])
                db.session.add(p)
                db.session.flush()
                for k,v in s["specs"]:
                    db.session.add(ProductSpec(product_id=p.id, key=k, value=v))
            db.session.commit()
            print(f"Seeded {len(samples)} products.")
        else:
            print("Products already exist, skipping.")

if __name__ == '__main__':
    seed()
