from datetime import date, datetime, timedelta, timezone
import unicodedata
from html import escape

import pandas as pd
import streamlit as st
from postgrest.exceptions import APIError
from supabase import create_client

st.set_page_config(page_title="MatchLove", page_icon="💗", layout="wide")
st.markdown("""
<style>
[data-testid="stHeading"] h1 {letter-spacing:-.045em}
[data-testid="stSidebar"] {border-right:1px solid #ba67843b}
[data-testid="stMetric"] {padding:1rem;border:1px solid #b879963b;border-radius:14px}
</style>
""", unsafe_allow_html=True)

TEMAS = ["Música", "Cine", "Videojuegos", "Deportes", "Viajes", "Lectura", "Cocina",
         "Arte", "Naturaleza", "Baile", "Fotografía", "Tecnología", "Mascotas", "Café"]
ICONOS = ["💗", "🌻", "🦊", "🐼", "🌙", "🎧", "🦋", "🌊", "🎨", "🪐"]
SINONIMOS = {"Cine": ["peliculas"], "Deportes": ["deporte", "futbol"],
             "Baile": ["bailar"], "Lectura": ["leer"], "Viajes": ["viajar"]}
if "supabase" not in st.session_state:
    st.session_state.supabase = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
db = st.session_state.supabase
sesion = db.auth.get_session()


def normalizar(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto.casefold())
                   if not unicodedata.combining(c))


def temas_del_perfil(perfil):
    # Incorpora los gustos de texto de las primeras versiones, como "Musica y peliculas".
    palabras = set(normalizar(perfil.get("gustos") or "").replace(",", " ").replace(".", " ").split())
    return [tema for tema in TEMAS if tema in (perfil.get("intereses") or [])
            or palabras.intersection([normalizar(tema), *SINONIMOS.get(tema, [])])]


def filtrar(perfiles, texto, elegidos):
    consulta = normalizar(texto.strip())
    return [p for p in perfiles if consulta in normalizar(p["nickname"])
            and (not elegidos or set(elegidos).intersection(temas_del_perfil(p)))]


COLORES = {"Rosa": "#ad3569", "Coral": "#af4935", "Lavanda": "#7558a5",
           "Océano": "#226d95", "Bosque": "#347255"}
PORTADAS = {
    "Aurora": "radial-gradient(ellipse at 90% 0%, #ffffff69, transparent 48%)",
    "Órbitas": "repeating-radial-gradient(circle at 85% 115%, transparent 0 18px, #ffffff38 19px 21px, transparent 22px 30px)",
    "Ondas": "repeating-linear-gradient(135deg, transparent 0 16px, #ffffff26 16px 21px, transparent 21px 38px)",
    "Minimalista": "linear-gradient(105deg, transparent 70%, #ffffff22 70%)",
}


def dibujar_portada(perfil, color, portada):
    fondo = COLORES.get(color, COLORES["Rosa"])
    motivo = PORTADAS.get(portada, PORTADAS["Aurora"])
    apodo = escape(perfil["nickname"])
    icono = escape(perfil["avatar"])
    st.markdown(
        f'<div style="padding:1.4rem;border-radius:14px;color:white;background-color:{fondo};'
        f'background-image:{motivo};overflow-wrap:anywhere">'
        f'<span style="background:#211b29cc;padding:.25em .55em;border-radius:8px;'
        f'font-size:1.35rem;font-weight:700">{icono} {apodo}</span></div>',
        unsafe_allow_html=True,
    )


def personalizar_estilo(perfil):
    estilo = (db.table("usuarios").select("color_perfil,portada")
              .eq("nickname", perfil["nickname"]).single().execute().data)
    st.subheader("Estilo de perfil")
    izquierda, derecha = st.columns(2)
    color = izquierda.selectbox("Color del perfil", list(COLORES),
                                index=list(COLORES).index(estilo["color_perfil"]))
    portada = derecha.selectbox("Diseño de portada", list(PORTADAS),
                                index=list(PORTADAS).index(estilo["portada"]))
    st.caption("Vista previa")
    dibujar_portada(perfil, color, portada)
    if st.button("Guardar estilo"):
        db.rpc("ml_guardar_estilo", {"p_color": color, "p_portada": portada}).execute()
        st.success("Tu portada ya aparece en Descubrir.")


