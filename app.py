import streamlit as st
import pandas as pd
from servicios import db
from modelos import Producto, Cliente, Vendedor, Factura, DetalleVenta

TASA_COMISION = 0.05

st.set_page_config(
    page_title="Sistema de Ventas",
    page_icon="🏪",
    layout="wide"
)

st.sidebar.title("🏪 Sistema de Ventas")

opcion = st.sidebar.radio(
    "Menú Principal",
    [
        "📦 Productos e Inventario",
        "👥 Clientes",
        "🧑‍💼 Vendedores",
        "🛒 Realizar Venta",
        "🧾 Facturas y Detalles",
        "💰 Comisiones",
        "📊 Reportes",
    ],
)

# ==========================================
# 1. PRODUCTOS E INVENTARIO
# ==========================================
if opcion == "📦 Productos e Inventario":

    st.header("📦 Gestión de Productos e Inventario")

    tab1, tab2, tab3 = st.tabs([
        "📋 Ver Inventario",
        "➕ Registrar Producto",
        "✏️ Modificar Nombre"
    ])

    # VER INVENTARIO
    with tab1:
        productos = db.table("productos").select("*").execute().data

        if productos:
            st.dataframe(productos, width="stretch")
        else:
            st.info("No hay productos registrados.")

    # REGISTRAR PRODUCTO
    with tab2:
        st.subheader("Registrar Nuevo Producto")

        with st.form("registro_producto"):
            id_p = st.text_input("ID Producto (Ej. P001)")
            nom = st.text_input("Nombre del producto")
            pre = st.number_input("Precio S/", min_value=0.01, step=0.01)
            stk = st.number_input("Stock inicial", min_value=0, step=1)

            guardar = st.form_submit_button("Guardar Producto")

            if guardar:
                if not id_p.strip() or not nom.strip():
                    st.warning("Completa todos los campos.")
                else:
                    try:
                        nuevo = Producto(
                            id_p.strip(),
                            nom.strip(),
                            pre,
                            stk
                        )

                        db.table("productos").insert(
                            nuevo.to_dict()
                        ).execute()

                        st.success("✅ Producto registrado correctamente.")

                    except Exception as e:
                        st.error(f"Error al registrar: {e}")

    # MODIFICAR NOMBRE
    with tab3:
        st.subheader("Modificar Nombre de Producto")

        productos = db.table("productos").select("*").execute().data

        if productos:
            prod = st.selectbox(
                "Selecciona un producto",
                productos,
                format_func=lambda p: f"[{p['id_prod']}] {p['nombre']}"
            )

            st.write("Nombre actual:", prod["nombre"])

            nuevo_nombre = st.text_input("Nuevo nombre")

            if st.button("Actualizar Nombre"):
                if nuevo_nombre.strip():
                    try:
                        db.table("productos").update({
                            "nombre": nuevo_nombre.strip()
                        }).eq(
                            "id_prod", prod["id_prod"]
                        ).execute()

                        st.success("✅ Nombre actualizado correctamente.")

                    except Exception as e:
                        st.error(f"Error al actualizar: {e}")
                else:
                    st.warning("Ingresa el nuevo nombre.")
        else:
            st.info("No hay productos para modificar.")

# ==========================================
# 2. GESTIÓN DE CLIENTES
# ==========================================
elif opcion == "👥 Clientes":

    st.header("👥 Gestión de Clientes")

    tab1, tab2 = st.tabs([
        "📋 Ver Clientes",
        "➕ Registrar Cliente"
    ])

    # VER CLIENTES
    with tab1:
        clientes = db.table("clientes").select("*").execute().data

        if clientes:
            st.dataframe(clientes, width="stretch")
        else:
            st.info("No hay clientes registrados.")

    # REGISTRAR CLIENTE
    with tab2:
        st.subheader("Registrar Nuevo Cliente")

        with st.form("registro_cliente"):

            dni = st.text_input("DNI del cliente", max_chars=8)
            nom = st.text_input("Nombre completo")

            tipo = st.selectbox(
                "Tipo de cliente",
                ["Regular", "VIP"]
            )

            guardar = st.form_submit_button("Guardar Cliente")

            if guardar:
                if len(dni) != 8 or not dni.isdigit():
                    st.warning("Ingresa un DNI válido de 8 dígitos.")

                elif not nom.strip():
                    st.warning("Ingresa el nombre completo.")

                else:
                    try:
                        nuevo = Cliente(
                            dni,
                            nom.strip(),
                            tipo
                        )

                        db.table("clientes").insert(
                            nuevo.to_dict()
                        ).execute()

                        st.success("✅ Cliente registrado correctamente.")

                    except Exception as e:
                        st.error(f"Error al registrar cliente: {e}")

