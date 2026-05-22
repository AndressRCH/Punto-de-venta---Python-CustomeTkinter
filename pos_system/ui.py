from __future__ import annotations

import tkinter as tk
from dataclasses import replace
from typing import Callable

import customtkinter as ctk

from pos_system.services import CartItem, POSService


ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


COLORS = {
    "bg": "#0F172A",
    "panel": "#111827",
    "panel_alt": "#172036",
    "card": "#1E293B",
    "card_soft": "#243247",
    "accent": "#22C55E",
    "accent_alt": "#38BDF8",
    "warning": "#F59E0B",
    "danger": "#F43F5E",
    "text": "#E5E7EB",
    "muted": "#94A3B8",
    "border": "#334155",
}


def money(value: float) -> str:
    return f"${value:,.2f}"


class StatCard(ctk.CTkFrame):
    def __init__(self, master: tk.Misc, title: str, accent: str) -> None:
        super().__init__(master, fg_color=COLORS["card"], corner_radius=14, border_width=1, border_color=COLORS["border"])
        self.grid_columnconfigure(0, weight=1)

        self.title_label = ctk.CTkLabel(
            self,
            text=title,
            text_color=COLORS["muted"],
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.title_label.grid(row=0, column=0, sticky="w", padx=18, pady=(16, 6))

        self.value_label = ctk.CTkLabel(
            self,
            text="0",
            text_color=COLORS["text"],
            font=ctk.CTkFont(size=30, weight="bold"),
        )
        self.value_label.grid(row=1, column=0, sticky="w", padx=18)

        self.note_label = ctk.CTkLabel(
            self,
            text="",
            text_color=accent,
            font=ctk.CTkFont(size=12),
        )
        self.note_label.grid(row=2, column=0, sticky="w", padx=18, pady=(8, 16))

        self.accent_bar = ctk.CTkFrame(self, height=5, fg_color=accent, corner_radius=999)
        self.accent_bar.grid(row=3, column=0, sticky="ew", padx=18, pady=(0, 16))

        self._displayed_value = 0.0

    def set_value(self, target: float, formatter: Callable[[float], str], note: str = "") -> None:
        self.note_label.configure(text=note)
        self._animate_value(target, formatter)

    def _animate_value(self, target: float, formatter: Callable[[float], str], steps: int = 12) -> None:
        start = self._displayed_value
        delta = (target - start) / max(steps, 1)

        def tick(step: int = 1) -> None:
            if step >= steps:
                self._displayed_value = target
                self.value_label.configure(text=formatter(target))
                return

            self._displayed_value = start + delta * step
            self.value_label.configure(text=formatter(self._displayed_value))
            self.after(22, lambda: tick(step + 1))

        tick()


class Toast(ctk.CTkFrame):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, fg_color=COLORS["panel_alt"], corner_radius=14, border_width=1, border_color=COLORS["border"])
        self.place_forget()
        self.label = ctk.CTkLabel(self, text="", text_color=COLORS["text"], font=ctk.CTkFont(size=13, weight="bold"))
        self.label.pack(padx=16, pady=12)
        self.current_color = COLORS["accent"]

    def show(self, message: str, color: str) -> None:
        self.current_color = color
        self.configure(border_color=color)
        self.label.configure(text=message)
        self._animate_in()

    def _animate_in(self) -> None:
        target_y = 18
        start_y = -70
        x_rel = 0.99
        self.place(relx=x_rel, y=start_y, anchor="ne")

        def tick(y: int = start_y) -> None:
            if y >= target_y:
                self.place(relx=x_rel, y=target_y, anchor="ne")
                self.after(2600, self._animate_out)
                return
            self.place(relx=x_rel, y=y, anchor="ne")
            self.after(14, lambda: tick(y + 10))

        tick()

    def _animate_out(self) -> None:
        current_y = int(self.winfo_y())

        def tick(y: int = current_y) -> None:
            if y <= -90:
                self.place_forget()
                return
            self.place(relx=0.99, y=y, anchor="ne")
            self.after(12, lambda: tick(y - 12))

        tick()


