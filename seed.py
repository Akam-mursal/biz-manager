"""Seed the database with sample data for demo/testing."""
import random
from datetime import date, timedelta

from app import app
from backend.extensions import db
from backend.models import (
    User, Category, Supplier, Customer, Product, Purchase, PurchaseItem,
    Sale, SaleItem, StockMovement, Expense, SupplierPayment, CustomerPayment,
)
from backend.utils import ensure_default_settings


def seed():
    with app.app_context():
        db.create_all()
        ensure_default_settings()

        # Users
        if not User.query.filter_by(username="accountant").first():
            u = User(name="Maria John", username="accountant", role="accountant")
            u.set_password("pass123")
            db.session.add(u)
        if not User.query.filter_by(username="cashier").first():
            u = User(name="Juma Bakari", username="cashier", role="cashier")
            u.set_password("pass123")
            db.session.add(u)
        if not User.query.filter_by(username="store").first():
            u = User(name="Amina Said", username="store", role="storekeeper")
            u.set_password("pass123")
            db.session.add(u)
        db.session.flush()

        # Categories
        cats = ["Chakula", "Vinywaji", "Vifaa vya Nyumba", "Elektroniki", "Mavazi"]
        cat_objs = {}
        for c in cats:
            obj = Category.query.filter_by(name=c).first()
            if not obj:
                obj = Category(name=c)
                db.session.add(obj)
                db.session.flush()
            cat_objs[c] = obj

        # Suppliers
        supp_data = [
            ("Karibu Wholesalers", "+255 712 000 001"),
            ("Mombasa Traders", "+255 713 000 002"),
            ("Dar Imports Ltd", "+255 714 000 003"),
        ]
        supp_objs = []
        for name, phone in supp_data:
            s = Supplier.query.filter_by(name=name).first()
            if not s:
                s = Supplier(name=name, phone=phone)
                db.session.add(s)
                db.session.flush()
            supp_objs.append(s)

        # Customers
        cust_data = [
            ("John Mwangi", "+255 715 100 001"),
            ("Fatma Ali", "+255 716 200 002"),
            ("Peter Massawe", "+255 717 300 003"),
            ("Grace Mushi", "+255 718 400 004"),
        ]
        cust_objs = []
        for name, phone in cust_data:
            c = Customer.query.filter_by(name=name).first()
            if not c:
                c = Customer(name=name, phone=phone)
                db.session.add(c)
                db.session.flush()
            cust_objs.append(c)

        # Products
        prod_data = [
            ("Mchele (Kilo 25)", "MCH-25", "Chakula", 45000, 55000, 40, 10),
            ("Sukari (Kilo 50)", "SUK-50", "Chakula", 110000, 135000, 25, 8),
            ("Unga wa Ngano (Kilo 25)", "UNG-25", "Chakula", 38000, 48000, 30, 10),
            ("Mafuta ya Kupikia (Lita 20)", "MAF-20", "Chakula", 60000, 75000, 20, 5),
            ("Coca Cola (Crate 24)", "COC-24", "Vinywaji", 18000, 24000, 50, 15),
            ("Maji ya Kunywa (Crate 12)", "MAJ-12", "Vinywaji", 5000, 8000, 60, 20),
            ("Sabuni ya Kufulia (Dozen)", "SAB-12", "Vifaa vya Nyumba", 15000, 22000, 35, 10),
            ("Betri za Simu", "BET-01", "Elektroniki", 8000, 15000, 100, 20),
            ("Kanga (Pair)", "KAN-01", "Mavazi", 12000, 20000, 45, 10),
            ("Viatu vya Ngozi", "VIA-01", "Mavazi", 35000, 55000, 15, 5),
        ]
        prod_objs = []
        for name, sku, cat, buy, sell, qty, reorder in prod_data:
            p = Product.query.filter_by(sku=sku).first()
            if not p:
                p = Product(
                    name=name, sku=sku, category_id=cat_objs[cat].id,
                    supplier_id=random.choice(supp_objs).id,
                    buying_price=buy, selling_price=sell,
                    quantity=qty, reorder_level=reorder,
                )
                db.session.add(p)
                db.session.flush()
                db.session.add(StockMovement(product_id=p.id, movement_type="in",
                                             quantity=qty, reference="opening",
                                             note="Hisa ya awali"))
            prod_objs.append(p)

        # Purchases (last 3 months)
        if Purchase.query.count() == 0:
            for i in range(8):
                d = date.today() - timedelta(days=random.randint(1, 90))
                supp = random.choice(supp_objs)
                po = Purchase(
                    invoice_number=f"PO-DEMO-{i+1:04d}",
                    supplier_id=supp.id, date=d,
                )
                db.session.add(po)
                db.session.flush()
                subtotal = 0
                for _ in range(random.randint(1, 3)):
                    prod = random.choice(prod_objs)
                    qty = random.randint(5, 20)
                    cost = prod.buying_price
                    subtotal += qty * cost
                    db.session.add(PurchaseItem(purchase_id=po.id, product_id=prod.id,
                                                quantity=qty, unit_cost=cost))
                vat = round(subtotal * 0.18, 2)
                po.subtotal = subtotal
                po.tax_amount = vat
                po.total_amount = subtotal + vat
                paid = po.total_amount if random.random() > 0.4 else round(po.total_amount * random.uniform(0.3, 0.8))
                po.paid_amount = paid
                if paid > 0:
                    db.session.add(SupplierPayment(supplier_id=supp.id, purchase_id=po.id,
                                                    amount=paid, date=d, method="cash"))

        # Sales (last 3 months)
        if Sale.query.count() == 0:
            for i in range(15):
                d = date.today() - timedelta(days=random.randint(0, 90))
                cust = random.choice(cust_objs) if random.random() > 0.3 else None
                sale = Sale(
                    invoice_number=f"INV-DEMO-{i+1:04d}",
                    customer_id=cust.id if cust else None, date=d,
                )
                db.session.add(sale)
                db.session.flush()
                subtotal = 0
                cogs = 0
                for _ in range(random.randint(1, 4)):
                    prod = random.choice(prod_objs)
                    qty = random.randint(1, 10)
                    price = prod.selling_price
                    subtotal += qty * price
                    cogs += qty * prod.buying_price
                    db.session.add(SaleItem(sale_id=sale.id, product_id=prod.id,
                                           quantity=qty, unit_price=price,
                                           cost_price=prod.buying_price))
                discount = round(subtotal * 0.02) if random.random() > 0.7 else 0
                taxable = subtotal - discount
                vat = round(taxable * 0.18, 2)
                sale.subtotal = subtotal
                sale.discount = discount
                sale.tax_amount = vat
                sale.total = taxable + vat
                sale.cogs = cogs
                paid = sale.total if random.random() > 0.3 else round(sale.total * random.uniform(0.4, 0.9))
                sale.paid_amount = paid
                if paid > 0 and cust:
                    db.session.add(CustomerPayment(customer_id=cust.id, sale_id=sale.id,
                                                    amount=paid, date=d, method="cash"))

        # Expenses
        if Expense.query.count() == 0:
            exp_cats = ["Kodi ya Duka", "Umeme", "Mshahara", "Usafiri", "Matengenezo"]
            for i in range(10):
                d = date.today() - timedelta(days=random.randint(0, 90))
                db.session.add(Expense(
                    category=random.choice(exp_cats),
                    description=f"Matumizi #{i+1}",
                    amount=random.randint(20000, 200000),
                    date=d, method=random.choice(["cash", "bank"]),
                ))

        db.session.commit()
        print("Seed complete!")


if __name__ == "__main__":
    seed()
