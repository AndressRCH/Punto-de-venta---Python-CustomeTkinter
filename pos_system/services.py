from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pos_system.database import DatabaseManager


@dataclass(slots=True)
class CartItem:
    product_id: int
    sku: str
    name: str
    price: float
    available_stock: int
    quantity: int = 1

    @property
    def line_total(self) -> float:
        return self.price * self.quantity


class POSService:
    def __init__(self, database: DatabaseManager) -> None:
        self.database = database
        self._seed_demo_data()

    def _seed_demo_data(self) -> None:
        with self.database.connection() as connection:
            count = connection.execute("SELECT COUNT(*) FROM products").fetchone()[0]
            if count:
                return

            demo_products = [
                ("SKU-1001", "Cafe molido premium", "Abarrotes", 135.0, 18, 5),
                ("SKU-1002", "Pan integral", "Panaderia", 48.5, 24, 8),
                ("SKU-1003", "Leche deslactosada", "Lacteos", 31.9, 16, 6),
                ("SKU-1004", "Jabon liquido", "Limpieza", 72.0, 10, 4),
                ("SKU-1005", "Agua mineral 600ml", "Bebidas", 19.5, 35, 10),
            ]
            connection.executemany(
                """
                INSERT INTO products (sku, name, category, price, stock, min_stock)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                demo_products,
            )

    def list_products(self, search: str = "", include_inactive: bool = False) -> list[dict[str, Any]]:
        query = """
            SELECT id, sku, name, category, price, stock, min_stock, active, updated_at
            FROM products
            WHERE (? = '' OR name LIKE ? OR sku LIKE ? OR category LIKE ?)
        """
        params: list[Any] = [search, f"%{search}%", f"%{search}%", f"%{search}%"]

        if not include_inactive:
            query += " AND active = 1"

        query += " ORDER BY name ASC"

        with self.database.connection() as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def create_product(
        self,
        sku: str,
        name: str,
        category: str,
        price: float,
        stock: int,
        min_stock: int,
    ) -> None:
        with self.database.connection() as connection:
            connection.execute(
                """
                INSERT INTO products (sku, name, category, price, stock, min_stock)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (sku.strip(), name.strip(), category.strip(), price, stock, min_stock),
            )

    def update_product(
        self,
        product_id: int,
        sku: str,
        name: str,
        category: str,
        price: float,
        stock: int,
        min_stock: int,
        active: bool,
    ) -> None:
        with self.database.connection() as connection:
            connection.execute(
                """
                UPDATE products
                SET sku = ?, name = ?, category = ?, price = ?, stock = ?, min_stock = ?, active = ?
                WHERE id = ?
                """,
                (sku.strip(), name.strip(), category.strip(), price, stock, min_stock, int(active), product_id),
            )

    def deactivate_product(self, product_id: int) -> None:
        with self.database.connection() as connection:
            connection.execute("UPDATE products SET active = 0 WHERE id = ?", (product_id,))

    def get_product(self, product_id: int) -> dict[str, Any] | None:
        with self.database.connection() as connection:
            row = connection.execute(
                """
                SELECT id, sku, name, category, price, stock, min_stock, active
                FROM products
                WHERE id = ?
                """,
                (product_id,),
            ).fetchone()
        return dict(row) if row else None

    def get_dashboard_metrics(self) -> dict[str, Any]:
        with self.database.connection() as connection:
            total_products = connection.execute(
                "SELECT COUNT(*) FROM products WHERE active = 1"
            ).fetchone()[0]
            low_stock = connection.execute(
                "SELECT COUNT(*) FROM products WHERE active = 1 AND stock <= min_stock"
            ).fetchone()[0]
            today_revenue = connection.execute(
                """
                SELECT COALESCE(SUM(total), 0)
                FROM sales
                WHERE date(created_at, 'localtime') = date('now', 'localtime')
                """
            ).fetchone()[0]
            sold_units = connection.execute(
                """
                SELECT COALESCE(SUM(quantity), 0)
                FROM sale_items
                WHERE date(
                    (SELECT created_at FROM sales WHERE sales.id = sale_items.sale_id),
                    'localtime'
                ) = date('now', 'localtime')
                """
            ).fetchone()[0]

            low_stock_rows = connection.execute(
                """
                SELECT name, stock, min_stock, category
                FROM products
                WHERE active = 1 AND stock <= min_stock
                ORDER BY stock ASC, name ASC
                LIMIT 6
                """
            ).fetchall()

        return {
            "total_products": total_products,
            "low_stock": low_stock,
            "today_revenue": float(today_revenue or 0),
            "sold_units": sold_units,
            "low_stock_items": [dict(row) for row in low_stock_rows],
        }

    def list_recent_sales(self, limit: int = 25) -> list[dict[str, Any]]:
        with self.database.connection() as connection:
            rows = connection.execute(
                """
                SELECT id, total, paid, change_due, payment_method, customer_name, created_at
                FROM sales
                ORDER BY created_at DESC, id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_top_products(self, limit: int = 5) -> list[dict[str, Any]]:
        with self.database.connection() as connection:
            rows = connection.execute(
                """
                SELECT product_name, SUM(quantity) AS units, SUM(line_total) AS revenue
                FROM sale_items
                GROUP BY product_name
                ORDER BY units DESC, revenue DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def process_sale(
        self,
        items: list[CartItem],
        payment_method: str,
        amount_paid: float,
        discount: float = 0.0,
        customer_name: str = "",
        notes: str = "",
    ) -> int:
        if not items:
            raise ValueError("Agrega al menos un producto al carrito.")

        subtotal = sum(item.line_total for item in items)
        total = max(subtotal - discount, 0)

        if amount_paid < total:
            raise ValueError("El monto pagado no cubre el total de la venta.")

        with self.database.connection() as connection:
            for item in items:
                product_row = connection.execute(
                    "SELECT stock, active FROM products WHERE id = ?",
                    (item.product_id,),
                ).fetchone()
                if not product_row or not product_row["active"]:
                    raise ValueError(f"El producto '{item.name}' ya no esta disponible.")
                if product_row["stock"] < item.quantity:
                    raise ValueError(f"Stock insuficiente para '{item.name}'.")

            cursor = connection.execute(
                """
                INSERT INTO sales (subtotal, discount, total, paid, change_due, payment_method, customer_name, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    subtotal,
                    discount,
                    total,
                    amount_paid,
                    amount_paid - total,
                    payment_method,
                    customer_name.strip() or None,
                    notes.strip() or None,
                ),
            )
            sale_id = int(cursor.lastrowid)

            for item in items:
                connection.execute(
                    """
                    INSERT INTO sale_items (sale_id, product_id, product_name, quantity, unit_price, line_total)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        sale_id,
                        item.product_id,
                        item.name,
                        item.quantity,
                        item.price,
                        item.line_total,
                    ),
                )
                connection.execute(
                    "UPDATE products SET stock = stock - ? WHERE id = ?",
                    (item.quantity, item.product_id),
                )

        return sale_id