# ==========================================
# 3. GESTIÓN DE VENDEDORES
# ==========================================
elif opcion == "🧑‍💼 Vendedores":

    st.header("🧑‍💼 Gestión de Vendedores")

    tab1, tab2 = st.tabs([
        "📋 Ver Vendedores",
        "➕ Registrar Vendedor"
    ])

    # VER VENDEDORES
    with tab1:
        vendedores = db.table("vendedores").select("*").execute().data

        if vendedores:
            st.dataframe(vendedores, width="stretch")
        else:
            st.info("No hay vendedores registrados.")

    # REGISTRAR VENDEDOR
    with tab2:
        st.subheader("Registrar Nuevo Vendedor")

        with st.form("registro_vendedor"):

            id_v = st.text_input("ID Vendedor (Ej. V001)")
            nom = st.text_input("Nombre completo")

            turno = st.selectbox(
                "Turno de trabajo",
                ["Mañana", "Tarde", "Noche"]
            )

            guardar = st.form_submit_button("Guardar Vendedor")

            if guardar:
                if not id_v.strip() or not nom.strip():
                    st.warning("Completa todos los campos.")
                else:
                    try:
                        nuevo = Vendedor(
                            id_v.strip(),
                            nom.strip(),
                            turno,
                            0.0
                        )

                        db.table("vendedores").insert(
                            nuevo.to_dict()
                        ).execute()

                        st.success("✅ Vendedor registrado correctamente.")

                    except Exception as e:
                        st.error(f"Error al registrar vendedor: {e}")

