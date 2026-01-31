import streamlit as st
import pandas as pd
import requests
import time
import random

# --- CONFIGURACIÓN ---
st.set_page_config(page_title="Comparador ML", layout="wide", page_icon="🛍️")

# --- CREDENCIALES ---
CLIENT_ID = "5442180250177509"
CLIENT_SECRET = "z9fyewJnNHszXEv6ZwWEuxILpeIEfDxR"

# --- CONEXIÓN ---
def obtener_token():
    url = "https://api.mercadolibre.com/oauth/token"
    headers = {'accept': 'application/json', 'content-type': 'application/x-www-form-urlencoded'}
    data = {'grant_type': 'client_credentials', 'client_id': CLIENT_ID, 'client_secret': CLIENT_SECRET}
    try:
        r = requests.post(url, headers=headers, data=data, timeout=5)
        if r.status_code == 200: return r.json()['access_token']
    except: pass
    return None

def buscar_productos(query):
    url = "https://api.mercadolibre.com/sites/MLC/search"
    params = {'q': query, 'limit': 50}
    token = obtener_token()
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'application/json'
    }
    if token: headers['Authorization'] = f'Bearer {token}'

    try:
        r = requests.get(url, headers=headers, params=params, timeout=10)
        # Reintento Anónimo si falla credencial
        if r.status_code == 403:
            if 'Authorization' in headers: del headers['Authorization']
            time.sleep(0.5)
            r = requests.get(url, headers=headers, params=params, timeout=10)

        if r.status_code == 200: return procesar(r.json())
    except Exception as e: st.error(f"Error: {e}")
    return pd.DataFrame()

def procesar(data):
    lista = []
    if "results" not in data: return pd.DataFrame()
    for item in data["results"]:
        precio = item.get("price", 0)
        original = item.get("original_price")
        seller = item.get("seller", {}).get("nickname", "Desconocido")
        if item.get("official_store_id"): seller = f"Tienda Oficial ({seller})"
        
        desc = ""
        if original and original > precio:
            pct = int(((original - precio)/original)*100)
            desc = f"{pct}% OFF"

        lista.append({
            "Imagen": item.get("thumbnail", "").replace("http://", "https://"),
            "Producto": item.get("title"),
            "Precio": precio,
            "Precio Final": f"${precio:,.0f}".replace(",", "."),
            "Descuento": desc,
            "Vendedor": seller,
            "Enlace": item.get("permalink")
        })
    return pd.DataFrame(lista)

# --- INTERFAZ ---
st.title("🔎 Comparador de Precios ML")
q = st.text_input("Producto:", placeholder="Ej: iPhone 15")
if st.button("Buscar", type="primary"):
    if q:
        with st.spinner("Buscando..."):
            df = buscar_productos(q)
            if not df.empty:
                col1, col2, col3 = st.columns(3)
                col1.metric("Mínimo", f"${df['Precio'].min():,.0f}".replace(",", "."))
                col2.metric("Promedio", f"${df['Precio'].mean():,.0f}".replace(",", "."))
                col3.metric("Máximo", f"${df['Precio'].max():,.0f}".replace(",", "."))
                
                df = df.sort_values("Precio")
                st.data_editor(
                    df[["Imagen", "Producto", "Precio Final", "Descuento", "Vendedor", "Enlace"]],
                    column_config={
                        "Imagen": st.column_config.ImageColumn(width="small"),
                        "Enlace": st.column_config.LinkColumn("Ver"),
                    },
                    use_container_width=True, height=800, hide_index=True
                )
            else: st.warning("Sin resultados.")