def abrir_pendientes():
    st.session_state.abrir_avisos = True


@st.fragment(run_every="30s")
def notificaciones():
    try:
        total = db.rpc("ml_invitaciones_pendientes").execute().data
    except APIError:
        st.caption("No se pudo actualizar el contador de invitaciones.")
        return
    etiqueta = f"🔔 Notificaciones ({total})"
    if total:
        if st.button(etiqueta, help="Abrir invitaciones pendientes"):
            abrir_pendientes()
            st.rerun()
    else:
        st.caption(etiqueta)


def catalogo():
    encontrados = []
    while True:
        pagina = (db.table("usuarios").select("nickname,gustos,avatar,biografia,intereses,color_perfil,portada")
                  .order("nickname").range(len(encontrados), len(encontrados) + 199).execute().data)
        encontrados.extend(pagina)
        if len(pagina) < 200:
            return encontrados


def editar(perfil):
    st.subheader("Datos del perfil")
    with st.form("personalizar"):
        izq, der = st.columns(2)
        nombre = izq.text_input("Nombre privado", value=perfil.get("nombre", ""))
        nick = der.text_input("Apodo público", value=perfil.get("nickname", ""))
        nacimiento = izq.date_input("Fecha de nacimiento privada",
            value=date.fromisoformat(perfil["nacimiento"]) if perfil else None,
            min_value=date(1900, 1, 1), max_value=date.today(), format="DD/MM/YYYY")
        icono = der.selectbox("Icono del perfil", ICONOS, index=ICONOS.index(perfil.get("avatar","💗")))
        bio = st.text_area("Sobre mí", value=perfil.get("biografia",""), max_chars=280)
        propios = st.pills("Mis gustos", TEMAS, selection_mode="multi", default=perfil.get("intereses", []))
        otros = st.text_input("Otros gustos (texto libre)", value=perfil.get("gustos",""))
        busca = st.pills("Gustos que busco en otra persona", TEMAS, selection_mode="multi",
                         default=perfil.get("preferencias", []))
        if st.form_submit_button("Guardar mi perfil", type="primary"):
            if not nombre.strip() or not nick.strip() or nacimiento is None:
                st.warning("Completa tu nombre, apodo y fecha de nacimiento.")
            elif (date.today().year - nacimiento.year -
                  ((date.today().month,date.today().day) < (nacimiento.month,nacimiento.day))) < 18:
                st.warning("Debes tener 18 años para crear un perfil.")
            else:
                try:
                    db.rpc("ml_guardar_ficha", {"p_nombre":nombre,"p_nick":nick,
                        "p_nacimiento":nacimiento.isoformat(),"p_gustos":otros,"p_avatar":icono,
                        "p_bio":bio,"p_intereses":propios,"p_preferencias":busca}).execute()
                except APIError as e:
                    st.error("Ese apodo ya está en uso." if e.code=="23505" else f"No se guardó el perfil ({e.code}).")
                else:
                    st.session_state.pop("filtro_gustos", None)
                    st.session_state.aviso = "Perfil guardado."
                    st.rerun()


def invitar_desde_ficha(nick):
    st.session_state.menu = "🗓️ Citas"
    st.session_state.invitado_previo = nick