# ==========================================
# 4. REALIZAR VENTA
# ==========================================
elif opcion == "🛒 Realizar Venta":

    st.header("🛒 Registrar Nueva Venta")

    clientes = db.table("clientes").select("*").execute().data
    vendedores = db.table("vendedores").select("*").execute().data
    productos = db.table("productos").select("*").gt("stock", 0).execute().data

    if "carrito" not in st.session_state:
        st.session_state.carrito = {}

    carrito = st.session_state.carrito

    if "mensaje_venta" in st.session_state:
        st.success(st.session_state.pop("mensaje_venta"))

    if not clientes or not vendedores:
        st.warning("Debes registrar clientes y vendedores antes de realizar una venta.")

    else:
        # DATOS DE LA FACTURA
        st.subheader("📋 Datos de la Factura")

        col1, col2 = st.columns(2)

        with col1:
            cliente = st.selectbox(
                "Selecciona un cliente",
                clientes,
                format_func=lambda c: f"{c['nombre']} - DNI: {c['dni']}"
            )

        with col2:
            vendedor = st.selectbox(
                "Selecciona un vendedor",
                vendedores,
                format_func=lambda v: f"{v['nombre']} - {v['turno']}"
            )

        nro_factura = st.text_input(
            "Número de Factura (Ej. F001)"
        )

        st.divider()

        # AGREGAR PRODUCTOS
        st.subheader("📦 Agregar Productos")

        disponibles = [
            p for p in productos
            if p["stock"] > carrito.get(
                p["id_prod"], {}
            ).get("cantidad", 0)
        ]

        if disponibles:

            prod = st.selectbox(
                "Selecciona un producto",
                disponibles,
                format_func=lambda p: (
                    f"{p['nombre']} - "
                    f"S/ {float(p['precio']):.2f} "
                    f"(Stock: {p['stock']})"
                )
            )

            id_p = prod["id_prod"]

            cantidad_carrito = carrito.get(
                id_p, {}
            ).get("cantidad", 0)

            stock_disponible = prod["stock"] - cantidad_carrito

            cantidad = st.number_input(
                "Cantidad",
                min_value=1,
                max_value=stock_disponible,
                step=1,
                key=f"cantidad_{id_p}_{stock_disponible}"
            )

            if st.button("➕ Agregar al Carrito"):

                nueva_cantidad = cantidad_carrito + cantidad
                precio = float(prod["precio"])

                carrito[id_p] = {
                    "id_prod": id_p,
                    "nombre": prod["nombre"],
                    "precio": precio,
                    "cantidad": nueva_cantidad,
                    "subtotal": round(
                        precio * nueva_cantidad, 2
                    )
                }

                st.rerun()

        else:
            st.info("No hay más productos con stock disponible.")

        st.divider()

        # CARRITO DE COMPRAS
        st.subheader("🛒 Carrito de Compras")

        if carrito:

            st.dataframe(
                list(carrito.values()),
                width="stretch"
            )

            total_venta = round(
                sum(item["subtotal"] for item in carrito.values()),
                2
            )

            comision = round(
                total_venta * TASA_COMISION,
                2
            )

            c1, c2 = st.columns(2)

            c1.metric(
                "Total a Pagar",
                f"S/ {total_venta:.2f}"
            )

            c2.metric(
                "Comisión del Vendedor (5%)",
                f"S/ {comision:.2f}"
            )

            if st.button("🗑️ Vaciar Carrito"):
                carrito.clear()
                st.rerun()

            st.divider()

            # CONFIRMAR Y GUARDAR VENTA
            if st.button(
                "✅ Confirmar Venta",
                type="primary"
            ):

                if not nro_factura.strip():
                    st.warning("Ingresa el número de factura.")

                else:
                    try:
                        numero = nro_factura.strip()

                        # Verificar factura duplicada
                        existente = db.table("facturas").select(
                            "nro_factura"
                        ).eq(
                            "nro_factura", numero
                        ).execute().data

                        if existente:
                            st.error("El número de factura ya existe.")
                            st.stop()

                        # Verificar stock actualizado
                        productos_actuales = db.table(
                            "productos"
                        ).select("*").execute().data

                        mapa_productos = {
                            p["id_prod"]: p
                            for p in productos_actuales
                        }

                        for item in carrito.values():

                            actual = mapa_productos.get(
                                item["id_prod"]
                            )

                            if (
                                actual is None
                                or actual["stock"] < item["cantidad"]
                            ):
                                st.error(
                                    f"Stock insuficiente: {item['nombre']}"
                                )
                                st.stop()

                            if float(actual["precio"]) != item["precio"]:
                                st.error(
                                    "El precio de un producto cambió. "
                                    "Vacía el carrito y vuelve a agregarlo."
                                )
                                st.stop()

                        # GUARDAR FACTURA
                        factura = Factura(
                            numero,
                            cliente["dni"],
                            vendedor["id_vendedor"],
                            total_venta
                        )

                        db.table("facturas").insert(
                            factura.to_dict()
                        ).execute()

                        # GUARDAR DETALLES Y ACTUALIZAR STOCK
                        for item in carrito.values():

                            detalle = DetalleVenta(
                                numero,
                                item["id_prod"],
                                item["cantidad"],
                                item["subtotal"]
                            )

                            db.table("detalle_venta").insert(
                                detalle.to_dict()
                            ).execute()

                            stock_actual = mapa_productos[
                                item["id_prod"]
                            ]["stock"]

                            nuevo_stock = stock_actual - item["cantidad"]

                            db.table("productos").update({
                                "stock": nuevo_stock
                            }).eq(
                                "id_prod", item["id_prod"]
                            ).execute()

                        # ACTUALIZAR VENTAS DEL VENDEDOR
                        acumulado = float(
                            vendedor.get("ventas_acumuladas") or 0
                        )

                        nuevo_acumulado = round(
                            acumulado + total_venta, 2
                        )

                        db.table("vendedores").update({
                            "ventas_acumuladas": nuevo_acumulado
                        }).eq(
                            "id_vendedor",
                            vendedor["id_vendedor"]
                        ).execute()

                        carrito.clear()

                        st.session_state.mensaje_venta = (
                            f"Factura {numero} registrada correctamente. "
                            f"Total: S/ {total_venta:.2f}"
                        )

                        st.rerun()

                    except Exception as e:
                        st.error(f"Error al registrar la venta: {e}")
                        st.warning(
                            "Verifica los registros en Supabase "
                            "antes de intentar nuevamente."
                        )

        else:
            st.info("El carrito de compras está vacío.")

