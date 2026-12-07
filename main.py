# main.py
# Capa 3: Controlador Principal del Sistema de Ventas
from servicios import db, pedir_texto, pedir_entero, pedir_float, seleccionar_de_lista
from modelos import Producto, Cliente, Vendedor, Factura, DetalleVenta

# Porcentaje de comisión para los vendedores (0.05 = 5%)
# Puedes cambiarlo fácilmente a 0.10 si deseas 10%
TASA_COMISION = 0.05


def registrar_producto():
    print("\n--- REGISTRO DE PRODUCTO ---")
    id_p = pedir_texto("ID Producto (Ej. P001): ")
    nom = pedir_texto("Nombre del producto: ")
    pre = pedir_float("Precio S/: ", minimo=0.01)
    stk = pedir_entero("Stock inicial: ", minimo=0)

    try:
        nuevo = Producto(id_p, nom, pre, stk)
        db.table("productos").insert(nuevo.to_dict()).execute()
        print("✅ Producto guardado en Supabase.")
    except Exception as e:
        print(f"❌ No se pudo guardar el producto (¿ID repetido?): {e}")


def registrar_cliente():
    print("\n--- REGISTRO DE CLIENTE ---")
    dni = pedir_texto("DNI del cliente: ")
    nom = pedir_texto("Nombre completo: ")
    tipo = pedir_texto("Tipo de cliente (Regular / VIP): ")

    try:
        nuevo = Cliente(dni, nom, tipo)
        db.table("clientes").insert(nuevo.to_dict()).execute()
        print("✅ Cliente registrado en Supabase.")
    except Exception as e:
        print(f"❌ No se pudo registrar el cliente (¿DNI repetido?): {e}")


def registrar_vendedor():
    print("\n--- REGISTRO DE VENDEDOR ---")
    id_v = pedir_texto("ID Vendedor (Ej. V01): ")
    nom = pedir_texto("Nombre completo: ")
    turno = pedir_texto("Turno (Mañana / Tarde / Noche): ")

    try:
        nuevo = Vendedor(id_v, nom, turno)
        db.table("vendedores").insert(nuevo.to_dict()).execute()
        print("✅ Vendedor registrado en Supabase.")
    except Exception as e:
        print(f"❌ No se pudo registrar el vendedor (¿ID repetido?): {e}")


def ver_inventario():
    print("\n--- INVENTARIO ACTUAL ---")
    productos = db.table("productos").select("*").execute().data
    if not productos:
        print("⚠️ No hay productos registrados.")
        return

    for p in productos:
        print(f"[{p['id_prod']}] {p['nombre']} | Precio: S/{float(p['precio']):.2f} | Stock: {p['stock']}")


def modificar_producto():
    print("\n--- MODIFICAR NOMBRE DE PRODUCTO ---")
    productos = db.table("productos").select("*").execute().data

    prod = seleccionar_de_lista(
        "SELECCIONA EL PRODUCTO A MODIFICAR",
        productos,
        lambda p: f"[{p['id_prod']}] {p['nombre']} - S/{float(p['precio']):.2f} (Stock: {p['stock']})"
    )

    if not prod:
        return

    print(f"Nombre actual: {prod['nombre']}")
    nuevo_nombre = pedir_texto("Ingresa el nuevo nombre: ")

    try:
        db.table("productos").update({"nombre": nuevo_nombre}).eq("id_prod", prod["id_prod"]).execute()
        print(f"✅ ¡Listo! El producto [{prod['id_prod']}] ahora se llama '{nuevo_nombre}'.")
    except Exception as e:
        print(f"❌ Error al actualizar el producto: {e}")