def descubrir(perfil):
    st.title("💘 Descubrir")
    texto = st.text_input("Buscar por apodo", placeholder="🔎  Escribe el apodo completo o una parte")
    seleccion = st.pills("Filtrar por gustos · coincide al menos uno", TEMAS, selection_mode="multi",
                         default=perfil.get("preferencias", []), key="filtro_gustos")
    resultados = filtrar(catalogo(), texto, seleccion)
    st.caption(f"{len(resultados)} perfiles encontrados")
    if not resultados:
        st.info("Prueba con otra parte del apodo o quita un filtro.")
        return
    pagina = 1
    if len(resultados) > 12:
        pagina = st.selectbox("Página de resultados", range(1,(len(resultados)+11)//12+1))
    likes = set()
    if perfil:
        likes = {r["nickname"] for r in db.rpc("ml_mis_likes").execute().data}
    invitables = {r["apodo"] for r in db.rpc("ml_directorio").execute().data if not r["es_mi_perfil"]} if perfil else set()
    for indice, usuario in enumerate(resultados[(pagina-1)*12:pagina*12]):
        if indice % 2 == 0:
            columnas = st.columns(2)
        nick = usuario["nickname"]
        with columnas[indice%2].container(border=True):
            dibujar_portada(usuario, usuario["color_perfil"], usuario["portada"])
            etiquetas = temas_del_perfil(usuario)
            if etiquetas:
                st.caption("  ·  ".join(etiquetas))
            propio = nick == perfil.get("nickname")
            if st.button("Ver perfil", key=f"abrir_{nick}"):
                if perfil and not propio and texto.strip():
                    db.rpc("ml_accion_perfil", {"p_nick":nick,"p_accion":"buscar"}).execute()
                st.session_state.ficha_abierta = nick
            if st.session_state.get("ficha_abierta")==nick:
                st.text(usuario["biografia"] or "Este perfil aún no tiene una presentación.")
                if usuario["gustos"]:
                    st.text("Gustos: " + usuario["gustos"])
            if nick in invitables and st.session_state.get("ficha_abierta") == nick:
                st.button("Invitar a una cita", key=f"invitar_{nick}",
                          on_click=invitar_desde_ficha, args=(nick,))
            if perfil and not propio:
                marcado = nick in likes
                if st.button("♥ Quitar me gusta" if marcado else "♡ Me gusta", key=f"like_{nick}"):
                    db.rpc("ml_accion_perfil", {"p_nick":nick,"p_accion":"quitar" if marcado else "like"}).execute()
                    st.rerun()


def estadisticas():
    st.title("📊 Reportes del sistema")
    datos = db.rpc("ml_estadisticas").execute().data
    metricas = {"Citas aceptadas ya transcurridas":"citas", "Búsquedas con apertura":"busquedas",
                "Solicitudes rechazadas":"rechazos", "Me gusta recibidos":"likes"}
    for columna, (titulo, campo) in zip(st.columns(4), metricas.items()):
        columna.metric(titulo, datos[campo])
    st.divider()
    secciones = [
        ("🗓️ Más citas", "citas", "Citas aceptadas cuya hora ya pasó. Cada participante suma una."),
        ("🔎 Más buscados", "busquedas", "Aperturas de un perfil desde una búsqueda por apodo. Una por persona y perfil al día, en hora de Perú."),
        ("✋ Más rechazos emitidos", "rechazos", "Solicitudes que la persona invitada respondió con Rechazar."),
        ("💗 Más populares", "likes", "Personas distintas que mantienen un Me gusta en ese perfil.")
    ]
    for titulo, clave, detalle in secciones:
        st.subheader(titulo)
        st.caption(detalle)
        filas = sorted((r for r in datos["filas"] if r[clave]>0), key=lambda r:(-r[clave],r["apodo"].casefold()))
        if not filas:
            st.info("Todavía no hay actividad para este ranking.")
            continue
        tabla = pd.DataFrame([{"Apodo": r["apodo"], "Total": r[clave]} for r in filas])
        izq, der = st.columns([1,1.4])
        izq.dataframe(tabla, hide_index=True, use_container_width=True)
        der.bar_chart(tabla.head(10), x="Apodo", y="Total", color="#dc527c", horizontal=True, sort=False)


def cumple_18(nacimiento, hoy):
    if nacimiento is None:
        return False
    edad = hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))
    return edad >= 18