# ==========================================
# 5. FACTURAS Y DETALLES
# ==========================================
elif opcion == "🧾 Facturas y Detalles":

    st.header("🧾 Facturas y Detalles de Venta")

    tab1, tab2 = st.tabs([
        "📋 Ver Facturas",
        "🔍 Detalles de Factura"
    ])

    facturas = db.table("facturas").select("*").execute().data

    # VER FACTURAS
    with tab1:

        st.subheader("Facturas Registradas")

        if facturas:
            st.dataframe(facturas, width="stretch")
        else:
            st.info("No hay facturas registradas.")

    # DETALLES DE FACTURA
    with tab2:

        st.subheader("Consultar Detalles de una Factura")

        if facturas:

            factura = st.selectbox(
                "Selecciona una factura",
                facturas,
                format_func=lambda f: (
                    f"{f['nro_factura']} - "
                    f"S/ {float(f['total']):.2f}"
                )
            )

            nro = factura["nro_factura"]

            detalles = db.table("detalle_venta").select(
                "*"
            ).eq(
                "nro_factura", nro
            ).execute().data

            productos = db.table("productos").select("*").execute().data

            mapa_productos = {
                p["id_prod"]: p["nombre"]
                for p in productos
            }

            st.write("**Número de factura:**", nro)
            st.write("**DNI del cliente:**", factura["dni_cliente"])
            st.write("**ID del vendedor:**", factura["id_vendedor"])
            st.write("**Fecha de emisión:**", factura["fecha_emision"])

            st.divider()

            if detalles:

                tabla_detalles = [
                    {
                        "ID Producto": d["id_prod"],
                        "Producto": mapa_productos.get(
                            d["id_prod"], d["id_prod"]
                        ),
                        "Cantidad": d["cantidad"],
                        "Subtotal (S/)": float(d["subtotal"])
                    }
                    for d in detalles
                ]

                st.dataframe(
                    tabla_detalles,
                    width="stretch"
                )

            else:
                st.info("Esta factura no tiene detalles registrados.")

            st.metric(
                "Total de la Factura",
                f"S/ {float(factura['total']):.2f}"
            )

        else:
            st.info("No hay facturas disponibles para consultar.")

# ==========================================
# 6. COMISIONES
# ==========================================
elif opcion == "💰 Comisiones":

    st.header("💰 Comisiones de Vendedores")

    st.info("Tasa de comisión por venta: 5%")

    vendedores = db.table("vendedores").select("*").execute().data

    if vendedores:

        reporte_comisiones = []

        for v in vendedores:

            ventas = float(v["ventas_acumuladas"] or 0)
            comision = round(ventas * TASA_COMISION, 2)

            reporte_comisiones.append({
                "ID Vendedor": v["id_vendedor"],
                "Vendedor": v["nombre"],
                "Turno": v["turno"],
                "Ventas Acumuladas (S/)": ventas,
                "Comisión (S/)": comision
            })

        total_ventas = sum(
            v["Ventas Acumuladas (S/)"]
            for v in reporte_comisiones
        )

        total_comisiones = sum(
            v["Comisión (S/)"]
            for v in reporte_comisiones
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Vendedores",
            len(vendedores)
        )

        col2.metric(
            "Ventas Acumuladas",
            f"S/ {total_ventas:.2f}"
        )

        col3.metric(
            "Total Comisiones",
            f"S/ {total_comisiones:.2f}"
        )

        st.divider()

        st.subheader("📋 Detalle de Comisiones")

        st.dataframe(
            reporte_comisiones,
            width="stretch"
        )

    else:
        st.info("No hay vendedores registrados.")

