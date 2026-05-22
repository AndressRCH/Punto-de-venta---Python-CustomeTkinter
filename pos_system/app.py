from __future__ import annotations

import tkinter as tk

import customtkinter as ctk

from pos_system.database import DatabaseManager
from pos_system.services import POSService
from pos_system.ui import COLORS, DashboardView, InventoryView, ReportsView, SalesView, Toast


class POSApplication(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Pro Venta$")
        self.geometry("1360x820")
        self.minsize(1200, 760)
        self.configure(fg_color=COLORS["bg"])

        self.database = DatabaseManager()
        self.service = POSService(self.database)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar_buttons: dict[str, ctk.CTkButton] = {}
        self.views: dict[str, ctk.CTkFrame] = {}

        self._build_sidebar()
        self._build_main_area()
        self.toast = Toast(self)

        self.show_view("dashboard")

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(self, width=260, fg_color=COLORS["panel"], corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(6, weight=1)

        brand = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="ew", padx=20, pady=(24, 28))
        ctk.CTkLabel(brand, text="ProVenta$", font=ctk.CTkFont(size=28, weight="bold"), text_color=COLORS["text"]).pack(anchor="w")
        ctk.CTkLabel(
            brand,
            text="Punto de venta.",
            text_color=COLORS["muted"],
            justify="left",
        ).pack(anchor="w", pady=(8, 0))

        nav_items = [
            ("dashboard", "Dashboard"),
            ("inventory", "Inventario"),
            ("sales", "Cobros"),
            ("reports", "Reportes"),
        ]

        for index, (key, label) in enumerate(nav_items, start=1):
            button = ctk.CTkButton(
                sidebar,
                text=label,
                anchor="w",
                height=44,
                fg_color="transparent",
                hover_color=COLORS["card"],
                corner_radius=12,
                command=lambda current=key: self.show_view(current),
            )
            button.grid(row=index, column=0, sticky="ew", padx=16, pady=6)
            self.sidebar_buttons[key] = button

        ideas_box = ctk.CTkFrame(sidebar, fg_color=COLORS["panel_alt"], corner_radius=16)
        ideas_box.grid(row=7, column=0, sticky="ew", padx=16, pady=(12, 18))
        ctk.CTkLabel(ideas_box, text="Siguientes mejoras", font=ctk.CTkFont(size=15, weight="bold")).pack(anchor="w", padx=14, pady=(14, 8))
        ideas = [
            "Usuarios y permisos",
            "Corte de caja",
            "Lectura de codigos",
            "Tickets e impresion",
        ]
        for item in ideas:
            ctk.CTkLabel(ideas_box, text=f"- {item}", text_color=COLORS["muted"], anchor="w", justify="left").pack(
                anchor="w", padx=14, pady=2
            )

    def _build_main_area(self) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.grid(row=0, column=1, sticky="nsew", padx=18, pady=18)
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(0, weight=1)

        dashboard = DashboardView(container, self.service)
        inventory = InventoryView(container, self.service, self.show_toast, self.refresh_all_views)
        sales = SalesView(container, self.service, self.show_toast, self.refresh_all_views)
        reports = ReportsView(container, self.service)

        self.views = {
            "dashboard": dashboard,
            "inventory": inventory,
            "sales": sales,
            "reports": reports,
        }

        for view in self.views.values():
            view.grid(row=0, column=0, sticky="nsew")

    def show_view(self, name: str) -> None:
        for key, view in self.views.items():
            if key == name:
                view.tkraise()
            self._style_nav_button(key, active=key == name)

        self.refresh_all_views()

    def _style_nav_button(self, key: str, active: bool) -> None:
        button = self.sidebar_buttons[key]
        button.configure(
            fg_color=COLORS["card_soft"] if active else "transparent",
            text_color=COLORS["text"] if active else COLORS["muted"],
        )

    def refresh_all_views(self) -> None:
        dashboard = self.views["dashboard"]
        inventory = self.views["inventory"]
        sales = self.views["sales"]
        reports = self.views["reports"]

        if isinstance(dashboard, DashboardView):
            dashboard.refresh()
        if isinstance(inventory, InventoryView):
            inventory.refresh()
        if isinstance(sales, SalesView):
            sales.refresh_products()
            sales.refresh_cart()
        if isinstance(reports, ReportsView):
            reports.refresh()

    def show_toast(self, message: str, color: str) -> None:
        self.toast.show(message, color)