class SectionHeader(ctk.CTkFrame):
    def __init__(self, master: tk.Misc, title: str, subtitle: str) -> None:
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            self,
            text=title,
            text_color=COLORS["text"],
            font=ctk.CTkFont(size=24, weight="bold"),
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            self,
            text=subtitle,
            text_color=COLORS["muted"],
            font=ctk.CTkFont(size=13),
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))


class DashboardView(ctk.CTkFrame):
    def __init__(self, master: tk.Misc, service: POSService) -> None:
        super().__init__(master, fg_color="transparent")
        self.service = service

        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(2, weight=1)

        SectionHeader(self, "Resumen del negocio", "Monitorea ventas, productos y alertas en tiempo real.").grid(
            row=0, column=0, columnspan=2, sticky="ew", padx=6, pady=(0, 18)
        )

        self.cards = {
            "products": StatCard(self, "Productos activos", COLORS["accent_alt"]),
            "low_stock": StatCard(self, "Stock bajo", COLORS["warning"]),
            "revenue": StatCard(self, "Ventas del dia", COLORS["accent"]),
            "units": StatCard(self, "Unidades vendidas hoy", COLORS["danger"]),
        }

        positions = [("products", 1, 0), ("low_stock", 1, 1), ("revenue", 2, 0), ("units", 2, 1)]
        for key, row, column in positions:
            self.cards[key].grid(row=row, column=column, sticky="nsew", padx=6, pady=6)

        self.low_stock_box = ctk.CTkScrollableFrame(
            self,
            fg_color=COLORS["card"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
            label_text="Alertas de inventario",
            label_font=ctk.CTkFont(size=15, weight="bold"),
            label_fg_color=COLORS["card"],
        )
        self.low_stock_box.grid(row=3, column=0, columnspan=2, sticky="nsew", padx=6, pady=(14, 0))

    def refresh(self) -> None:
        metrics = self.service.get_dashboard_metrics()
        self.cards["products"].set_value(metrics["total_products"], lambda value: f"{int(round(value))}", "Catalogo disponible")
        self.cards["low_stock"].set_value(metrics["low_stock"], lambda value: f"{int(round(value))}", "Revisar reabastecimiento")
        self.cards["revenue"].set_value(metrics["today_revenue"], money, "Ingresos del dia")
        self.cards["units"].set_value(metrics["sold_units"], lambda value: f"{int(round(value))}", "Piezas procesadas")

        for child in self.low_stock_box.winfo_children():
            child.destroy()

        items = metrics["low_stock_items"]
        if not items:
            ctk.CTkLabel(
                self.low_stock_box,
                text="Todo marcha bien. No hay productos por debajo del minimo.",
                text_color=COLORS["muted"],
                anchor="w",
            ).pack(fill="x", padx=8, pady=10)
            return

        for item in items:
            row = ctk.CTkFrame(self.low_stock_box, fg_color=COLORS["card_soft"], corner_radius=12)
            row.pack(fill="x", padx=8, pady=6)
            ctk.CTkLabel(row, text=item["name"], anchor="w", font=ctk.CTkFont(size=14, weight="bold")).pack(
                side="left", padx=14, pady=12
            )
            ctk.CTkLabel(
                row,
                text=f"{item['category']}  |  Stock {item['stock']} / Min {item['min_stock']}",
                text_color=COLORS["warning"],
                anchor="e",
            ).pack(side="right", padx=14)


class InventoryView(ctk.CTkFrame):
    def __init__(self, master: tk.Misc, service: POSService, notify: Callable[[str, str], None], on_change: Callable[[], None]) -> None:
        super().__init__(master, fg_color="transparent")
        self.service = service
        self.notify = notify
        self.on_change = on_change
        self.selected_product_id: int | None = None
        self.show_inactive_var = tk.BooleanVar(value=False)

        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_form_panel()
        self._build_table_panel()
        self.refresh()

    def _build_form_panel(self) -> None:
        panel = ctk.CTkFrame(self, width=340, fg_color=COLORS["card"], corner_radius=16, border_width=1, border_color=COLORS["border"])
        panel.grid(row=0, column=0, rowspan=2, sticky="nsw", padx=(6, 14), pady=6)
        panel.grid_propagate(False)
        panel.grid_columnconfigure(0, weight=1)

        SectionHeader(panel, "Inventario", "Registra productos, precios y minimos de stock.").grid(
            row=0, column=0, sticky="ew", padx=18, pady=(18, 18)
        )

        self.form_entries: dict[str, ctk.CTkEntry] = {}
        fields = [
            ("sku", "SKU"),
            ("name", "Nombre del producto"),
            ("category", "Categoria"),
            ("price", "Precio"),
            ("stock", "Stock actual"),
            ("min_stock", "Stock minimo"),
        ]

        for index, (key, label) in enumerate(fields, start=1):
            ctk.CTkLabel(panel, text=label, text_color=COLORS["muted"]).grid(row=index * 2 - 1, column=0, sticky="w", padx=18)
            entry = ctk.CTkEntry(panel, height=38, fg_color=COLORS["panel_alt"], border_color=COLORS["border"])
            entry.grid(row=index * 2, column=0, sticky="ew", padx=18, pady=(6, 12))
            self.form_entries[key] = entry

        self.active_var = tk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            panel,
            text="Producto activo",
            variable=self.active_var,
            text_color=COLORS["text"],
            fg_color=COLORS["accent"],
            hover_color="#16A34A",
        ).grid(row=13, column=0, sticky="w", padx=18, pady=(6, 12))

        button_row = ctk.CTkFrame(panel, fg_color="transparent")
        button_row.grid(row=14, column=0, sticky="ew", padx=18, pady=(8, 10))
        button_row.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(button_row, text="Guardar", fg_color=COLORS["accent"], hover_color="#16A34A", command=self.save_product).grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        ctk.CTkButton(button_row, text="Nuevo", fg_color=COLORS["accent_alt"], hover_color="#0EA5E9", command=self.reset_form).grid(
            row=0, column=1, sticky="ew", padx=(6, 0)
        )

        ctk.CTkButton(
            panel,
            text="Desactivar producto",
            fg_color="transparent",
            border_width=1,
            border_color=COLORS["danger"],
            hover_color="#3F1620",
            text_color=COLORS["danger"],
            command=self.deactivate_selected,
        ).grid(row=15, column=0, sticky="ew", padx=18, pady=(0, 18))

    def _build_table_panel(self) -> None:
        wrapper = ctk.CTkFrame(self, fg_color="transparent")
        wrapper.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=(0, 6), pady=6)
        wrapper.grid_columnconfigure(0, weight=1)
        wrapper.grid_rowconfigure(1, weight=1)

        top_bar = ctk.CTkFrame(wrapper, fg_color="transparent")
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        top_bar.grid_columnconfigure(0, weight=1)

        self.search_entry = ctk.CTkEntry(top_bar, placeholder_text="Buscar por nombre, SKU o categoria", height=38)
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        self.search_entry.bind("<KeyRelease>", lambda _event: self.refresh())

        ctk.CTkCheckBox(
            top_bar,
            text="Ver inactivos",
            variable=self.show_inactive_var,
            command=self.refresh,
        ).grid(row=0, column=1, sticky="e")

        self.table_frame = ctk.CTkScrollableFrame(
            wrapper,
            fg_color=COLORS["card"],
            corner_radius=16,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.table_frame.grid(row=1, column=0, sticky="nsew")

    def refresh(self) -> None:
        for child in self.table_frame.winfo_children():
            child.destroy()

        products = self.service.list_products(
            search=self.search_entry.get().strip() if hasattr(self, "search_entry") else "",
            include_inactive=self.show_inactive_var.get(),
        )

        if not products:
            ctk.CTkLabel(self.table_frame, text="No hay productos para mostrar.", text_color=COLORS["muted"]).pack(
                fill="x", padx=16, pady=18
            )
            return

        for product in products:
            self._render_product_row(product)

    def _render_product_row(self, product: dict) -> None:
        is_low = product["stock"] <= product["min_stock"]
        border = COLORS["warning"] if is_low else COLORS["border"]
        row = ctk.CTkFrame(self.table_frame, fg_color=COLORS["card_soft"], corner_radius=12, border_width=1, border_color=border)
        row.pack(fill="x", padx=8, pady=6)
        row.grid_columnconfigure(0, weight=1)

        top = ctk.CTkFrame(row, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 8))
        top.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(top, text=product["name"], anchor="w", font=ctk.CTkFont(size=15, weight="bold")).grid(
            row=0, column=0, sticky="w"
        )
        status = "Activo" if product["active"] else "Inactivo"
        ctk.CTkLabel(top, text=status, text_color=COLORS["accent"] if product["active"] else COLORS["muted"]).grid(
            row=0, column=1, sticky="e"
        )

        meta = f"{product['sku']}  |  {product['category']}  |  Precio {money(product['price'])}"
        ctk.CTkLabel(row, text=meta, anchor="w", text_color=COLORS["muted"]).grid(row=1, column=0, sticky="ew", padx=14)

        stock_text = f"Stock: {product['stock']}    Minimo: {product['min_stock']}"
        ctk.CTkLabel(
            row,
            text=stock_text,
            anchor="w",
            text_color=COLORS["warning"] if is_low else COLORS["text"],
        ).grid(row=2, column=0, sticky="ew", padx=14, pady=(6, 10))

        ctk.CTkButton(
            row,
            text="Editar",
            width=90,
            fg_color=COLORS["accent_alt"],
            hover_color="#0EA5E9",
            command=lambda current=product: self.load_product(current["id"]),
        ).grid(row=0, column=1, rowspan=3, sticky="e", padx=14, pady=12)

    def load_product(self, product_id: int) -> None:
        product = self.service.get_product(product_id)
        if not product:
            self.notify("No se encontro el producto seleccionado.", COLORS["danger"])
            return

        self.selected_product_id = product_id
        self.form_entries["sku"].delete(0, "end")
        self.form_entries["sku"].insert(0, product["sku"])
        self.form_entries["name"].delete(0, "end")
        self.form_entries["name"].insert(0, product["name"])
        self.form_entries["category"].delete(0, "end")
        self.form_entries["category"].insert(0, product["category"])
        self.form_entries["price"].delete(0, "end")
        self.form_entries["price"].insert(0, str(product["price"]))
        self.form_entries["stock"].delete(0, "end")
        self.form_entries["stock"].insert(0, str(product["stock"]))
        self.form_entries["min_stock"].delete(0, "end")
        self.form_entries["min_stock"].insert(0, str(product["min_stock"]))
        self.active_var.set(bool(product["active"]))

    def _parse_form(self) -> dict:
        sku = self.form_entries["sku"].get().strip()
        name = self.form_entries["name"].get().strip()
        category = self.form_entries["category"].get().strip()
        price = float(self.form_entries["price"].get())
        stock = int(self.form_entries["stock"].get())
        min_stock = int(self.form_entries["min_stock"].get())

        if not sku or not name or not category:
            raise ValueError("Completa SKU, nombre y categoria.")
        if price < 0 or stock < 0 or min_stock < 0:
            raise ValueError("Precio y stock deben ser valores positivos.")

        return {
            "sku": sku,
            "name": name,
            "category": category,
            "price": price,
            "stock": stock,
            "min_stock": min_stock,
            "active": self.active_var.get(),
        }

    def save_product(self) -> None:
        try:
            values = self._parse_form()
            if self.selected_product_id is None:
                self.service.create_product(**{key: values[key] for key in ("sku", "name", "category", "price", "stock", "min_stock")})
                self.notify("Producto agregado al inventario.", COLORS["accent"])
            else:
                self.service.update_product(self.selected_product_id, **values)
                self.notify("Producto actualizado correctamente.", COLORS["accent_alt"])

            self.reset_form()
            self.refresh()
            self.on_change()
        except ValueError as error:
            self.notify(str(error), COLORS["danger"])
        except Exception as error:
            self.notify(f"No se pudo guardar el producto: {error}", COLORS["danger"])

    def deactivate_selected(self) -> None:
        if self.selected_product_id is None:
            self.notify("Selecciona un producto para desactivarlo.", COLORS["warning"])
            return

        self.service.deactivate_product(self.selected_product_id)
        self.notify("Producto desactivado. Se mantiene en historial.", COLORS["warning"])
        self.reset_form()
        self.refresh()
        self.on_change()

    def reset_form(self) -> None:
        self.selected_product_id = None
        self.active_var.set(True)
        for entry in self.form_entries.values():
            entry.delete(0, "end")