def registrar_venta():
    print("\n========== NUEVA VENTA ==========")

    # 1. Cargar datos previos desde Supabase
    clientes = db.table("clientes").select("*").execute().data
    vendedores = db.table("vendedores").select("*").execute().data
    productos = db.table("productos").select("*").gt("stock", 0).execute().data

    if not clientes or not vendedores or not productos:
        print("⚠️ Para vender debes tener al menos 1 cliente, 1 vendedor y 1 producto con stock.")
        return

    # 2. Seleccionar Cliente y Vendedor desde lista numerada
    cliente = seleccionar_de_lista(
        "SELECCIONA EL CLIENTE",
        clientes,
        lambda c: f"{c['nombre']} (DNI: {c['dni']} - {c['tipo_cliente']})"
    )

    vendedor = seleccionar_de_lista(
        "SELECCIONA EL VENDEDOR",
        vendedores,
        lambda v: f"{v['nombre']} (ID: {v['id_vendedor']} - Turno: {v['turno']})"
    )

    nro_factura = pedir_texto("\nNúmero de Factura (Ej. F001): ")

    # 3. Armar el carrito de compras (permite varios productos en una factura)
    carrito = []
    while True:
        disponibles = [p for p in productos if p["stock"] > 0]
        if not disponibles:
            print("⚠️ Ya no quedan productos con stock disponible.")
            break

        prod = seleccionar_de_lista(
            "SELECCIONA UN PRODUCTO",
            disponibles,
            lambda p: f"{p['nombre']} - S/{float(p['precio']):.2f} (Stock: {p['stock']})"
        )

        cantidad = pedir_entero(
            f"¿Cuántas unidades de '{prod['nombre']}' deseas vender? (Máx {prod['stock']}): ",
            minimo=1,
            maximo=prod["stock"]
        )

        subtotal = round(float(prod["precio"]) * cantidad, 2)
        prod["stock"] -= cantidad

        carrito.append({
            "id_prod": prod["id_prod"],
            "nombre": prod["nombre"],
            "precio": float(prod["precio"]),
            "cantidad": cantidad,
            "subtotal": subtotal,
            "stock_final": prod["stock"]
        })

        print(f"➕ Agregado: {cantidad} x {prod['nombre']} = S/{subtotal:.2f}")

        otro = pedir_texto("¿Agregar otro producto a esta factura? (s/n): ").lower()
        if otro != "s":
            break

    if not carrito:
        print("⚠️ Venta cancelada: no se agregaron productos.")
        return

    # 4. Guardar todo en Supabase (Cabecera -> Detalles -> Stock -> Ventas del Vendedor)
    total_venta = round(sum(item["subtotal"] for item in carrito), 2)
    comision_venta = round(total_venta * TASA_COMISION, 2)

    try:
        # A) Insertar cabecera en tabla 'facturas'
        nueva_factura = Factura(nro_factura, cliente["dni"], vendedor["id_vendedor"], total_venta)
        db.table("facturas").insert(nueva_factura.to_dict()).execute()

        # B) Insertar cada ítem en 'detalle_venta' y actualizar stock en 'productos'
        for item in carrito:
            detalle = DetalleVenta(nro_factura, item["id_prod"], item["cantidad"], item["subtotal"])
            db.table("detalle_venta").insert(detalle.to_dict()).execute()

            db.table("productos").update({"stock": item["stock_final"]}).eq("id_prod", item["id_prod"]).execute()

        # C) Actualizar ventas acumuladas del vendedor
        acumulado_actual = float(vendedor.get("ventas_acumuladas") or 0.0)
        nuevo_acumulado = round(acumulado_actual + total_venta, 2)
        db.table("vendedores").update({"ventas_acumuladas": nuevo_acumulado}).eq("id_vendedor", vendedor["id_vendedor"]).execute()

        # 5. Imprimir comprobante en consola
        print("\n" + "=" * 44)
        print(f"🧾 FACTURA N° {nro_factura} REGISTRADA")
        print(f"Cliente : {cliente['nombre']} ({cliente['dni']})")
        print(f"Vendedor: {vendedor['nombre']}")
        print("-" * 44)
        for item in carrito:
            print(f"{item['cantidad']} x {item['nombre']} (S/{item['precio']:.2f}) = S/{item['subtotal']:.2f}")
        print("-" * 44)
        print(f"TOTAL A PAGAR       : S/{total_venta:.2f}")
        print(f"Comisión ganada ({int(TASA_COMISION*100)}%): S/{comision_venta:.2f}")
        print("=" * 44)

    except Exception as e:
        print(f"❌ Error al guardar la venta en Supabase: {e}")


def ver_facturas_y_detalles():
    print("\n========== CONSULTA DE FACTURAS ==========")
    facturas = db.table("facturas").select("*").execute().data

    factura = seleccionar_de_lista(
        "FACTURAS EMITIDAS",
        facturas,
        lambda f: f"Factura {f['nro_factura']} | Cliente DNI: {f['dni_cliente']} | Vendedor: {f['id_vendedor']} | Total: S/{float(f['total']):.2f}"
    )

    if not factura:
        return

    detalles = db.table("detalle_venta").select("*").eq("nro_factura", factura["nro_factura"]).execute().data
    productos = db.table("productos").select("id_prod, nombre").execute().data
    mapa_nombres = {p["id_prod"]: p["nombre"] for p in productos}

    print("\n" + "=" * 45)
    print(f"📄 DETALLE DE FACTURA: {factura['nro_factura']}")
    print(f"Cliente DNI : {factura['dni_cliente']}")
    print(f"Vendedor ID : {factura['id_vendedor']}")
    print("-" * 45)

    if not detalles:
        print("⚠️ Esta factura no tiene detalles registrados.")
    else:
        for d in detalles:
            nombre_prod = mapa_nombres.get(d["id_prod"], d["id_prod"])
            print(f"- {d['cantidad']} x {nombre_prod} -> Subtotal: S/{float(d['subtotal']):.2f}")

    print("-" * 45)
    print(f"TOTAL FACTURA: S/{float(factura['total']):.2f}")
    print("=" * 45)


