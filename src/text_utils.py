"""Convert database rows into readable text snippets."""

from __future__ import annotations

from typing import Dict, List


def customer_row_to_text(row: Dict) -> str:
    """Convert a customer row into a short text description."""
    customer_id = row.get("customer_id") or row.get("id") or "unknown"
    name = row.get("customer_name") or row.get("name") or "Unknown Customer"
    city = row.get("city") or row.get("location_city") or row.get("customer_city")
    country = row.get("country") or row.get("customer_country")

    parts: List[str] = []
    parts.append(f"Customer {customer_id}: {name}.")

    if city or country:
        loc_parts = []
        if city:
            loc_parts.append(city)
        if country:
            loc_parts.append(country)
        parts.append("Location: " + ", ".join(loc_parts) + ".")

    return " ".join(parts)


def product_row_to_text(row: Dict) -> str:
    """Convert a product row into a short text description."""
    product_id = row.get("product_id") or "unknown"
    name = row.get("product_name") or "Unknown Product"
    actual_price = row.get("actual_price")
    selling_price = row.get("selling_price")
    expiry_date = row.get("expiry_date")
    total_quantity = row.get("total_quantity")

    parts: List[str] = []
    parts.append(f"Product {product_id}: {name}.")

    if actual_price is not None and selling_price is not None:
        parts.append(f"Prices: actual price {actual_price}, selling price {selling_price}.")
    elif actual_price is not None:
        parts.append(f"Actual price: {actual_price}.")
    elif selling_price is not None:
        parts.append(f"Selling price: {selling_price}.")

    if expiry_date:
        parts.append(f"Expiry date: {expiry_date}.")

    if total_quantity is not None:
        parts.append(f"Total quantity available: {total_quantity}.")

    return " ".join(parts)


def order_row_to_text(row: Dict) -> str:
    """Convert an order row into a short text description."""
    order_id = row.get("order_id") or "unknown"
    inventory_id = row.get("inventory_id")
    product_id = row.get("product_id")
    quantity = row.get("quantity_ordered")
    price = row.get("selling_price")
    order_date = row.get("order_date")

    parts: List[str] = []
    parts.append(f"Order {order_id}:")

    if product_id:
        parts.append(f"Product ID {product_id}.")
    if quantity:
        parts.append(f"Quantity ordered: {quantity}.")
    if price:
        parts.append(f"Selling price: {price}.")
    if order_date:
        parts.append(f"Order date: {order_date}.")
    if inventory_id:
        parts.append(f"From inventory {inventory_id}.")

    return " ".join(parts)


def inventory_row_to_text(row: Dict) -> str:
    """Convert an inventory row into a short text description."""
    inventory_id = row.get("inventory_id") or "unknown"
    inventory_name = row.get("inventory_name") or "Unknown Inventory"
    location_id = row.get("location_id")

    parts: List[str] = []
    parts.append(f"Inventory {inventory_id}: {inventory_name}.")

    if location_id:
        parts.append(f"Located at location ID {location_id}.")

    return " ".join(parts)


def inventory_stock_row_to_text(row: Dict) -> str:
    """Convert an inventory stock row into a short text description."""
    inventory_id = row.get("inventory_id")
    product_id = row.get("product_id")
    quantity = row.get("quantity")

    parts: List[str] = []
    if inventory_id and product_id:
        parts.append(f"Inventory {inventory_id} stocks product {product_id}.")
    if quantity is not None:
        parts.append(f"Available quantity: {quantity}.")

    return " ".join(parts) if parts else "Inventory stock record."


def supplier_row_to_text(row: Dict) -> str:
    """Convert a supplier row into a short text description."""
    supplier_id = row.get("supplier_id") or "unknown"
    supplier_name = row.get("supplier_name") or "Unknown Supplier"
    location_id = row.get("location_id")

    parts: List[str] = []
    parts.append(f"Supplier {supplier_id}: {supplier_name}.")

    if location_id:
        parts.append(f"Located at location ID {location_id}.")

    return " ".join(parts)


def sale_row_to_text(row: Dict) -> str:
    """Convert a sale row into a short text description."""
    sale_id = row.get("sale_id") or "unknown"
    order_id = row.get("order_id")
    product_id = row.get("product_id")
    quantity = row.get("sale_quantity")
    amount = row.get("sale_amount")
    profit = row.get("profit_amount")

    parts: List[str] = []
    parts.append(f"Sale {sale_id}:")

    if order_id:
        parts.append(f"Order ID {order_id}.")
    if product_id:
        parts.append(f"Product ID {product_id}.")
    if quantity:
        parts.append(f"Quantity sold: {quantity}.")
    if amount:
        parts.append(f"Sale amount: {amount}.")
    if profit:
        parts.append(f"Profit: {profit}.")

    return " ".join(parts)


def location_row_to_text(row: Dict) -> str:
    """Convert a location row into a short text description."""
    location_id = row.get("location_id") or "unknown"
    location_name = row.get("location_name") or "Unknown Location"
    state = row.get("location_state")
    zip_code = row.get("location_zip")

    parts: List[str] = []
    parts.append(f"Location {location_id}: {location_name}.")

    if state:
        parts.append(f"State: {state}.")
    if zip_code:
        parts.append(f"ZIP: {zip_code}.")

    return " ".join(parts)


def purchase_order_row_to_text(row: Dict) -> str:
    """Convert a purchase order row into a short text description."""
    purchase_id = row.get("purchase_id") or "unknown"
    supplier_id = row.get("supplier_id")
    product_id = row.get("product_id")
    quantity = row.get("purchase_quantity")
    unit_price = row.get("unit_price")
    order_date = row.get("order_date")
    delivery_date = row.get("delivery_date")

    parts: List[str] = []
    parts.append(f"Purchase Order {purchase_id}:")

    if supplier_id:
        parts.append(f"From supplier {supplier_id}.")
    if product_id:
        parts.append(f"Product ID {product_id}.")
    if quantity:
        parts.append(f"Purchase quantity: {quantity}.")
    if unit_price:
        parts.append(f"Unit price: {unit_price}.")
    if order_date:
        parts.append(f"Ordered on {order_date}.")
    if delivery_date:
        parts.append(f"Delivery on {delivery_date}.")

    return " ".join(parts)


def generic_row_to_text(table_name: str, row: Dict) -> str:
    """Fallback converter for tables without a custom template."""
    fields = [f"{key}={value}" for key, value in row.items()]
    return f"Row from table '{table_name}': " + ", ".join(fields)


def convert_row_to_text(table_name: str, row: Dict) -> str:
    """Route to appropriate converter based on table name."""
    converters = {
        "customers": customer_row_to_text,
        "products": product_row_to_text,
        "orders": order_row_to_text,
        "inventory": inventory_row_to_text,
        "inventory_stocks": inventory_stock_row_to_text,
        "suppliers": supplier_row_to_text,
        "sales": sale_row_to_text,
        "locations": location_row_to_text,
        "purchase_orders": purchase_order_row_to_text,
    }

    converter = converters.get(table_name, lambda r: generic_row_to_text(table_name, r))
    return converter(row)