# ==========================================
# 7. REPORTES GERENCIALES Y ANALÍTICA
# ==========================================
elif opcion == "📊 Reportes":

    st.header("📊 Reportes del Sistema de Ventas")

    facturas = db.table("facturas").select("*").execute().data
    detalles = db.table("detalle_venta").select("*").execute().data
    productos = db.table("productos").select("*").execute().data
    vendedores = db.table("vendedores").select("*").execute().data

    # ==========================================
    # FILTROS DINÁMICOS
    # ==========================================

    st.subheader("🔎 Filtros de Reportes")

    mapa_vend = {
        v["id_vendedor"]: v["nombre"]
        for v in vendedores
    }

    mapa_turnos = {
        v["id_vendedor"]: v["turno"].strip().upper()
        for v in vendedores
    }

    col1, col2 = st.columns(2)

    with col1:
        filtro_vendedor = st.selectbox(
            "Filtrar por vendedor",
            [None] + list(mapa_vend.keys()),
            format_func=lambda v: (
                "Todos" if v is None
                else f"{mapa_vend[v]} ({v})"
            )
        )

    with col2:
        filtro_turno = st.selectbox(
            "Filtrar por turno",
            ["Todos", "MAÑANA", "TARDE", "NOCHE"]
        )

    facturas = [
        f for f in facturas
        if (
            filtro_vendedor is None
            or f["id_vendedor"] == filtro_vendedor
        )
        and (
            filtro_turno == "Todos"
            or mapa_turnos.get(f["id_vendedor"]) == filtro_turno
        )
    ]

    numeros_facturas = {
        f["nro_factura"] for f in facturas
    }

    detalles = [
        d for d in detalles
        if d["nro_factura"] in numeros_facturas
    ]

    st.divider()

    # ==========================================
    # 1. INDICADORES PRINCIPALES (KPIs)
    # ==========================================

    total_ingresos = round(
        sum(float(f["total"]) for f in facturas), 2
    )

    total_facturas = len(facturas)

    ticket_promedio = (
        round(total_ingresos / total_facturas, 2)
        if total_facturas > 0 else 0
    )

    total_comisiones = round(
        total_ingresos * TASA_COMISION, 2
    )

    k1, k2, k3, k4 = st.columns(4)

    k1.metric(
        "Ingresos Totales",
        f"S/ {total_ingresos:.2f}"
    )

    k2.metric(
        "Facturas Emitidas",
        total_facturas
    )

    k3.metric(
        "Ticket Promedio",
        f"S/ {ticket_promedio:.2f}"
    )

    k4.metric(
        "Comisiones (5%)",
        f"S/ {total_comisiones:.2f}"
    )

    if not facturas:
        st.info("No hay ventas para los filtros seleccionados.")

    st.divider()

    # ==========================================
    # 2. VENTAS Y COMISIONES POR VENDEDOR
    # ==========================================

    st.subheader("🧑‍💼 Ventas y Comisiones por Vendedor")

    ventas_por_vend = {}

    for f in facturas:

        id_v = f["id_vendedor"]

        ventas_por_vend[id_v] = round(
            ventas_por_vend.get(id_v, 0.0)
            + float(f["total"]), 2
        )

    reporte_vendedores = [
        {
            "ID Vendedor": id_v,
            "Vendedor": mapa_vend.get(id_v, id_v),
            "Ventas (S/)": monto,
            "Comisión (S/)": round(
                monto * TASA_COMISION, 2
            )
        }
        for id_v, monto in sorted(
            ventas_por_vend.items(),
            key=lambda x: x[1],
            reverse=True
        )
    ]

    if reporte_vendedores:

        df_vendedores = pd.DataFrame(reporte_vendedores)

        col_t1, col_g1 = st.columns([1.2, 1])

        with col_t1:
            st.dataframe(
                df_vendedores,
                width="stretch",
                hide_index=True
            )

        with col_g1:
            df_grafico = df_vendedores.copy()

            df_grafico["Etiqueta"] = (
                df_grafico["Vendedor"]
                + " ("
                + df_grafico["ID Vendedor"].astype(str)
                + ")"
            )

            st.bar_chart(
                df_grafico,
                x="Etiqueta",
                y="Ventas (S/)"
            )

        st.download_button(
            label="⬇️ Descargar Reporte de Comisiones (CSV)",
            data=df_vendedores.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name="reporte_comisiones.csv",
            mime="text/csv"
        )

    else:
        st.info("No hay ventas de vendedores para mostrar.")

    st.divider()

    # ==========================================
    # 3. PRODUCTOS MÁS VENDIDOS
    # ==========================================

    st.subheader("📦 Productos Más Vendidos")

    mapa_prod = {
        p["id_prod"]: p["nombre"]
        for p in productos
    }

    resumen_prod = {}

    for d in detalles:

        id_p = d["id_prod"]

        if id_p not in resumen_prod:

            resumen_prod[id_p] = {
                "ID Producto": id_p,
                "Producto": mapa_prod.get(id_p, id_p),
                "Unidades Vendidas": 0,
                "Total Vendido (S/)": 0.0
            }

        resumen_prod[id_p]["Unidades Vendidas"] += int(
            d["cantidad"]
        )

        resumen_prod[id_p]["Total Vendido (S/)"] = round(
            resumen_prod[id_p]["Total Vendido (S/)"]
            + float(d["subtotal"]), 2
        )

    ranking_productos = sorted(
        resumen_prod.values(),
        key=lambda x: x["Total Vendido (S/)"],
        reverse=True
    )

    if ranking_productos:

        df_productos = pd.DataFrame(ranking_productos)

        st.dataframe(
            df_productos,
            width="stretch",
            hide_index=True
        )

        st.download_button(
            label="⬇️ Descargar Reporte de Productos (CSV)",
            data=df_productos.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name="reporte_productos_vendidos.csv",
            mime="text/csv"
        )

    else:
        st.info("No hay detalles de venta registrados.")

    st.divider()

    # ==========================================
    # 4. ALERTA DE STOCK BAJO
    # ==========================================

    st.subheader("⚠️ Alerta de Stock Bajo")

    st.caption(
        "Inventario general de productos con menos de 5 unidades."
    )

    stock_bajo = [
        {
            "ID Producto": p["id_prod"],
            "Producto": p["nombre"],
            "Precio (S/)": p["precio"],
            "Stock Actual": p["stock"]
        }
        for p in productos
        if p["stock"] < 5
    ]

    stock_bajo = sorted(
        stock_bajo,
        key=lambda p: p["Stock Actual"]
    )

    if stock_bajo:

        st.warning(
            f"Hay {len(stock_bajo)} productos con stock bajo."
        )

        df_stock = pd.DataFrame(stock_bajo)

        st.dataframe(
            df_stock,
            width="stretch",
            hide_index=True
        )

        st.download_button(
            label="⬇️ Descargar Reporte de Stock Bajo (CSV)",
            data=df_stock.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name="reporte_stock_bajo.csv",
            mime="text/csv"
        )

    else:
        st.success("No hay productos con stock bajo.")

    st.divider()

    # ==========================================
    # 5. EXPORTACIÓN DE FACTURAS
    # ==========================================

    st.subheader("📥 Exportar Reporte de Facturas")

    if facturas:

        df_facturas = pd.DataFrame(facturas)

        st.dataframe(
            df_facturas,
            width="stretch",
            hide_index=True
        )

        st.download_button(
            label="⬇️ Descargar Reporte de Facturas (CSV)",
            data=df_facturas.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name="reporte_facturas.csv",
            mime="text/csv"
        )

    else:
        st.info("No hay facturas disponibles para exportar.")