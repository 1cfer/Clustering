import pandas as pd
import plotly.express as px
import streamlit as st
from funciones import cargar_datos, filtrar_datos, tabla_resumen, controles_dispersion, descripcion_seleccion, ETIQUETAS

st.set_page_config(page_title="AndesRetail · Tablero", layout="wide")
datos, meta = cargar_datos()
st.title("AndesRetail")
st.caption("Clientes y segmentos comerciales")

with st.sidebar:
    st.header("Filtros")
    segmentos = st.multiselect("Segmento", sorted(datos.Segmento.unique()), default=sorted(datos.Segmento.unique()))
    paises = st.multiselect("País", sorted(datos.Pais.unique()), default=sorted(datos.Pais.unique()))
    categorias = st.multiselect("Categoría favorita", sorted(datos.Categoria_Favorita.unique()), default=sorted(datos.Categoria_Favorita.unique()))
    canales = st.multiselect("Canal principal", sorted(datos.Canal_Principal.unique()), default=sorted(datos.Canal_Principal.unique()))
    minimo, maximo = float(datos.Gasto_Total_USD.min()), float(datos.Gasto_Total_USD.max())
    gasto = st.slider("Gasto total (USD)", minimo, maximo, (minimo, maximo))
    minimo, maximo = float(datos.Recencia_Dias.min()), float(datos.Recencia_Dias.max())
    recencia = st.slider("Recencia (días)", minimo, maximo, (minimo, maximo))
    st.caption("Recencia: días desde la última compra. Menor recencia significa una compra más reciente.")

filtrados = filtrar_datos(datos, segmentos, paises, categorias, canales, gasto, recencia)
st.sidebar.download_button("Descargar selección", filtrados.to_csv(index=False).encode("utf-8-sig"),
                           "clientes_filtrados.csv", "text/csv")

tarjetas = st.columns(4)
tarjetas[0].metric("Clientes seleccionados", f"{len(filtrados):,}")
tarjetas[1].metric("Gasto promedio", f"USD {filtrados.Gasto_Total_USD.mean():,.2f}" if len(filtrados) else "—")
tarjetas[2].metric("Recencia media", f"{filtrados.Recencia_Dias.mean():.1f} días" if len(filtrados) else "—")
tarjetas[3].metric("Satisfacción promedio", f"{filtrados.Puntaje_Satisfaccion.mean():.2f} / 5" if len(filtrados) else "—")

resumen, explorar, tabla = st.tabs(["Resumen", "Explorar", "Datos"])
if filtrados.empty:
    st.info("No hay clientes con esta combinación de filtros. Amplía la selección del panel lateral.")
else:
    with resumen:
        st.subheader("Comparación de segmentos")
        st.caption("Las cifras y descripciones corresponden a los filtros actuales. Se conservan los nombres de los segmentos y sus propuestas comerciales.")
        comparacion = tabla_resumen(filtrados, meta).set_index("Segmento")
        st.table(
            comparacion.style.format({
                "Clientes": "{:,.0f}",
                "Gasto promedio (USD)": "{:,.2f}",
                "Recencia media (días)": "{:.2f}",
                "Satisfacción": "{:.2f}"
            }).set_properties(**{
                "white-space": "normal",
                "overflow-wrap": "anywhere",
                "vertical-align": "top"
            })
        )
        for cluster in sorted(filtrados.Cluster.unique()):
            perfil = meta["perfiles"][str(cluster)]
            with st.expander("Perfil de la selección: " + perfil["nombre"]):
                st.write(descripcion_seleccion(filtrados.loc[filtrados.Cluster.eq(cluster)]))
                st.write("**Propuesta comercial:** " + perfil["oferta"])
                st.caption("Este perfil se recalcula con los filtros actuales. La propuesta comercial corresponde al segmento asignado.")
        st.subheader("Composición de la selección")
        composicion = st.selectbox("Agrupar por", ["Pais", "Categoria_Favorita", "Canal_Principal"], format_func=ETIQUETAS.get)
        conteos = filtrados.groupby([composicion, "Segmento"], observed=True).size().reset_index(name="Clientes")
        figura = px.bar(conteos, x=composicion, y="Clientes", color="Segmento", barmode="stack", labels=ETIQUETAS,
                        color_discrete_sequence=["#226b64", "#b67535"])
        figura.update_layout(margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(figura, use_container_width=True)
    with explorar:
        st.subheader("Relación entre variables")
        st.caption("Cada punto representa un cliente. Los ejes conservan sus unidades originales.")
        controles_dispersion(filtrados, "tablero")
    with tabla:
        st.caption("La descarga del panel lateral incluye únicamente los clientes seleccionados.")
        st.dataframe(filtrados, hide_index=True, use_container_width=True)
