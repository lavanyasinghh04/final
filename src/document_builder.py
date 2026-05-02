"""
Document builder for the Supply Chain RAG system.
Converts database rows into rich natural language documents.

Actual schema:
  products: product_id, product_name, actual_price, selling_price, expiry_date, total_quantity
  customers: customer_id, customer_name, location_id
  locations: location_id, location_name, location_state, location_zip
  suppliers: supplier_id, supplier_name, location_id
  supplies: supplier_id, product_id
  inventory: inventory_id, inventory_name, location_id
  inventory_stocks: inventory_id, product_id, quantity
  orders: order_id, inventory_id, order_date, product_id, selling_price, quantity_ordered
  customer_orders: order_id, customer_id
  purchase_orders: purchase_id, supplier_id, product_id, purchase_quantity, unit_price, order_date, delivery_date
  sales: sale_id, order_id, product_id, sale_quantity, sale_amount, profit_amount
"""

from __future__ import annotations
from typing import List
from langchain_core.documents import Document

try:
    from .db import get_connection
except ImportError:
    from db import get_connection


def _query(sql: str) -> list:
    import sqlite3
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(sql)
        return [dict(row) for row in cur.fetchall()]


# ── Individual table builders ──────────────────────────────────────────────────

def build_product_documents() -> List[Document]:
    rows = _query("""
        SELECT p.product_id, p.product_name, p.actual_price, p.selling_price,
               p.expiry_date, p.total_quantity,
               COALESCE(SUM(s.sale_quantity), 0) AS units_sold,
               COALESCE(SUM(s.profit_amount), 0) AS total_profit,
               COALESCE(SUM(s.sale_amount), 0) AS total_revenue,
               COUNT(DISTINCT s.sale_id) AS total_sales
        FROM products p
        LEFT JOIN sales s ON p.product_id = s.product_id
        GROUP BY p.product_id
    """)
    docs = []
    for r in rows:
        profit_margin = ""
        if r.get("selling_price") and r.get("actual_price"):
            margin_pct = ((r["selling_price"] - r["actual_price"]) / r["actual_price"]) * 100
            profit_margin = f" Margin: {margin_pct:.1f}%."
        content = (
            f"Product ID {r['product_id']}: {r.get('product_name', 'Unknown')}. "
            f"Actual/cost price: ${r.get('actual_price', 0):.2f}. "
            f"Selling price: ${r.get('selling_price', 0):.2f}.{profit_margin} "
            f"Total quantity available: {r.get('total_quantity', 0)}. "
            f"Expiry date: {r.get('expiry_date', 'N/A')}. "
            f"Units sold: {r['units_sold']}. "
            f"Total revenue: ${r['total_revenue']:.2f}. "
            f"Total profit: ${r['total_profit']:.2f}. "
            f"Number of sales transactions: {r['total_sales']}."
        )
        docs.append(Document(page_content=content, metadata={
            "table": "products", "product_id": r["product_id"],
            "product_name": r.get("product_name"), "source": "supply_chain_db"
        }))
    return docs


def build_customer_documents() -> List[Document]:
    rows = _query("""
        SELECT c.customer_id, c.customer_name,
               l.location_name, l.location_state, l.location_zip,
               COUNT(DISTINCT co.order_id) AS total_orders,
               COALESCE(SUM(s.sale_amount), 0) AS total_spent,
               COALESCE(SUM(s.profit_amount), 0) AS total_profit_generated
        FROM customers c
        LEFT JOIN locations l ON c.location_id = l.location_id
        LEFT JOIN customer_orders co ON c.customer_id = co.customer_id
        LEFT JOIN sales s ON co.order_id = s.order_id
        GROUP BY c.customer_id
    """)
    docs = []
    for r in rows:
        content = (
            f"Customer ID {r['customer_id']}: {r.get('customer_name', 'Unknown')}. "
            f"Location: {r.get('location_name', 'N/A')}, {r.get('location_state', 'N/A')} "
            f"(ZIP: {r.get('location_zip', 'N/A')}). "
            f"Total orders placed: {r['total_orders']}. "
            f"Total amount spent: ${r['total_spent']:.2f}. "
            f"Total profit generated for company: ${r['total_profit_generated']:.2f}. "
            f"{'High-value customer.' if r['total_spent'] > 5000 else 'Regular customer.'}"
        )
        docs.append(Document(page_content=content, metadata={
            "table": "customers", "customer_id": r["customer_id"],
            "customer_name": r.get("customer_name"), "source": "supply_chain_db"
        }))
    return docs


