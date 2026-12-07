
    if not st.session_state.get("perfil_guardado"):
        with st.expander("Crear mi perfil de MatchLove"):
            st.write("Completa este formulario una sola vez. Debes tener 18 años o más.")
            with st.form("perfil"):
                nombre = st.text_input("Nombre")
                nickname = st.text_input("Apodo que se mostrará en la web")
                nacimiento = st.date_input(
                    "Fecha de nacimiento",
                    value=None,
                    min_value=date(1900, 1, 1),
                    max_value=date.today(),
                    format="DD/MM/YYYY",
                )
                gustos = st.text_area("¿Qué te gusta?")
                guardar = st.form_submit_button("Guardar mi perfil")

            if guardar:
                if not nombre.strip() or not nickname.strip() or nacimiento is None:
                    st.warning("Completa tu nombre, apodo y fecha de nacimiento.")
                else:
                    hoy = date.today()
                    edad = hoy.year - nacimiento.year - (
                        (hoy.month, hoy.day) < (nacimiento.month, nacimiento.day)
                    )
                    if edad < 18:
                        st.warning("Debes tener al menos 18 años para crear tu perfil.")
                    else:
                        perfil = {
                            "cuenta_id": sesion.user.id,
                            "nombre": nombre.strip(),
                            "nickname": nickname.strip(),
                            "nacimiento": nacimiento.isoformat(),
                            "gustos": gustos.strip(),
                        }
                        try:
                            db.table("usuarios").insert(
                                perfil, returning="minimal"
                            ).execute()
                        except APIError as error:
                            if error.code == "23505":
                                st.warning(
                                    "Ese apodo ya está en uso o tu cuenta ya tiene un perfil. "
                                    "Revisa la lista de abajo."
                                )
                            else:
                                st.error(f"No se pudo guardar el perfil. Código: {error.code}")
                        else:
                            st.session_state.perfil_guardado = True
                            st.rerun()
    else:
        st.success("Tu perfil ya aparece en MatchLove.")

st.subheader("Perfiles registrados")
respuesta = db.table("usuarios").select("nickname, gustos").order("nickname").execute()
usuarios = respuesta.data

st.caption("Fuente de datos: Supabase")
st.write(f"Total de perfiles: {len(usuarios)}")

for usuario in usuarios:
    with st.container(border=True):
        st.subheader(usuario["nickname"])
        st.write(f"Gustos: {usuario['gustos']}")

if sesion and usuarios:
    with st.expander("Reportar usuario"):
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

if sesion and sesion.user.app_metadata.get("matchlove_moderador") is True:
    with st.expander("Panel de moderación"):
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