def ver_comisiones_vendedores():
    print(f"\n========== REPORTE DE COMISIONES ({int(TASA_COMISION * 100)}%) ==========")
    vendedores = db.table("vendedores").select("*").execute().data

    if not vendedores:
        print("⚠️ No hay vendedores registrados.")
        return

    print("1. Ver reporte general de todos los vendedores")
    print("2. Consultar un vendedor específico")
    modo = pedir_texto("Elige una opción (1 o 2): ")

    if modo == "1":
        total_ventas_global = 0.0
        total_comisiones_global = 0.0

        print("\n" + "-" * 65)
        print(f"{'ID':<8} {'VENDEDOR':<22} {'TURNO':<10} {'VENTAS S/':>11} {'COMISIÓN S/':>12}")
        print("-" * 65)

        for v in vendedores:
            ventas = float(v.get("ventas_acumuladas") or 0.0)
            comision = round(ventas * TASA_COMISION, 2)
            total_ventas_global += ventas
            total_comisiones_global += comision
            print(f"{v['id_vendedor']:<8} {v['nombre']:<22} {v['turno']:<10} {ventas:>11.2f} {comision:>12.2f}")

        print("-" * 65)
        print(f"{'TOTALES':<42} {total_ventas_global:>11.2f} {total_comisiones_global:>12.2f}")
        print("-" * 65)

    elif modo == "2":
        vendedor = seleccionar_de_lista(
            "SELECCIONA EL VENDEDOR",
            vendedores,
            lambda v: f"{v['nombre']} (ID: {v['id_vendedor']} - Turno: {v['turno']})"
        )
        if not vendedor:
            return

        ventas = float(vendedor.get("ventas_acumuladas") or 0.0)
        comision = round(ventas * TASA_COMISION, 2)

        # Contamos cuántas facturas ha emitido este vendedor
        facturas_vend = db.table("facturas").select("nro_factura").eq("id_vendedor", vendedor["id_vendedor"]).execute().data

        print("\n" + "=" * 45)
        print(f"🧑‍💼 RESUMEN DEL VENDEDOR: {vendedor['nombre']}")
        print(f"ID / Turno          : {vendedor['id_vendedor']} / {vendedor['turno']}")
        print(f"Facturas emitidas   : {len(facturas_vend)}")
        print(f"Ventas acumuladas   : S/{ventas:.2f}")
        print(f"Comisión acumulada ({int(TASA_COMISION*100)}%): S/{comision:.2f}")
        print("=" * 45)
    else:
        print("⚠️ Opción no válida.")


def mostrar_menu():
    print("\n" + "=" * 42)
    print("🏪 SISTEMA DE VENTAS - 3 CAPAS")
    print("=" * 42)
    print("1. 📦 Registrar Producto")
    print("2. 👥 Registrar Cliente")
    print("3. 🧑‍💼 Registrar Vendedor")
    print("4. 📋 Ver Inventario")
    print("5. ✏️  Modificar Nombre de Producto")
    print("6. 🛒 Realizar Venta (Factura + Detalle)")
    print("7. 🧾 Ver Facturas y sus Detalles")
    print("8. 💰 Ver Comisiones de Vendedores")
    print("9. ❌ Salir")
    print("=" * 42)


# Bucle principal del programa
if __name__ == "__main__":
    while True:
        mostrar_menu()
        opcion = pedir_texto("Seleccione una opción: ")

        if opcion == "1":
            registrar_producto()
        elif opcion == "2":
            registrar_cliente()
        elif opcion == "3":
            registrar_vendedor()
        elif opcion == "4":
            ver_inventario()
        elif opcion == "5":
            modificar_producto()
        elif opcion == "6":
            registrar_venta()
        elif opcion == "7":
            ver_facturas_y_detalles()
        elif opcion == "8":
            ver_comisiones_vendedores()
        elif opcion == "9":
            print("Cerrando el sistema... ¡Hasta pronto! 👋")
            break
        else:
            print("⚠️ Opción no válida. Elige un número del 1 al 9.")