def build_supplier_documents() -> List[Document]:
    rows = _query("""
        SELECT s.supplier_id, s.supplier_name,
               l.location_name, l.location_state,
               COUNT(DISTINCT sp.product_id) AS products_supplied,
               COUNT(DISTINCT po.purchase_id) AS total_purchase_orders,
               COALESCE(SUM(po.purchase_quantity), 0) AS total_units_supplied,
               COALESCE(AVG(po.unit_price), 0) AS avg_unit_price
        FROM suppliers s
        LEFT JOIN locations l ON s.location_id = l.location_id
        LEFT JOIN supplies sp ON s.supplier_id = sp.supplier_id
        LEFT JOIN purchase_orders po ON s.supplier_id = po.supplier_id
        GROUP BY s.supplier_id
    """)
    docs = []
    for r in rows:
        content = (
            f"Supplier ID {r['supplier_id']}: {r.get('supplier_name', 'Unknown')}. "
            f"Location: {r.get('location_name', 'N/A')}, {r.get('location_state', 'N/A')}. "
            f"Number of distinct products supplied: {r['products_supplied']}. "
            f"Total purchase orders: {r['total_purchase_orders']}. "
            f"Total units supplied: {r['total_units_supplied']}. "
            f"Average unit price: ${r['avg_unit_price']:.2f}. "
            f"{'Major supplier.' if r['total_units_supplied'] > 500 else 'Regular supplier.'}"
        )
        docs.append(Document(page_content=content, metadata={
            "table": "suppliers", "supplier_id": r["supplier_id"],
            "supplier_name": r.get("supplier_name"), "source": "supply_chain_db"
        }))
    return docs


def build_sales_documents() -> List[Document]:
    rows = _query("""
        SELECT s.sale_id, s.product_id, p.product_name,
               s.sale_quantity, s.sale_amount, s.profit_amount,
               o.order_date
        FROM sales s
        LEFT JOIN products p ON s.product_id = p.product_id
        LEFT JOIN orders o ON s.order_id = o.order_id
        LIMIT 300
    """)
    docs = []
    for r in rows:
        content = (
            f"Sale ID {r['sale_id']}: Product '{r.get('product_name', 'Unknown')}' "
            f"(ID {r['product_id']}). "
            f"Date: {r.get('order_date', 'N/A')}. "
            f"Quantity sold: {r['sale_quantity']}. "
            f"Sale amount: ${r['sale_amount']:.2f}. "
            f"Profit: ${r['profit_amount']:.2f}."
        )
        docs.append(Document(page_content=content, metadata={
            "table": "sales", "sale_id": r["sale_id"], "source": "supply_chain_db"
        }))
    return docs


def build_inventory_documents() -> List[Document]:
    rows = _query("""
        SELECT i.inventory_id, i.inventory_name,
               l.location_name, l.location_state,
               COUNT(DISTINCT ist.product_id) AS products_stocked,
               COALESCE(SUM(ist.quantity), 0) AS total_units
        FROM inventory i
        LEFT JOIN locations l ON i.location_id = l.location_id
        LEFT JOIN inventory_stocks ist ON i.inventory_id = ist.inventory_id
        GROUP BY i.inventory_id
    """)
    docs = []
    for r in rows:
        content = (
            f"Inventory '{r.get('inventory_name', 'Unknown')}' (ID {r['inventory_id']}). "
            f"Location: {r.get('location_name', 'N/A')}, {r.get('location_state', 'N/A')}. "
            f"Stocks {r['products_stocked']} distinct products. "
            f"Total units in stock: {r['total_units']}."
        )
        docs.append(Document(page_content=content, metadata={
            "table": "inventory", "inventory_id": r["inventory_id"], "source": "supply_chain_db"
        }))
    return docs


# ── Summary / analytical documents ────────────────────────────────────────────

def build_top_products_summary() -> List[Document]:
    rows = _query("""
        SELECT p.product_id, p.product_name, p.actual_price, p.selling_price,
               COALESCE(SUM(s.profit_amount), 0) AS total_profit,
               COALESCE(SUM(s.sale_amount), 0) AS total_revenue,
               COALESCE(SUM(s.sale_quantity), 0) AS units_sold
        FROM products p
        LEFT JOIN sales s ON p.product_id = s.product_id
        GROUP BY p.product_id
        ORDER BY total_profit DESC
        LIMIT 20
    """)
    if not rows:
        return []
    lines = ["Top 20 most profitable products ranked by total profit:\n"]
    for i, r in enumerate(rows, 1):
        margin = 0
        if r.get("actual_price") and r["actual_price"] > 0:
            margin = ((r.get("selling_price", 0) - r["actual_price"]) / r["actual_price"]) * 100
        lines.append(
            f"{i}. {r.get('product_name','Unknown')} (ID {r['product_id']}): "
            f"Total profit ${r['total_profit']:.2f}, "
            f"revenue ${r['total_revenue']:.2f}, "
            f"{r['units_sold']} units sold, "
            f"margin {margin:.1f}%."
        )
    return [Document(page_content="\n".join(lines), metadata={
        "type": "summary", "topic": "top_profitable_products", "source": "supply_chain_db"
    })]


