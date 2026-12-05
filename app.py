from html import escape
import pandas as pd
import plotly.express as px
import streamlit as st
from funciones import cargar_datos, filtrar_datos, tabla_resumen, descripcion_seleccion, NUMERICAS, ETIQUETAS

st.set_page_config(page_title="AndesRetail · Tablero", layout="wide")
st.markdown("""
<style>
.block-container{max-width:1500px;padding-top:1.7rem;padding-bottom:3rem;}
h1,h2,h3{letter-spacing:-.025em;}
h2{font-size:1.55rem!important;} h3{font-size:1.2rem!important;}
[data-testid="stSidebar"]{border-right:1px solid rgba(128,128,128,.18);}
[data-testid="stMetric"]{padding:18px 20px;border:1px solid rgba(128,128,128,.22);border-left:4px solid #27877c;border-radius:14px;background:rgba(128,128,128,.035);}
[data-testid="stMetricLabel"]{font-size:.9rem;} [data-testid="stMetricValue"]{font-size:1.8rem;font-weight:600;}
[data-baseweb="tag"]{background-color:rgba(39,135,124,.14)!important;color:inherit!important;border:1px solid rgba(39,135,124,.28)!important;}
[data-baseweb="tab-list"]{gap:28px;} [data-baseweb="tab"]{padding:15px 0;}
[data-baseweb="tab"][aria-selected="true"]{color:#27877c;} [data-baseweb="tab-highlight"]{background-color:#27877c;}
[data-testid="stDecoration"]{background:#27877c;}
[data-testid="stTable"] table{width:100%;}
[data-testid="stTable"] th,[data-testid="stTable"] td{padding:12px!important;vertical-align:top;word-break:normal;}
.retail-banner{display:flex;justify-content:space-between;align-items:center;gap:24px;padding:28px 32px;border-radius:20px;background:linear-gradient(115deg,#142d38,#235957);color:#f6faf9;margin-bottom:24px;border:1px solid rgba(140,190,185,.24);}
.retail-brand{font-size:.82rem;letter-spacing:.15em;font-weight:650;color:#add9ce;margin-bottom:9px;}
.retail-title{font-size:2.1rem;font-weight:650;letter-spacing:-.04em;line-height:1.2;margin:0 0 8px;color:#f6faf9;}
.retail-subtitle{font-size:.98rem;color:#d1e3df;line-height:1.5;}
.retail-scope{text-align:right;font-size:.92rem;max-width:35%;line-height:1.6;}
.retail-scope-label{color:#add9ce;font-size:.78rem;text-transform:uppercase;letter-spacing:.08em;margin-bottom:4px;}
.profile-badge{display:inline-block;padding:5px 10px;border-radius:8px;border:1px solid currentColor;font-size:.86rem;font-weight:600;margin-bottom:10px;}
.offer-box{padding:16px 18px;border:1px solid rgba(128,128,128,.20);border-left:4px solid;border-radius:12px;background:rgba(128,128,128,.045);margin:14px 0 4px;}
.offer-title{font-size:.9rem;font-weight:700;margin-bottom:8px;}
.offer-box p{font-size:.98rem;line-height:1.65;margin:0;}
@media(max-width:768px){.block-container{padding:1rem;} .retail-banner{padding:22px;flex-direction:column;align-items:flex-start;gap:14px;} .retail-title{font-size:1.75rem;} .retail-scope{text-align:left;max-width:100%;} [data-testid="stMetric"]{padding:14px;}}
</style>
""", unsafe_allow_html=True)

datos, meta = cargar_datos()
orden = sorted(meta["perfiles"], key=int)
colores = {meta["perfiles"][c]["nombre"]: ["#B17B49", "#27877C", "#5C7EB7", "#A06C9E"][i % 4] for i, c in enumerate(orden)}
opciones = {
    "segmentos": sorted(datos.Segmento.unique()), "paises": sorted(datos.Pais.unique()),
    "categorias": sorted(datos.Categoria_Favorita.unique()), "canales": sorted(datos.Canal_Principal.unique())
}
limite_gasto = (float(datos.Gasto_Total_USD.min()), float(datos.Gasto_Total_USD.max()))
limite_recencia = (float(datos.Recencia_Dias.min()), float(datos.Recencia_Dias.max()))

with st.sidebar:
    st.header("Filtros de clientes")
    st.caption("La selección se aplica a todo el tablero.")
    segmentos = st.multiselect("Segmento", opciones["segmentos"], default=opciones["segmentos"], key="filtro_segmentos")
    paises = st.multiselect("País", opciones["paises"], default=opciones["paises"], key="filtro_paises")
    categorias = st.multiselect("Categoría favorita", opciones["categorias"], default=opciones["categorias"], key="filtro_categorias")
    canales = st.multiselect("Canal principal", opciones["canales"], default=opciones["canales"], key="filtro_canales")
    gasto = st.slider("Gasto total (USD)", *limite_gasto, value=limite_gasto, key="filtro_gasto")
    recencia = st.slider("Recencia (días)", *limite_recencia, value=limite_recencia, key="filtro_recencia")
    st.caption("Recencia = días desde la última compra. Un valor menor indica una compra más reciente.")

filtrados = filtrar_datos(datos, segmentos, paises, categorias, canales, gasto, recencia)
st.sidebar.download_button("Descargar selección", filtrados.to_csv(index=False).encode("utf-8-sig"),
                           "clientes_filtrados.csv", "text/csv", use_container_width=True)