def acceso():
    st.title("🔑 Mi cuenta")
    opcion = st.radio(
        "Mi cuenta",
        ["Iniciar sesión", "Crear cuenta"],
        horizontal=True,
    )

    with st.form("acceso", clear_on_submit=True):
        correo = st.text_input("Correo electrónico")
        clave = st.text_input("Contraseña", type="password")
        if opcion == "Crear cuenta":
            hoy_peru = datetime.now(timezone(timedelta(hours=-5))).date()
            nacimiento = st.date_input(
                "Fecha de nacimiento (debes tener 18 años cumplidos)",
                value=None, min_value=date(1900, 1, 1), max_value=hoy_peru,
                format="DD/MM/YYYY",
            )
        enviar = st.form_submit_button(opcion)

    if enviar:
        if not correo.strip() or not clave:
            st.warning("Escribe tu correo y tu contraseña.")
        elif opcion == "Crear cuenta" and nacimiento is None:
            st.warning("Ingresa tu fecha de nacimiento.")
        elif opcion == "Crear cuenta" and not cumple_18(nacimiento, hoy_peru):
            st.warning("Debes tener al menos 18 años para crear una cuenta en MatchLove.")
        elif opcion == "Crear cuenta" and len(clave) < 8:
            st.warning("Elige una contraseña de al menos 8 caracteres.")
        else:
            credenciales = {"email": correo.strip(), "password": clave}
            try:
                if opcion == "Crear cuenta":
                    credenciales["options"] = {"data": {"ml_nacimiento": nacimiento.isoformat()}}
                    acceso = db.auth.sign_up(credenciales)
                else:
                    acceso = db.auth.sign_in_with_password(credenciales)
            except Exception:
                if opcion == "Crear cuenta":
                    st.error(
                        "No se pudo crear la cuenta. Si ya te registraste, "
                        "elige Iniciar sesión."
                    )
                else:
                    st.error("No se pudo iniciar sesión. Revisa tu correo y contraseña.")
            else:
                if acceso.session:
                    st.rerun()
                else:
                    st.info("Revisa tu correo para confirmar la cuenta antes de entrar.")


def reportar():
    usuarios = catalogo()
    if not usuarios:
        st.info("Aún no hay perfiles activos.")
        return
    with st.expander("Reportar usuario", expanded=True):
        with st.form("reportar_usuario"):
            apodo = st.selectbox("Usuario que deseas reportar", [u["nickname"] for u in usuarios])
            motivo = st.text_area("Motivo del reporte", max_chars=1000)
            enviar_reporte = st.form_submit_button("Enviar reporte")

        if enviar_reporte:
            if not motivo.strip():
                st.warning("Escribe el motivo del reporte.")
            else:
                try:
                    db.rpc(
                        "reportar_usuario",
                        {"p_nickname": apodo, "p_motivo": motivo.strip()},
                    ).execute()
                except APIError as error:
                    if error.code == "22023":
                        st.warning("Elige otro perfil activo y escribe un motivo válido.")
                    else:
                        st.error(f"No se pudo guardar el reporte. Código: {error.code}")
                else:
                    st.success("Reporte registrado correctamente.")


def moderacion():
    with st.expander("Panel de moderación", expanded=True):
        if st.button("Ver reportes"):
            try:
                reportes = (
                    db.table("reportes")
                    .select("creado_en, usuario_reportado, motivo")
                    .order("creado_en", desc=True)
                    .execute()
                )
            except APIError as error:
                st.error(f"No se pudieron cargar los reportes. Código: {error.code}")
            else:
                if reportes.data:
                    st.dataframe(reportes.data, hide_index=True)
                else:
                    st.info("Todavía no hay reportes.")


