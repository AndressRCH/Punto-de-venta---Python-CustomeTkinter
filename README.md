# Punto de Venta con CustomTkinter

Aplicacion POS de escritorio construida en Python con `CustomTkinter` y `SQLite`.

## Modulos incluidos

- Dashboard con indicadores clave
- Inventario de productos
- Registro y cobro de ventas
- Historial de ventas
- Alertas de stock bajo
- Resumen de articulos mas vendidos
- Busqueda por nombre, SKU o categoria
- Persistencia local con SQLite

## Estructura

- `main.py`: punto de entrada
- `pos_system/database.py`: base de datos y esquema
- `pos_system/services.py`: logica de negocio
- `pos_system/ui.py`: componentes y vistas
- `pos_system/app.py`: aplicacion principal

## Ideas de crecimiento

- Usuarios y roles
- Corte de caja por turno
- Tickets PDF o impresion termica
- Clientes frecuentes y credito
- Proveedores y compras
- Escaneo de codigo de barras
- Integracion con facturacion y pagos
- Respaldos automaticos

## Ejecucion

1. Instala dependencias:

```bash
pip install -r requirements.txt
```

2. Ejecuta:

```bash
python main.py
```

## Notas

La base de datos se genera automaticamente en `data/pos.db`.
