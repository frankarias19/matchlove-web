# servicios.py
import streamlit as st
from supabase import create_client, Client

# ==========================================
# 1. CONEXIÓN A SUPABASE
# ==========================================
URL = st.secrets["SUPABASE_URL"]
KEY = st.secrets["SUPABASE_KEY"]

db: Client = create_client(URL, KEY)


# ==========================================
# 2. VALIDACIONES DE ENTRADA
# ==========================================
def pedir_texto(mensaje):
    """Pide un texto obligatorio (no permite vacío)."""
    while True:
        valor = input(mensaje).strip()
        if valor != "":
            return valor
        print("❌ Error: Este campo no puede estar vacío.")


def pedir_entero(mensaje, minimo=None, maximo=None):
    """Pide un número entero y opcionalmente valida un rango."""
    while True:
        try:
            numero = int(input(mensaje))
            if minimo is not None and numero < minimo:
                print(f"❌ Error: El valor debe ser mayor o igual a {minimo}.")
                continue
            if maximo is not None and numero > maximo:
                print(f"❌ Error: El valor debe ser menor o igual a {maximo}.")
                continue
            return numero
        except ValueError:
            print("❌ Error: Ingresa un número entero válido.")


def pedir_float(mensaje, minimo=0.0):
    """Pide un número decimal mayor o igual al mínimo."""
    while True:
        try:
            numero = float(input(mensaje))
            if numero < minimo:
                print(f"❌ Error: El valor no puede ser menor a {minimo}.")
                continue
            return numero
        except ValueError:
            print("❌ Error: Ingresa un número decimal válido (Ej. 25.50).")


# ==========================================
# 3. SELECTOR DIDÁCTICO DE LISTAS
# ==========================================
def seleccionar_de_lista(titulo, registros, texto_item):
    """
    Muestra una lista numerada de registros de Supabase y devuelve
    el diccionario completo del elemento elegido por el usuario.
    """
    if not registros:
        print(f"⚠️ No hay registros disponibles en: {titulo}")
        return None

    print(f"\n--- {titulo} ---")
    for indice, item in enumerate(registros, start=1):
        print(f"{indice}. {texto_item(item)}")

    eleccion = pedir_entero("Elige un número de la lista: ", minimo=1, maximo=len(registros))
    return registros[eleccion - 1]