class SalesView(ctk.CTkFrame):
    def __init__(self, master: tk.Misc, service: POSService, notify: Callable[[str, str], None], on_change: Callable[[], None]) -> None:
        super().__init__(master, fg_color="transparent")
        self.service = service
        self.notify = notify
        self.on_change = on_change
        self.cart: list[CartItem] = []
        self.payment_method_var = tk.StringVar(value="Efectivo")

        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(1, weight=1)

        self._build_catalog_panel()
        self._build_cart_panel()
        self.refresh_products()
        self.refresh_cart()

    def _build_catalog_panel(self) -> None:
        panel = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=16, border_width=1, border_color=COLORS["border"])
        panel.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(6, 10), pady=6)
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(2, weight=1)

        SectionHeader(panel, "Cobros y ventas", "Arma el carrito, cobra y descuenta stock automaticamente.").grid(
            row=0, column=0, sticky="ew", padx=18, pady=(18, 18)
        )

        self.sales_search = ctk.CTkEntry(panel, placeholder_text="Buscar producto para vender", height=38)
        self.sales_search.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 14))
        self.sales_search.bind("<KeyRelease>", lambda _event: self.refresh_products())

        self.products_frame = ctk.CTkScrollableFrame(panel, fg_color="transparent")
        self.products_frame.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 12))

    def _build_cart_panel(self) -> None:
        panel = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=16, border_width=1, border_color=COLORS["border"])
        panel.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=(10, 6), pady=6)
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        SectionHeader(panel, "Carrito y cobro", "Controla descuentos, pago recibido y cambio.").grid(
            row=0, column=0, sticky="ew", padx=18, pady=(18, 18)
        )

        self.cart_frame = ctk.CTkScrollableFrame(panel, fg_color="transparent")
        self.cart_frame.grid(row=1, column=0, sticky="nsew", padx=12)

        summary = ctk.CTkFrame(panel, fg_color=COLORS["panel_alt"], corner_radius=14)
        summary.grid(row=2, column=0, sticky="ew", padx=18, pady=(12, 18))
        summary.grid_columnconfigure(1, weight=1)

        self.customer_entry = self._summary_entry(summary, "Cliente", 0)
        self.discount_entry = self._summary_entry(summary, "Descuento", 1, "0")
        self.paid_entry = self._summary_entry(summary, "Pago recibido", 2, "0")
        self.notes_entry = self._summary_entry(summary, "Notas", 3)

        ctk.CTkLabel(summary, text="Metodo de pago", text_color=COLORS["muted"]).grid(row=4, column=0, sticky="w", padx=14, pady=(12, 6))
        payment_option = ctk.CTkOptionMenu(
            summary,
            values=["Efectivo", "Tarjeta", "Transferencia", "Mixto"],
            variable=self.payment_method_var,
            fg_color=COLORS["card_soft"],
            button_color=COLORS["accent_alt"],
            button_hover_color="#0EA5E9",
        )
        payment_option.grid(row=5, column=0, columnspan=2, sticky="ew", padx=14)

        self.subtotal_label = self._summary_label(summary, "Subtotal", 6)
        self.total_label = self._summary_label(summary, "Total", 7)
        self.change_label = self._summary_label(summary, "Cambio", 8)

        ctk.CTkButton(summary, text="Procesar venta", fg_color=COLORS["accent"], hover_color="#16A34A", command=self.checkout).grid(
            row=9, column=0, columnspan=2, sticky="ew", padx=14, pady=(16, 14)
        )

    def _summary_entry(self, parent: ctk.CTkFrame, label: str, row: int, default: str = "") -> ctk.CTkEntry:
        ctk.CTkLabel(parent, text=label, text_color=COLORS["muted"]).grid(row=row * 2, column=0, sticky="w", padx=14, pady=(12, 6))
        entry = ctk.CTkEntry(parent, height=36)
        entry.grid(row=row * 2 + 1, column=0, columnspan=2, sticky="ew", padx=14)
        if default:
            entry.insert(0, default)
        entry.bind("<KeyRelease>", lambda _event: self.refresh_cart())
        return entry

    def _summary_label(self, parent: ctk.CTkFrame, title: str, row: int) -> ctk.CTkLabel:
        ctk.CTkLabel(parent, text=title, text_color=COLORS["muted"]).grid(row=row, column=0, sticky="w", padx=14, pady=(10, 4))
        value = ctk.CTkLabel(parent, text=money(0), text_color=COLORS["text"], font=ctk.CTkFont(size=18, weight="bold"))
        value.grid(row=row, column=1, sticky="e", padx=14, pady=(10, 4))
        return value

    def refresh_products(self) -> None:
        for child in self.products_frame.winfo_children():
            child.destroy()

        products = self.service.list_products(search=self.sales_search.get().strip())
        if not products:
            ctk.CTkLabel(self.products_frame, text="No hay productos disponibles.", text_color=COLORS["muted"]).pack(
                fill="x", padx=16, pady=16
            )
            return

        for product in products:
            disabled = product["stock"] <= 0
            row = ctk.CTkFrame(self.products_frame, fg_color=COLORS["card_soft"], corner_radius=12)
            row.pack(fill="x", padx=6, pady=6)
            row.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(row, text=product["name"], font=ctk.CTkFont(size=14, weight="bold"), anchor="w").grid(
                row=0, column=0, sticky="w", padx=14, pady=(12, 4)
            )
            meta = f"{product['sku']}  |  {product['category']}  |  Stock {product['stock']}"
            ctk.CTkLabel(row, text=meta, text_color=COLORS["muted"], anchor="w").grid(row=1, column=0, sticky="w", padx=14)
            ctk.CTkLabel(row, text=money(product["price"]), text_color=COLORS["accent"]).grid(row=0, column=1, padx=14, pady=(12, 4))
            ctk.CTkButton(
                row,
                text="Sin stock" if disabled else "Agregar",
                width=100,
                state="disabled" if disabled else "normal",
                fg_color=COLORS["warning"] if disabled else COLORS["accent_alt"],
                hover_color="#0EA5E9",
                command=lambda current=product: self.add_to_cart(current),
            ).grid(row=1, column=1, padx=14, pady=(4, 12))

    def add_to_cart(self, product: dict) -> None:
        for index, item in enumerate(self.cart):
            if item.product_id == product["id"]:
                if item.quantity + 1 > product["stock"]:
                    self.notify("No hay stock suficiente para aumentar la cantidad.", COLORS["warning"])
                    return
                self.cart[index] = replace(item, quantity=item.quantity + 1)
                self.refresh_cart()
                return

        self.cart.append(
            CartItem(
                product_id=product["id"],
                sku=product["sku"],
                name=product["name"],
                price=float(product["price"]),
                available_stock=int(product["stock"]),
                quantity=1,
            )
        )
        self.refresh_cart()

    def refresh_cart(self) -> None:
        for child in self.cart_frame.winfo_children():
            child.destroy()

        if not self.cart:
            ctk.CTkLabel(self.cart_frame, text="Tu carrito esta vacio.", text_color=COLORS["muted"]).pack(
                fill="x", padx=16, pady=16
            )
        else:
            for item in self.cart:
                self._render_cart_item(item)

        subtotal = sum(item.line_total for item in self.cart)
        discount = self._parse_float(self.discount_entry.get())
        total = max(subtotal - discount, 0)
        paid = self._parse_float(self.paid_entry.get())
        change = max(paid - total, 0)

        self.subtotal_label.configure(text=money(subtotal))
        self.total_label.configure(text=money(total))
        self.change_label.configure(text=money(change))

    def _render_cart_item(self, item: CartItem) -> None:
        row = ctk.CTkFrame(self.cart_frame, fg_color=COLORS["card_soft"], corner_radius=12)
        row.pack(fill="x", padx=6, pady=6)
        row.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(row, text=item.name, anchor="w", font=ctk.CTkFont(size=14, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=14, pady=(10, 4)
        )
        ctk.CTkLabel(row, text=f"{item.quantity} x {money(item.price)}", text_color=COLORS["muted"]).grid(
            row=1, column=0, sticky="w", padx=14, pady=(0, 10)
        )
        ctk.CTkLabel(row, text=money(item.line_total), text_color=COLORS["accent"]).grid(row=0, column=1, padx=14)

        controls = ctk.CTkFrame(row, fg_color="transparent")
        controls.grid(row=1, column=1, padx=10, pady=(0, 10))
        ctk.CTkButton(controls, text="-", width=32, command=lambda current=item: self.change_qty(current.product_id, -1)).pack(side="left", padx=2)
        ctk.CTkButton(controls, text="+", width=32, command=lambda current=item: self.change_qty(current.product_id, 1)).pack(side="left", padx=2)
        ctk.CTkButton(
            controls,
            text="Quitar",
            width=68,
            fg_color="transparent",
            border_width=1,
            border_color=COLORS["danger"],
            hover_color="#3F1620",
            text_color=COLORS["danger"],
            command=lambda current=item: self.remove_item(current.product_id),
        ).pack(side="left", padx=2)

    def change_qty(self, product_id: int, delta: int) -> None:
        for index, item in enumerate(self.cart):
            if item.product_id != product_id:
                continue

            new_qty = item.quantity + delta
            if new_qty <= 0:
                self.remove_item(product_id)
                return
            if new_qty > item.available_stock:
                self.notify("La cantidad supera el stock disponible.", COLORS["warning"])
                return
            self.cart[index] = replace(item, quantity=new_qty)
            self.refresh_cart()
            return

    def remove_item(self, product_id: int) -> None:
        self.cart = [item for item in self.cart if item.product_id != product_id]
        self.refresh_cart()

    def checkout(self) -> None:
        try:
            discount = self._parse_float(self.discount_entry.get())
            paid = self._parse_float(self.paid_entry.get())
            sale_id = self.service.process_sale(
                items=self.cart,
                payment_method=self.payment_method_var.get(),
                amount_paid=paid,
                discount=discount,
                customer_name=self.customer_entry.get(),
                notes=self.notes_entry.get(),
            )
            self.cart.clear()
            self.customer_entry.delete(0, "end")
            self.discount_entry.delete(0, "end")
            self.discount_entry.insert(0, "0")
            self.paid_entry.delete(0, "end")
            self.paid_entry.insert(0, "0")
            self.notes_entry.delete(0, "end")
            self.refresh_cart()
            self.refresh_products()
            self.on_change()
            self.notify(f"Venta #{sale_id} registrada correctamente.", COLORS["accent"])
        except ValueError as error:
            self.notify(str(error), COLORS["danger"])
        except Exception as error:
            self.notify(f"No se pudo procesar la venta: {error}", COLORS["danger"])

    @staticmethod
    def _parse_float(raw_value: str) -> float:
        if not raw_value.strip():
            return 0.0
        return float(raw_value)


class ReportsView(ctk.CTkFrame):
    def __init__(self, master: tk.Misc, service: POSService) -> None:
        super().__init__(master, fg_color="transparent")
        self.service = service

        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(1, weight=1)

        SectionHeader(self, "Reportes y seguimiento", "Consulta ventas recientes y productos con mejor desempeno.").grid(
            row=0, column=0, columnspan=2, sticky="ew", padx=6, pady=(0, 18)
        )

        self.sales_box = ctk.CTkScrollableFrame(
            self,
            fg_color=COLORS["card"],
            corner_radius=16,
            border_width=1,
            border_color=COLORS["border"],
            label_text="Ultimas ventas",
            label_font=ctk.CTkFont(size=15, weight="bold"),
        )
        self.sales_box.grid(row=1, column=0, sticky="nsew", padx=(6, 10), pady=6)

        self.top_products_box = ctk.CTkScrollableFrame(
            self,
            fg_color=COLORS["card"],
            corner_radius=16,
            border_width=1,
            border_color=COLORS["border"],
            label_text="Productos mas vendidos",
            label_font=ctk.CTkFont(size=15, weight="bold"),
        )
        self.top_products_box.grid(row=1, column=1, sticky="nsew", padx=(10, 6), pady=6)

    def refresh(self) -> None:
        for child in self.sales_box.winfo_children():
            child.destroy()
        for child in self.top_products_box.winfo_children():
            child.destroy()

        sales = self.service.list_recent_sales()
        if not sales:
            ctk.CTkLabel(self.sales_box, text="Aun no se han registrado ventas.", text_color=COLORS["muted"]).pack(
                fill="x", padx=16, pady=16
            )
        else:
            for sale in sales:
                card = ctk.CTkFrame(self.sales_box, fg_color=COLORS["card_soft"], corner_radius=12)
                card.pack(fill="x", padx=8, pady=6)
                ctk.CTkLabel(card, text=f"Venta #{sale['id']}", font=ctk.CTkFont(size=14, weight="bold")).pack(
                    anchor="w", padx=14, pady=(12, 4)
                )
                customer = sale["customer_name"] or "Mostrador"
                meta = f"{sale['payment_method']}  |  Cliente: {customer}"
                ctk.CTkLabel(card, text=meta, text_color=COLORS["muted"]).pack(anchor="w", padx=14)
                footer = f"{sale['created_at']}  |  Total {money(sale['total'])}  |  Cambio {money(sale['change_due'])}"
                ctk.CTkLabel(card, text=footer, text_color=COLORS["text"]).pack(anchor="w", padx=14, pady=(6, 12))

        top_products = self.service.list_top_products()
        if not top_products:
            ctk.CTkLabel(self.top_products_box, text="Todavia no hay suficientes datos.", text_color=COLORS["muted"]).pack(
                fill="x", padx=16, pady=16
            )
        else:
            for index, product in enumerate(top_products, start=1):
                card = ctk.CTkFrame(self.top_products_box, fg_color=COLORS["card_soft"], corner_radius=12)
                card.pack(fill="x", padx=8, pady=6)
                ctk.CTkLabel(card, text=f"{index}. {product['product_name']}", font=ctk.CTkFont(size=14, weight="bold")).pack(
                    anchor="w", padx=14, pady=(12, 4)
                )
                ctk.CTkLabel(
                    card,
                    text=f"Unidades: {product['units']}  |  Ingreso: {money(product['revenue'] or 0)}",
                    text_color=COLORS["accent_alt"],
                ).pack(anchor="w", padx=14, pady=(0, 12))

