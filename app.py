import streamlit as st
from supabase import create_client

st.set_page_config(page_title="MatchLove", page_icon="💗")
st.title("💗 MatchLove")
st.subheader("Perfiles registrados")

supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"],
)

respuesta = (
    supabase.table("usuarios")
    .select("nickname, gustos")
    .order("nickname")
    .execute()
)
usuarios = respuesta.data

st.caption("Fuente de datos: Supabase")
st.write(f"Total de perfiles: {len(usuarios)}")

for usuario in usuarios:
    with st.container(border=True):
        st.subheader(usuario["nickname"])
        st.write(f"Gustos: {usuario['gustos']}")
