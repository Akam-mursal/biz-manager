import io
from datetime import date, datetime

from flask import Blueprint, request, send_file
from flask_jwt_extended import jwt_required
from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
)
from reportlab.lib.styles import getSampleStyleSheet

from ..models import Product, Sale, Expense
from ..utils import get_setting
from .finance import _profit_figures

bp = Blueprint("reports", __name__, url_prefix="/api/reports")


def _parse_date(value, default):
    if not value:
        return default
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return default


def _range():
    return (_parse_date(request.args.get("from"), date(2000, 1, 1)),
            _parse_date(request.args.get("to"), date.today()))


def _pdf(title, sections):
    """sections: list of (heading, headers_list, rows_list)."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=18 * mm)
    styles = getSampleStyleSheet()
    story = [Paragraph(get_setting("business_name", "My Business"), styles["Title"]),
             Paragraph(title, styles["Heading2"]),
             Paragraph(f"Tarehe: {date.today().isoformat()}", styles["Normal"]),
             Spacer(1, 10)]
    for heading, headers, rows in sections:
        story.append(Paragraph(heading, styles["Heading3"]))
        data = [headers] + rows if headers else rows
        t = Table(data, repeatRows=1 if headers else 0)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
        ]))
        story.append(t)
        story.append(Spacer(1, 14))
    doc.build(story)
    buf.seek(0)
    return buf


def _excel(sheets):
    """sheets: list of (name, headers, rows)."""
    wb = Workbook()
    wb.remove(wb.active)
    for name, headers, rows in sheets:
        ws = wb.create_sheet(title=name[:31])
        if headers:
            ws.append(headers)
        for r in rows:
            ws.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


@bp.get("/profit-loss.pdf")
@jwt_required()
def profit_loss_pdf():
    start, end = _range()
    p = _profit_figures(start, end)
    cur = get_setting("currency", "TSh")
    rows = [
        ["Mauzo (Gross Sales)", f"{p['gross_sales']:,.2f} {cur}"],
        ["Punguzo (Discounts)", f"-{p['discounts']:,.2f} {cur}"],
        ["Mauzo Halisi (Net Sales)", f"{p['net_sales']:,.2f} {cur}"],
        ["Gharama za Bidhaa (COGS)", f"-{p['cogs']:,.2f} {cur}"],
        ["Faida Ghafi (Gross Profit)", f"{p['gross_profit']:,.2f} {cur}"],
        ["Matumizi (Expenses)", f"-{p['expenses']:,.2f} {cur}"],
        ["Kodi (Net Tax)", f"-{p['net_tax']:,.2f} {cur}"],
        ["Faida Halisi (Net Profit)", f"{p['net_profit']:,.2f} {cur}"],
        ["Margin", f"{p['profit_margin']:.2f}%"],
    ]
    buf = _pdf(f"Profit & Loss ({start} hadi {end})",
               [("Taarifa ya Faida na Hasara", ["Kipengele", "Kiasi"], rows)])
    return send_file(buf, mimetype="application/pdf", as_attachment=True,
                     download_name="profit-loss.pdf")


@bp.get("/profit-loss.xlsx")
@jwt_required()
def profit_loss_xlsx():
    start, end = _range()
    p = _profit_figures(start, end)
    rows = [[k, v] for k, v in p.items()]
    buf = _excel([("Profit & Loss", ["Metric", "Value"], rows)])
    return send_file(buf, as_attachment=True, download_name="profit-loss.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@bp.get("/inventory.pdf")
@jwt_required()
def inventory_pdf():
    products = Product.query.order_by(Product.name).all()
    rows = [[p.name, p.sku or "-", f"{p.quantity:g}", f"{p.buying_price:,.0f}",
             f"{p.selling_price:,.0f}", f"{p.stock_value:,.0f}"] for p in products]
    headers = ["Bidhaa", "SKU", "Idadi", "Bei ya Kununua", "Bei ya Kuuza", "Thamani"]
    buf = _pdf("Ripoti ya Bohari (Inventory)",
               [("Bidhaa zote", headers, rows or [["Hakuna bidhaa", "", "", "", "", ""]])])
    return send_file(buf, mimetype="application/pdf", as_attachment=True,
                     download_name="inventory.pdf")


@bp.get("/inventory.xlsx")
@jwt_required()
def inventory_xlsx():
    products = Product.query.order_by(Product.name).all()
    rows = [[p.name, p.sku, p.category.name if p.category else "", p.quantity,
             p.reorder_level, p.buying_price, p.selling_price, p.stock_value]
            for p in products]
    headers = ["Name", "SKU", "Category", "Qty", "Reorder", "Buy", "Sell", "Value"]
    buf = _excel([("Inventory", headers, rows)])
    return send_file(buf, as_attachment=True, download_name="inventory.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@bp.get("/sales.xlsx")
@jwt_required()
def sales_xlsx():
    start, end = _range()
    sales = Sale.query.filter(Sale.date >= start, Sale.date <= end).all()
    rows = [[s.invoice_number, s.date.isoformat() if s.date else "",
             s.customer.name if s.customer else "", s.subtotal, s.discount,
             s.tax_amount, s.total, s.paid_amount, s.balance, s.payment_status]
            for s in sales]
    headers = ["Invoice", "Date", "Customer", "Subtotal", "Discount", "Tax",
               "Total", "Paid", "Balance", "Status"]
    buf = _excel([("Sales", headers, rows)])
    return send_file(buf, as_attachment=True, download_name="sales.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@bp.get("/cashflow.pdf")
@jwt_required()
def cashflow_pdf():
    start, end = _range()
    from ..models import CustomerPayment, SupplierPayment
    cust = CustomerPayment.query.filter(CustomerPayment.date >= start, CustomerPayment.date <= end).all()
    supp = SupplierPayment.query.filter(SupplierPayment.date >= start, SupplierPayment.date <= end).all()
    exp = Expense.query.filter(Expense.date >= start, Expense.date <= end).all()
    inflow = sum(p.amount for p in cust)
    outflow = sum(p.amount for p in supp) + sum(e.amount for e in exp)
    cur = get_setting("currency", "TSh")
    rows = [
        ["Cash Inflow (malipo ya wateja)", f"{inflow:,.2f} {cur}"],
        ["Cash Outflow (malipo + matumizi)", f"{outflow:,.2f} {cur}"],
        ["Net Cashflow", f"{inflow - outflow:,.2f} {cur}"],
    ]
    buf = _pdf(f"Cashflow ({start} hadi {end})",
               [("Muhtasari wa Fedha", ["Kipengele", "Kiasi"], rows)])
    return send_file(buf, mimetype="application/pdf", as_attachment=True,
                     download_name="cashflow.pdf")