ambito = "Todos los países" if len(paises) == len(opciones["paises"]) else ", ".join(paises) if paises else "Sin países seleccionados"
st.markdown(f"""
<div class="retail-banner">
  <div><div class="retail-brand">ANDESRETAIL</div><h1 class="retail-title">Tablero de clientes</h1>
  <div class="retail-subtitle">Perfiles de compra y propuestas comerciales por segmento.</div></div>
  <div class="retail-scope"><div class="retail-scope-label">Selección actual</div><strong>{escape(ambito)}</strong>
  </div>
</div>
""", unsafe_allow_html=True)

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
        st.subheader("Perfiles y propuestas comerciales")
        st.caption("Los datos del perfil se recalculan con la selección. El nombre del segmento y su estrategia se mantienen.")
        grupos_visibles = sorted(filtrados.Cluster.unique())
        espacios = st.columns(len(grupos_visibles))
        for espacio, cluster in zip(espacios, grupos_visibles):
            perfil = meta["perfiles"][str(cluster)]
            grupo = filtrados.loc[filtrados.Cluster.eq(cluster)]
            color = colores[perfil["nombre"]]
            with espacio:
                with st.container(border=True):
                    st.markdown(f'<span class="profile-badge" style="color:{color}">Perfil de la selección</span>', unsafe_allow_html=True)
                    st.subheader(perfil["nombre"])
                    st.write(descripcion_seleccion(grupo))
                    st.markdown(f'<div class="offer-box" style="border-left-color:{color}"><div class="offer-title">Propuesta comercial</div><p>{escape(perfil["oferta"])}</p></div>', unsafe_allow_html=True)

        st.subheader("Comparación de segmentos")
        comparacion = tabla_resumen(filtrados, meta).set_index("Segmento")
        st.table(comparacion.style.format({
            "Clientes": "{:,.0f}", "Gasto promedio (USD)": "{:,.2f}",
            "Recencia media (días)": "{:.2f}", "Satisfacción": "{:.2f}"
        }).set_properties(**{"vertical-align": "top"})
          .set_properties(subset=["Descripción", "Oferta"], **{"white-space": "normal", "overflow-wrap": "break-word", "text-align": "left"})
          .set_properties(subset=["Clientes", "Gasto promedio (USD)", "Recencia media (días)", "Satisfacción"], **{"white-space": "nowrap", "font-weight": "600"}))

        with st.container(border=True):
            st.subheader("Composición de la selección")
            composicion = st.selectbox("Agrupar por", ["Pais", "Categoria_Favorita", "Canal_Principal"], format_func=ETIQUETAS.get)
            conteos = filtrados.groupby([composicion, "Segmento"], observed=True).size().reset_index(name="Clientes")
            categorias_ordenadas = conteos.groupby(composicion, observed=True).Clientes.sum().sort_values(ascending=False).index.tolist()
            figura = px.bar(conteos, y=composicion, x="Clientes", color="Segmento", orientation="h", text="Clientes",
                            barmode="stack", labels=ETIQUETAS, color_discrete_map=colores,
                            category_orders={composicion: categorias_ordenadas, "Segmento": list(colores)})
            figura.update_traces(textposition="inside", hovertemplate="%{y}<br>%{x} clientes<extra>%{fullData.name}</extra>")
            figura.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=80),
                                  legend=dict(orientation="h", y=-0.2, x=0, title_text=""),
                                  uniformtext_minsize=11, uniformtext_mode="hide", xaxis_title="Clientes")
            st.plotly_chart(figura, use_container_width=True)

    with explorar:
        with st.container(border=True):
            st.subheader("Relación entre variables")
            st.caption("Cada punto representa un cliente de la selección actual. Los colores identifican los mismos segmentos del resumen.")
            dimension = st.radio("Vista", ["2D", "3D"], horizontal=True, key="tablero_dimension")
            ejes = st.columns(3 if dimension == "3D" else 2)
            x = ejes[0].selectbox("Eje X", NUMERICAS, index=1, format_func=ETIQUETAS.get, key="tablero_x")
            disponibles = [c for c in NUMERICAS if c != x]
            y = ejes[1].selectbox("Eje Y", disponibles,
                                 index=disponibles.index("Gasto_Total_USD") if "Gasto_Total_USD" in disponibles else 0,
                                 format_func=ETIQUETAS.get, key="tablero_y")
            z = ejes[2].selectbox("Eje Z", [c for c in NUMERICAS if c not in [x, y]], format_func=ETIQUETAS.get, key="tablero_z") if dimension == "3D" else None
            argumentos = dict(data_frame=filtrados, x=x, y=y, color="Segmento", labels=ETIQUETAS,
                              hover_data=["CustomerID", "Pais", "Canal_Principal"], color_discrete_map=colores,
                              category_orders={"Segmento": list(colores)})
            figura = px.scatter_3d(z=z, **argumentos) if z else px.scatter(**argumentos)
            figura.update_traces(marker=dict(size=4 if z else 6, opacity=0.7))
            figura.update_layout(height=550, margin=dict(l=15, r=15, t=85, b=35),
                                  legend=dict(orientation="h", y=1.12, x=0, title_text=""))
            if z:
                figura.update_layout(scene=dict(aspectmode="cube", camera=dict(eye=dict(x=1.5, y=1.5, z=1))))
            st.plotly_chart(figura, use_container_width=True)
            st.caption("Los ejes conservan sus unidades originales. Cambiar la vista no modifica el modelo ni los segmentos.")

    with tabla:
        st.subheader("Clientes de la selección")
        st.caption("El botón Descargar selección del panel lateral exporta estos mismos clientes.")
        etiquetas_tabla = {**ETIQUETAS, "CustomerID": "Cliente", "Cluster": "Clúster"}
        st.dataframe(filtrados.rename(columns=etiquetas_tabla), hide_index=True, use_container_width=True)