def build_top_customers_summary() -> List[Document]:
    rows = _query("""
        SELECT c.customer_id, c.customer_name,
               COUNT(DISTINCT co.order_id) AS total_orders,
               COALESCE(SUM(s.sale_amount), 0) AS total_spent,
               COALESCE(SUM(s.profit_amount), 0) AS profit_generated
        FROM customers c
        LEFT JOIN customer_orders co ON c.customer_id = co.customer_id
        LEFT JOIN sales s ON co.order_id = s.order_id
        GROUP BY c.customer_id
        ORDER BY total_spent DESC
        LIMIT 20
    """)
    if not rows:
        return []
    lines = ["Top 20 customers by total spending:\n"]
    for i, r in enumerate(rows, 1):
        lines.append(
            f"{i}. {r.get('customer_name','Unknown')} (ID {r['customer_id']}): "
            f"${r['total_spent']:.2f} total spent, "
            f"{r['total_orders']} orders, "
            f"${r['profit_generated']:.2f} profit generated."
        )
    return [Document(page_content="\n".join(lines), metadata={
        "type": "summary", "topic": "top_customers", "source": "supply_chain_db"
    })]


def build_top_suppliers_summary() -> List[Document]:
    rows = _query("""
        SELECT s.supplier_id, s.supplier_name,
               COUNT(DISTINCT sp.product_id) AS products_supplied,
               COUNT(DISTINCT po.purchase_id) AS total_orders,
               COALESCE(SUM(po.purchase_quantity), 0) AS total_units
        FROM suppliers s
        LEFT JOIN supplies sp ON s.supplier_id = sp.supplier_id
        LEFT JOIN purchase_orders po ON s.supplier_id = po.supplier_id
        GROUP BY s.supplier_id
        ORDER BY total_units DESC
        LIMIT 20
    """)
    if not rows:
        return []
    lines = ["Top 20 suppliers by total units supplied:\n"]
    for i, r in enumerate(rows, 1):
        lines.append(
            f"{i}. {r.get('supplier_name','Unknown')} (ID {r['supplier_id']}): "
            f"{r['total_units']} units supplied, "
            f"{r['products_supplied']} products, "
            f"{r['total_orders']} purchase orders."
        )
    return [Document(page_content="\n".join(lines), metadata={
        "type": "summary", "topic": "top_suppliers", "source": "supply_chain_db"
    })]


def build_all_documents(include_enriched: bool = True) -> List[Document]:
    """Build all documents for indexing."""
    docs = []

    print("  Building product documents...")
    d = build_product_documents(); docs += d
    print(f"    -> {len(d)} product docs")

    print("  Building customer documents...")
    d = build_customer_documents(); docs += d
    print(f"    -> {len(d)} customer docs")

    print("  Building supplier documents...")
    d = build_supplier_documents(); docs += d
    print(f"    -> {len(d)} supplier docs")

    print("  Building order documents...")
    d = build_order_documents(); docs += d
    print(f"    -> {len(d)} order docs")

    print("  Building purchase order documents...")
    d = build_purchase_order_documents(); docs += d
    print(f"    -> {len(d)} purchase order docs")

    print("  Building inventory documents...")
    d = build_inventory_documents(); docs += d
    print(f"    -> {len(d)} inventory docs")

    print("  Building inventory stock documents...")
    d = build_inventory_stocks_documents(); docs += d
    print(f"    -> {len(d)} inventory stock docs")

    print("  Building customer contact documents...")
    d = build_customer_contacts_documents(); docs += d
    print(f"    -> {len(d)} customer contact docs")

    print("  Building sales documents...")
    d = build_sales_documents(); docs += d
    print(f"    -> {len(d)} sales docs")

    if include_enriched:
        print("  Building summary documents...")
        docs += build_top_products_summary()
        docs += build_top_customers_summary()
        docs += build_top_suppliers_summary()
        print("    -> 3 summary docs")

    print(f"  Total: {len(docs)} documents built")
    return docs


