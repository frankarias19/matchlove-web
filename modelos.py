# modelos.py

class Producto:
    def __init__(self, id_prod, nombre, precio, stock):
        self.id_prod = id_prod
        self.nombre = nombre
        self.precio = precio
        self.stock = stock

    def to_dict(self):
        return {
            "id_prod": self.id_prod,
            "nombre": self.nombre,
            "precio": self.precio,
            "stock": self.stock
        }


class Cliente:
    def __init__(self, dni, nombre, tipo_cliente="Regular"):
        self.dni = dni
        self.nombre = nombre
        self.tipo_cliente = tipo_cliente

    def to_dict(self):
        return {
            "dni": self.dni,
            "nombre": self.nombre,
            "tipo_cliente": self.tipo_cliente
        }


class Vendedor:
    def __init__(self, id_vendedor, nombre, turno, ventas_acumuladas=0.0):
        self.id_vendedor = id_vendedor
        self.nombre = nombre
        self.turno = turno
        self.ventas_acumuladas = ventas_acumuladas

    def to_dict(self):
        return {
            "id_vendedor": self.id_vendedor,
            "nombre": self.nombre,
            "turno": self.turno,
            "ventas_acumuladas": self.ventas_acumuladas
        }


class Factura:
    def __init__(self, nro_factura, dni_cliente, id_vendedor, total):
        self.nro_factura = nro_factura
        self.dni_cliente = dni_cliente
        self.id_vendedor = id_vendedor
        self.total = total

    def to_dict(self):
        return {
            "nro_factura": self.nro_factura,
            "dni_cliente": self.dni_cliente,
            "id_vendedor": self.id_vendedor,
            "total": self.total
        }


class DetalleVenta:
    def __init__(self, nro_factura, id_prod, cantidad, subtotal):
        # Nota: id_detalle no se envía porque es SERIAL (autoincremental en Supabase)
        self.nro_factura = nro_factura
        self.id_prod = id_prod
        self.cantidad = cantidad
        self.subtotal = subtotal

    def to_dict(self):
        return {
            "nro_factura": self.nro_factura,
            "id_prod": self.id_prod,
            "cantidad": self.cantidad,
            "subtotal": self.subtotal
        }