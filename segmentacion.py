import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from funciones import cargar_datos, cargar_pipeline, normalizar_datos, controles_dispersion, NUMERICAS, CATEGORICAS

st.set_page_config(page_title="AndesRetail · Segmentación", layout="wide")
datos, meta = cargar_datos()
pipeline = cargar_pipeline()
st.title("Segmentación de clientes")
st.caption("K-means · AndesRetail")

explorar, nuevo = st.tabs(["Clústeres", "Nuevo cliente"])
with explorar:
    columnas = st.columns(2)
    columnas[0].metric("Clientes de la cartera", f"{len(datos):,}")
    columnas[1].metric("Segmentos", meta["k"])
    controles_dispersion(datos, "segmentacion")
    st.subheader("Perfiles comerciales")
    for perfil in meta["perfiles"].values():
        with st.expander(perfil["nombre"]):
            st.write(perfil["descripcion"])
            st.write("**Propuesta comercial:** " + perfil["oferta"])
    with st.expander("Elección del número de grupos"):
        evaluacion = pd.DataFrame(meta["evaluacion_k"])
        st.write(f"Se selecciona k = {meta['k']} por su mayor silhouette entre las opciones evaluadas. Se revisó también la curva del codo.")
        st.plotly_chart(px.line(evaluacion, x="k", y="Silhouette", markers=True), use_container_width=True)
        st.plotly_chart(px.line(evaluacion, x="k", y="Inercia", markers=True), use_container_width=True)
        st.caption("Silhouette no es un porcentaje de acierto. Evalúa la separación entre los grupos.")
    with st.expander("Centroides en las unidades originales"):
        st.dataframe(pd.DataFrame(meta["centroides"]), hide_index=True, use_container_width=True)

with nuevo:
    st.subheader("Datos del cliente")
    with st.form("cliente_nuevo"):
        izquierda, derecha = st.columns(2)
        with izquierda:
            pais = st.selectbox("País", meta["opciones"]["Pais"])
            categoria = st.selectbox("Categoría favorita", meta["opciones"]["Categoria_Favorita"])
            canal = st.selectbox("Canal principal", meta["opciones"]["Canal_Principal"] + ["No disponible"])
            antiguedad = st.number_input("Antigüedad (meses)", min_value=0, value=14, step=1)
            recencia = st.number_input("Recencia (días desde la última compra)", min_value=0, value=35, step=1)
        with derecha:
            frecuencia = st.number_input("Compras realizadas", min_value=1, value=7, step=1)
            gasto = st.number_input("Gasto total (USD)", min_value=0.0, value=520.0, step=10.0)
            articulos = st.number_input("Artículos por orden", min_value=1.0, value=2.6, step=0.1)
            descuento = st.number_input("Descuento promedio (%)", min_value=0.0, max_value=100.0, value=11.6, step=0.1)
            satisfaccion = st.number_input("Satisfacción (1 a 5)", min_value=1.0, max_value=5.0, value=4.1, step=0.1)
            sin_satisfaccion = st.checkbox("Satisfacción no disponible")
        calcular = st.form_submit_button("Asignar segmento")

    if calcular:
        if recencia > (antiguedad + 1) * 31:
            st.error("La recencia no puede superar el tiempo que lleva registrado el cliente. Revisa antigüedad y recencia.")
        else:
            entrada = pd.DataFrame([{
                "Pais": pais, "Categoria_Favorita": categoria,
                "Canal_Principal": np.nan if canal == "No disponible" else canal,
                "Antiguedad_Meses": antiguedad, "Recencia_Dias": recencia,
                "Frecuencia_Compras": frecuencia, "Gasto_Total_USD": gasto,
                "Articulos_Por_Orden": articulos, "Descuento_Promedio_Pct": descuento,
                "Puntaje_Satisfaccion": np.nan if sin_satisfaccion else satisfaccion
            }])
            entrada, _ = normalizar_datos(entrada)
            cluster = int(pipeline.predict(entrada[NUMERICAS + CATEGORICAS])[0])
            perfil = meta["perfiles"][str(cluster)]
            st.subheader(perfil["nombre"])
            st.write(perfil["descripcion"])
            st.write("**Propuesta comercial:** " + perfil["oferta"])
            if sin_satisfaccion or canal == "No disponible":
                st.caption("Los valores no disponibles se imputaron con los objetos ajustados de la cartera.")
            st.caption("Se asigna el grupo con el centroide más cercano. No es una probabilidad de compra ni de cancelación.")