def citas():
    directorio = db.rpc("ml_directorio").execute().data
    hora_peru = timezone(timedelta(hours=-5))
    ahora = datetime.now(hora_peru)
    st.subheader("Citas")
    if "aviso_cita" in st.session_state:
        st.success(st.session_state.pop("aviso_cita"))

    otros = [persona["apodo"] for persona in directorio if not persona["es_mi_perfil"]]
    with st.expander("Solicitar cita", expanded=bool(st.session_state.get("invitado_previo"))):
        if not otros:
            st.info("Para enviar una cita se necesita otra cuenta con un perfil activo.")
        else:
            with st.form("nueva_cita"):
                previo = st.session_state.get("invitado_previo")
                invitado = st.selectbox("Invitar a", otros, index=otros.index(previo) if previo in otros else 0)
                fecha = st.date_input("Fecha de la cita", min_value=ahora.date(),
                                      value=ahora.date() + timedelta(days=1), format="DD/MM/YYYY")
                hora = st.time_input("Hora de Perú", value=datetime.strptime("18:00", "%H:%M").time())
                lugar = st.text_input("Lugar del encuentro", max_chars=200)
                solicitar = st.form_submit_button("Enviar solicitud")
            if solicitar:
                inicio = datetime.combine(fecha, hora, tzinfo=hora_peru)
                if inicio <= datetime.now(hora_peru) or not lugar.strip():
                    st.warning("Elige una fecha y hora futuras y escribe el lugar del encuentro.")
                else:
                    try:
                        db.rpc("ml_solicitar_cita", {
                            "p_apodo": invitado, "p_inicio": inicio.isoformat(), "p_lugar": lugar.strip(),
                        }).execute()
                    except APIError as error:
                        if error.code == "23505":
                            st.warning("Ya enviaste una solicitud a esa persona para esa fecha y hora.")
                        else:
                            st.error(f"No se pudo enviar la solicitud. Código: {error.code}")
                    else:
                        st.session_state.aviso_cita = "Solicitud enviada."
                        st.rerun()

    st.button("Actualizar mis citas")
    try:
        citas = db.rpc("ml_mis_citas").execute().data
    except APIError as error:
        st.error(f"No se pudieron consultar tus citas. Código: {error.code}")
    else:
        with st.expander("Ver mis citas", expanded=True):
            pendientes = st.checkbox("Solo invitaciones recibidas pendientes", key="solo_pendientes")
            if pendientes:
                citas = [c for c in citas if c["recibida"] and c["estado"] == "Pendiente"
                         and datetime.fromisoformat(c["inicio"]) > ahora]
            if not citas:
                st.info("No tienes invitaciones pendientes." if pendientes else "Aún no tienes citas.")
            for cita in citas:
                inicio = datetime.fromisoformat(cita["inicio"]).astimezone(hora_peru)
                with st.container(border=True):
                    st.write(f"{cita['solicitante']} → {cita['invitado']}")
                    st.write(f"{inicio:%d/%m/%Y a las %H:%M} (Perú) · {cita['lugar']}")
                    st.write(f"Estado: {cita['estado']}")
                    if cita["recibida"] and cita["estado"] == "Pendiente" and inicio > ahora:
                        with st.form(f"responder_{cita['id']}"):
                            decision = st.radio("Responder solicitud de cita",
                                                ["Aceptar", "Rechazar"], index=None,
                                                key=f"decision_{cita['id']}")
                            responder = st.form_submit_button("Confirmar respuesta")
                        if responder:
                            if decision is None:
                                st.warning("Elige Aceptar o Rechazar.")
                            else:
                                try:
                                    db.rpc("ml_responder_cita", {
                                        "p_id": cita["id"],
                                        "p_estado": "Aceptada" if decision == "Aceptar" else "Rechazada",
                                    }).execute()
                                except APIError:
                                    st.warning("No se pudo responder. Pulsa Actualizar mis citas.")
                                else:
                                    st.session_state.aviso_cita = "Respuesta guardada."
                                    st.rerun()


