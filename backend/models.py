from datetime import datetime, date

from werkzeug.security import generate_password_hash, check_password_hash

from .extensions import db


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    # admin | accountant | cashier | storekeeper
    role = db.Column(db.String(20), nullable=False, default="cashier")
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "username": self.username,
            "role": self.role,
            "active": self.active,
        }


class Setting(db.Model):
    __tablename__ = "settings"
    key = db.Column(db.String(50), primary_key=True)
    value = db.Column(db.String(255))


class Supplier(db.Model):
    __tablename__ = "suppliers"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(40))
    email = db.Column(db.String(120))
    address = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "phone": self.phone,
            "email": self.email,
            "address": self.address,
        }


class Customer(db.Model):
    __tablename__ = "customers"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(40))
    email = db.Column(db.String(120))
    address = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "phone": self.phone,
            "email": self.email,
            "address": self.address,
        }


class Category(db.Model):
    __tablename__ = "categories"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)

    def to_dict(self):
        return {"id": self.id, "name": self.name}


class Product(db.Model):
    __tablename__ = "products"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(180), nullable=False)
    sku = db.Column(db.String(80), unique=True)
    barcode = db.Column(db.String(80))
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"))
    supplier_id = db.Column(db.Integer, db.ForeignKey("suppliers.id"))
    buying_price = db.Column(db.Float, default=0)
    selling_price = db.Column(db.Float, default=0)
    quantity = db.Column(db.Float, default=0)
    reorder_level = db.Column(db.Float, default=0)
    expiry_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    category = db.relationship("Category")
    supplier = db.relationship("Supplier")

    @property
    def low_stock(self):
        return self.quantity <= (self.reorder_level or 0)

    @property
    def stock_value(self):
        return (self.quantity or 0) * (self.buying_price or 0)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "sku": self.sku,
            "barcode": self.barcode,
            "category_id": self.category_id,
            "category": self.category.name if self.category else None,
            "supplier_id": self.supplier_id,
            "supplier": self.supplier.name if self.supplier else None,
            "buying_price": self.buying_price,
            "selling_price": self.selling_price,
            "quantity": self.quantity,
            "reorder_level": self.reorder_level,
            "expiry_date": self.expiry_date.isoformat() if self.expiry_date else None,
            "low_stock": self.low_stock,
            "stock_value": self.stock_value,
        }


class StockMovement(db.Model):
    __tablename__ = "stock_movements"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    movement_type = db.Column(db.String(10))  # in | out | adjust
    quantity = db.Column(db.Float, default=0)
    reference = db.Column(db.String(120))
    note = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    product = db.relationship("Product")

    def to_dict(self):
        return {
            "id": self.id,
            "product_id": self.product_id,
            "product": self.product.name if self.product else None,
            "movement_type": self.movement_type,
            "quantity": self.quantity,
            "reference": self.reference,
            "note": self.note,
            "created_at": self.created_at.isoformat(),
        }


class Purchase(db.Model):
    __tablename__ = "purchases"
    id = db.Column(db.Integer, primary_key=True)
    invoice_number = db.Column(db.String(60))
    supplier_id = db.Column(db.Integer, db.ForeignKey("suppliers.id"))
    date = db.Column(db.Date, default=date.today)
    subtotal = db.Column(db.Float, default=0)
    tax_amount = db.Column(db.Float, default=0)  # input VAT
    total_amount = db.Column(db.Float, default=0)
    paid_amount = db.Column(db.Float, default=0)
    note = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    supplier = db.relationship("Supplier")
    items = db.relationship("PurchaseItem", backref="purchase", cascade="all, delete-orphan")

    @property
    def balance(self):
        return (self.total_amount or 0) - (self.paid_amount or 0)

    @property
    def status(self):
        if self.balance <= 0:
            return "paid"
        if (self.paid_amount or 0) > 0:
            return "partial"
        return "unpaid"

    def to_dict(self, with_items=False):
        data = {
            "id": self.id,
            "invoice_number": self.invoice_number,
            "supplier_id": self.supplier_id,
            "supplier": self.supplier.name if self.supplier else None,
            "date": self.date.isoformat() if self.date else None,
            "subtotal": self.subtotal,
            "tax_amount": self.tax_amount,
            "total_amount": self.total_amount,
            "paid_amount": self.paid_amount,
            "balance": self.balance,
            "status": self.status,
            "note": self.note,
        }
        if with_items:
            data["items"] = [i.to_dict() for i in self.items]
        return data


class PurchaseItem(db.Model):
    __tablename__ = "purchase_items"
    id = db.Column(db.Integer, primary_key=True)
    purchase_id = db.Column(db.Integer, db.ForeignKey("purchases.id"))
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"))
    quantity = db.Column(db.Float, default=0)
    unit_cost = db.Column(db.Float, default=0)

    product = db.relationship("Product")

    @property
    def total(self):
        return (self.quantity or 0) * (self.unit_cost or 0)

    def to_dict(self):
        return {
            "id": self.id,
            "product_id": self.product_id,
            "product": self.product.name if self.product else None,
            "quantity": self.quantity,
            "unit_cost": self.unit_cost,
            "total": self.total,
        }