# ── Extra builders for tables with no sales/location data ─────────────────────

def build_order_documents() -> List[Document]:
    rows = _query("""
        SELECT o.order_id, o.inventory_id, o.order_date, o.product_id,
               o.selling_price, o.quantity_ordered,
               p.product_name,
               co.customer_id, c.customer_name
        FROM orders o
        LEFT JOIN products p ON o.product_id = p.product_id
        LEFT JOIN customer_orders co ON o.order_id = co.order_id
        LEFT JOIN customers c ON co.customer_id = c.customer_id
    """)
    docs = []
    for r in rows:
        content = (
            f"Order ID {r['order_id']}: Product '{r.get('product_name','Unknown')}' "
            f"(ID {r['product_id']}) ordered on {r.get('order_date','N/A')}. "
            f"Customer: {r.get('customer_name','Unknown')} (ID {r.get('customer_id','N/A')}). "
            f"Quantity ordered: {r['quantity_ordered']}. "
            f"Selling price: ${r.get('selling_price',0):.2f}. "
            f"Order value: ${(r['quantity_ordered'] * r.get('selling_price',0)):.2f}. "
            f"Fulfilled from inventory ID: {r['inventory_id']}."
        )
        docs.append(Document(page_content=content, metadata={
            "table": "orders", "order_id": r["order_id"], "source": "supply_chain_db"
        }))
    return docs


def build_purchase_order_documents() -> List[Document]:
    rows = _query("""
        SELECT po.purchase_id, po.supplier_id, s.supplier_name,
               po.product_id, p.product_name,
               po.purchase_quantity, po.unit_price, po.order_date, po.delivery_date,
               (po.purchase_quantity * po.unit_price) AS total_cost
        FROM purchase_orders po
        LEFT JOIN suppliers s ON po.supplier_id = s.supplier_id
        LEFT JOIN products p ON po.product_id = p.product_id
    """)
    docs = []
    for r in rows:
        content = (
            f"Purchase Order ID {r['purchase_id']}: Supplier '{r.get('supplier_name','Unknown')}' "
            f"(ID {r['supplier_id']}) supplied product '{r.get('product_name','Unknown')}' "
            f"(ID {r['product_id']}). "
            f"Quantity: {r['purchase_quantity']}. Unit price: ${r['unit_price']:.2f}. "
            f"Total cost: ${r.get('total_cost',0):.2f}. "
            f"Ordered: {r.get('order_date','N/A')}. Delivered: {r.get('delivery_date','N/A')}."
        )
        docs.append(Document(page_content=content, metadata={
            "table": "purchase_orders", "purchase_id": r["purchase_id"], "source": "supply_chain_db"
        }))
    return docs


def build_inventory_stocks_documents() -> List[Document]:
    rows = _query("""
        SELECT ist.inventory_id, ist.product_id, ist.quantity,
               i.inventory_name, p.product_name, p.selling_price
        FROM inventory_stocks ist
        LEFT JOIN inventory i ON ist.inventory_id = i.inventory_id
        LEFT JOIN products p ON ist.product_id = p.product_id
    """)
    docs = []
    for r in rows:
        content = (
            f"Inventory '{r.get('inventory_name','Unknown')}' (ID {r['inventory_id']}) "
            f"stocks {r['quantity']} units of product '{r.get('product_name','Unknown')}' "
            f"(ID {r['product_id']}). "
            f"Stock value: ${(r['quantity'] * r.get('selling_price',0)):.2f}."
        )
        docs.append(Document(page_content=content, metadata={
            "table": "inventory_stocks", "inventory_id": r["inventory_id"],
            "product_id": r["product_id"], "source": "supply_chain_db"
        }))
    return docs


def build_customer_contacts_documents() -> List[Document]:
    rows = _query("""
        SELECT cc.customer_id, cc.contact_type, cc.contact_info, c.customer_name
        FROM customer_contacts cc
        LEFT JOIN customers c ON cc.customer_id = c.customer_id
    """)
    docs = []
    for r in rows:
        content = (
            f"Customer '{r.get('customer_name','Unknown')}' (ID {r['customer_id']}) "
            f"contact — {r.get('contact_type','N/A')}: {r.get('contact_info','N/A')}."
        )
        docs.append(Document(page_content=content, metadata={
            "table": "customer_contacts", "customer_id": r["customer_id"], "source": "supply_chain_db"
        }))
    return docs