def buzon():
    st.title("📬 Buzón de sugerencias")
    with st.form("enviar_sugerencia", clear_on_submit=True):
        mensaje = st.text_area("¿Qué mejorarías en MatchLove?", max_chars=1000)
        enviar = st.form_submit_button("Enviar sugerencia")
    if enviar:
        if not mensaje.strip():
            st.warning("Escribe una sugerencia.")
        else:
            try:
                db.table("sugerencias").insert({"mensaje": mensaje.strip()}, returning="minimal").execute()
            except APIError as error:
                st.error(f"No se pudo enviar la sugerencia ({error.code}).")
            else:
                st.success("Sugerencia enviada. Gracias por compartir tu idea.")


def administrar():
    with st.expander("Sugerencias recibidas"):
        if st.button("Ver sugerencias"):
            filas = db.table("sugerencias").select("creado_en,mensaje").order("creado_en", desc=True).execute().data
            if filas:
                st.dataframe(filas, hide_index=True)
            else:
                st.info("Todavía no hay sugerencias.")

    with st.expander("Panel administrador", expanded=True):
        if st.button("Ver usuarios registrados"):
            try:
                filas = db.rpc("ml_ver_usuarios_admin").execute().data
            except APIError as error:
                st.error(f"No se pudo cargar el panel. Código: {error.code}")
            else:
                if filas:
                    st.dataframe(filas, hide_index=True)
                else:
                    st.info("Todavía no hay usuarios registrados.")


def mostrar_app():
    perfil = {}
    secciones = ["💘 Descubrir"]
    if sesion:
        fichas = db.rpc("ml_mi_ficha").execute().data
        perfil = fichas[0] if fichas else {}
        secciones.extend(["🎨 Mi perfil", "🗓️ Citas", "🚩 Reportar usuario", "📬 Buzón de sugerencias"])
        permisos = sesion.user.app_metadata
        if permisos.get("matchlove_moderador") is True:
            secciones.append("🛡️ Moderación")
        if permisos.get("matchlove_admin") is True:
            secciones.append("👥 Administración")
        secciones.append("📊 Reportes del sistema")
    else:
        secciones.append("🔑 Mi cuenta")

    st.sidebar.title("💗 MatchLove")
    if perfil:
        st.sidebar.write(f"{perfil['avatar']}  {perfil['nickname']}")
    if st.session_state.pop("abrir_avisos", False) and perfil:
        st.session_state.menu = "🗓️ Citas"
        st.session_state.solo_pendientes = True
    pagina = st.sidebar.radio("Menú principal", secciones, key="menu")
    if perfil:
        with st.sidebar:
            notificaciones()
    if sesion and st.sidebar.button("Cerrar sesión"):
        db.auth.sign_out()
        for clave in list(st.session_state):
            del st.session_state[clave]
        st.rerun()
    if "aviso" in st.session_state:
        st.success(st.session_state.pop("aviso"))

    if pagina == "💘 Descubrir":
        if not sesion:
            st.caption("Para crear una cuenta o iniciar sesión, abre Mi cuenta en el menú.")
        elif not perfil:
            st.info("Abre Mi perfil para elegir tus gustos y empezar a enviar citas.")
        descubrir(perfil)
    elif pagina == "🔑 Mi cuenta":
        acceso()
    elif pagina == "🎨 Mi perfil":
        st.title("🎨 Mi perfil")
        if perfil:
            personalizar_estilo(perfil)
        editar(perfil)
    elif pagina == "🗓️ Citas":
        if perfil:
            citas()
        else:
            st.info("Completa Mi perfil para solicitar una cita.")
    elif pagina == "📬 Buzón de sugerencias":
        buzon()
    elif pagina == "🚩 Reportar usuario":
        reportar()
    elif pagina == "🛡️ Moderación":
        moderacion()
    elif pagina == "👥 Administración":
        administrar()
    elif pagina == "📊 Reportes del sistema":
        estadisticas()


try:
    mostrar_app()
except APIError as error:
    st.error(f"No se pudo completar la operación en Supabase ({error.code}). "
             "Comprueba las actualizaciones SQL del proyecto MatchLove, incluida la 10.")