class Sale(db.Model):
    __tablename__ = "sales"
    id = db.Column(db.Integer, primary_key=True)
    invoice_number = db.Column(db.String(60))
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"))
    date = db.Column(db.Date, default=date.today)
    subtotal = db.Column(db.Float, default=0)
    discount = db.Column(db.Float, default=0)
    tax_amount = db.Column(db.Float, default=0)  # output VAT
    total = db.Column(db.Float, default=0)
    cogs = db.Column(db.Float, default=0)
    paid_amount = db.Column(db.Float, default=0)
    note = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    customer = db.relationship("Customer")
    items = db.relationship("SaleItem", backref="sale", cascade="all, delete-orphan")

    @property
    def balance(self):
        return (self.total or 0) - (self.paid_amount or 0)

    @property
    def payment_status(self):
        if self.balance <= 0:
            return "paid"
        if (self.paid_amount or 0) > 0:
            return "partial"
        return "unpaid"

    @property
    def profit(self):
        return (self.subtotal or 0) - (self.discount or 0) - (self.cogs or 0)

    def to_dict(self, with_items=False):
        data = {
            "id": self.id,
            "invoice_number": self.invoice_number,
            "customer_id": self.customer_id,
            "customer": self.customer.name if self.customer else None,
            "date": self.date.isoformat() if self.date else None,
            "subtotal": self.subtotal,
            "discount": self.discount,
            "tax_amount": self.tax_amount,
            "total": self.total,
            "cogs": self.cogs,
            "profit": self.profit,
            "paid_amount": self.paid_amount,
            "balance": self.balance,
            "payment_status": self.payment_status,
            "note": self.note,
        }
        if with_items:
            data["items"] = [i.to_dict() for i in self.items]
        return data


class SaleItem(db.Model):
    __tablename__ = "sale_items"
    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey("sales.id"))
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"))
    quantity = db.Column(db.Float, default=0)
    unit_price = db.Column(db.Float, default=0)
    cost_price = db.Column(db.Float, default=0)  # snapshot for COGS

    product = db.relationship("Product")

    @property
    def total(self):
        return (self.quantity or 0) * (self.unit_price or 0)

    def to_dict(self):
        return {
            "id": self.id,
            "product_id": self.product_id,
            "product": self.product.name if self.product else None,
            "quantity": self.quantity,
            "unit_price": self.unit_price,
            "cost_price": self.cost_price,
            "total": self.total,
        }


class SupplierPayment(db.Model):
    __tablename__ = "supplier_payments"
    id = db.Column(db.Integer, primary_key=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey("suppliers.id"))
    purchase_id = db.Column(db.Integer, db.ForeignKey("purchases.id"), nullable=True)
    amount = db.Column(db.Float, default=0)
    date = db.Column(db.Date, default=date.today)
    method = db.Column(db.String(20), default="cash")  # cash | bank
    note = db.Column(db.String(255))

    supplier = db.relationship("Supplier")

    def to_dict(self):
        return {
            "id": self.id,
            "supplier_id": self.supplier_id,
            "supplier": self.supplier.name if self.supplier else None,
            "purchase_id": self.purchase_id,
            "amount": self.amount,
            "date": self.date.isoformat() if self.date else None,
            "method": self.method,
            "note": self.note,
        }


class CustomerPayment(db.Model):
    __tablename__ = "customer_payments"
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"))
    sale_id = db.Column(db.Integer, db.ForeignKey("sales.id"), nullable=True)
    amount = db.Column(db.Float, default=0)
    date = db.Column(db.Date, default=date.today)
    method = db.Column(db.String(20), default="cash")  # cash | bank
    note = db.Column(db.String(255))

    customer = db.relationship("Customer")

    def to_dict(self):
        return {
            "id": self.id,
            "customer_id": self.customer_id,
            "customer": self.customer.name if self.customer else None,
            "sale_id": self.sale_id,
            "amount": self.amount,
            "date": self.date.isoformat() if self.date else None,
            "method": self.method,
            "note": self.note,
        }


class Expense(db.Model):
    __tablename__ = "expenses"
    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(80))
    description = db.Column(db.String(255))
    amount = db.Column(db.Float, default=0)
    date = db.Column(db.Date, default=date.today)
    method = db.Column(db.String(20), default="cash")  # cash | bank

    def to_dict(self):
        return {
            "id": self.id,
            "category": self.category,
            "description": self.description,
            "amount": self.amount,
            "date": self.date.isoformat() if self.date else None,
            "method": self.method,
        }


class AuditLog(db.Model):
    __tablename__ = "audit_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    username = db.Column(db.String(80))
    action = db.Column(db.String(120))
    entity = db.Column(db.String(60))
    entity_id = db.Column(db.Integer)
    detail = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "action": self.action,
            "entity": self.entity,
            "entity_id": self.entity_id,
            "detail": self.detail,
            "created_at": self.created_at.isoformat(),
        }
