from html import escape
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from funciones import cargar_datos, cargar_pipeline, normalizar_datos, NUMERICAS, CATEGORICAS, ETIQUETAS

st.set_page_config(page_title="AndesRetail · Segmentación", layout="wide")
st.markdown("""
<style>
.block-container {max-width:1500px; padding-top:1.7rem; padding-bottom:3rem;}
h1 {letter-spacing:-.025em; font-weight:650 !important;}
h2,h3 {letter-spacing:-.025em;}
[data-testid="stMetric"] {padding:18px 20px; border:1px solid rgba(128,128,128,.22); border-left:4px solid #27877c; border-radius:14px; background:rgba(128,128,128,.035);}
[data-testid="stMetricLabel"] {font-size:.9rem;}
[data-testid="stMetricValue"] {font-size:1.8rem; font-weight:600;}
[data-baseweb="tab-list"] {gap:24px;}
[data-baseweb="tab"] {padding-top:14px; padding-bottom:14px;}
[data-testid="stForm"] {border-radius:18px; padding:24px;}
.segment-tag {display:inline-block; padding:5px 10px; border-radius:8px; font-size:.85rem; font-weight:600; border:1px solid currentColor; margin-bottom:8px;}
.result-heading {font-size:1.5rem; font-weight:600; letter-spacing:-.025em; margin:5px 0 12px;}
@media(max-width:768px) {.block-container{padding:1.1rem;}  [data-testid="stForm"]{padding:16px;}}

[data-baseweb="tag"]{background-color:rgba(39,135,124,.14)!important;color:inherit!important;border:1px solid rgba(39,135,124,.28)!important;}
[data-baseweb="tab"][aria-selected="true"]{color:#27877c;} [data-baseweb="tab-highlight"]{background-color:#27877c;}
[data-testid="stDecoration"]{background:#27877c;}
.retail-banner{display:flex;justify-content:space-between;align-items:center;gap:24px;padding:28px 32px;border-radius:20px;background:linear-gradient(115deg,#142d38,#235957);color:#f6faf9;margin-bottom:24px;border:1px solid rgba(140,190,185,.24);}
.retail-brand{font-size:.82rem;letter-spacing:.15em;font-weight:650;color:#add9ce;margin-bottom:9px;}
.retail-title{font-size:2.1rem;font-weight:650;letter-spacing:-.04em;line-height:1.2;margin:0 0 8px;color:#f6faf9;}
.retail-subtitle{font-size:.98rem;color:#d1e3df;line-height:1.5;}
.retail-scope{text-align:right;font-size:.92rem;max-width:35%;line-height:1.6;}
.retail-scope-label{color:#add9ce;font-size:.78rem;text-transform:uppercase;letter-spacing:.08em;margin-bottom:4px;}
.offer-box{padding:16px 18px;border:1px solid rgba(128,128,128,.20);border-left:4px solid;border-radius:12px;background:rgba(128,128,128,.045);margin:14px 0 4px;}
.offer-title{font-size:.9rem;font-weight:700;margin-bottom:8px;}
.offer-box p{font-size:.98rem;line-height:1.65;margin:0;}
[data-baseweb="tab-highlight"]{background-color:#27877c;}
[data-testid="stFormSubmitButton"] button{background:#27877c;border-color:#27877c;color:white;}
[data-testid="stFormSubmitButton"] button:hover{background:#226e65;border-color:#226e65;color:white;}
@media(max-width:768px){.retail-banner{padding:22px;flex-direction:column;align-items:flex-start;gap:14px;}.retail-title{font-size:1.75rem;}.retail-scope{text-align:left;max-width:100%;}}
</style>
""", unsafe_allow_html=True)

datos, meta = cargar_datos()
pipeline = cargar_pipeline()
perfiles = meta["perfiles"]
orden = sorted(perfiles, key=int)
colores = {perfiles[c]["nombre"]: ["#B17B49", "#27877C", "#5C7EB7", "#A06C9E"][i % 4] for i, c in enumerate(orden)}
centroides = pd.DataFrame(meta["centroides"])
centroides["Segmento"] = centroides.Cluster.map(lambda c: perfiles[str(c)]["nombre"])

st.markdown("""
<div class="retail-banner">
  <div><div class="retail-brand">ANDESRETAIL</div><h1 class="retail-title">Segmentación de clientes</h1>
  <div class="retail-subtitle">Exploración de grupos y asignación de clientes.</div></div>
  <div class="retail-scope"><div class="retail-scope-label">Modelo</div><strong>K-means</strong><br>Cartera completa</div>
</div>
""", unsafe_allow_html=True)
indicadores = st.columns(3)
indicadores[0].metric("Clientes", f"{len(datos):,}")
indicadores[1].metric("Segmentos", meta["k"])
indicadores[2].metric("Países", datos.Pais.nunique())

mapa, perfiles_tab, nuevo, modelo_tab = st.tabs(["Mapa de clientes", "Perfiles", "Asignar cliente", "Modelo"])

with mapa:
    st.subheader("Explora los segmentos")
    st.caption("Cada punto es un cliente. Cambia los ejes para comparar sus patrones de compra.")
    ajustes = st.columns([3, 1, 1])
    visibles = ajustes[0].multiselect("Segmentos visibles", list(colores), default=list(colores), key="mapa_segmentos")
    dimension = ajustes[1].radio("Vista", ["2D", "3D"], horizontal=True, key="mapa_dimension")
    mostrar_centroides = ajustes[2].checkbox("Mostrar centroides", value=True,
                                          help="Los rombos son los promedios numéricos de cada grupo; no son clientes.")
    ejes = st.columns(3 if dimension == "3D" else 2)
    x = ejes[0].selectbox("Eje X", NUMERICAS, index=1, format_func=ETIQUETAS.get, key="mapa_x")
    opciones_y = [c for c in NUMERICAS if c != x]
    y = ejes[1].selectbox("Eje Y", opciones_y,
                         index=opciones_y.index("Frecuencia_Compras") if "Frecuencia_Compras" in opciones_y else 0,
                         format_func=ETIQUETAS.get, key="mapa_y")
    z = None
    if dimension == "3D":
        z = ejes[2].selectbox("Eje Z", [c for c in NUMERICAS if c not in [x, y]],
                             format_func=ETIQUETAS.get, key="mapa_z")
    vista = datos.loc[datos.Segmento.isin(visibles)]
    if vista.empty:
        st.info("Selecciona al menos un segmento para mostrar el mapa.")
    else:
        argumentos = dict(data_frame=vista, x=x, y=y, color="Segmento", labels=ETIQUETAS,
                          color_discrete_map=colores, category_orders={"Segmento": list(colores)},
                          hover_data={"CustomerID": True, "Pais": True, "Canal_Principal": True,
                                      "Gasto_Total_USD": ":,.2f", "Puntaje_Satisfaccion": ":.2f"})
        figura = px.scatter_3d(z=z, **argumentos) if z else px.scatter(**argumentos)
        figura.update_traces(marker=dict(size=4 if z else 6, opacity=0.7))
        if mostrar_centroides:
            centros = centroides.loc[centroides.Segmento.isin(visibles)]
            marcador = dict(size=9 if z else 15, symbol="diamond",
                            color=centros.Segmento.map(colores).tolist(), line=dict(color="white", width=2))
            centro_args = dict(x=centros[x], y=centros[y], mode="markers", marker=marcador,
                               customdata=centros.Segmento, name="Centroides",
                               hovertemplate="Centroide · %{customdata}<extra></extra>")
            figura.add_trace(go.Scatter3d(z=centros[z], **centro_args) if z else go.Scatter(**centro_args))
        figura.update_layout(height=600, margin=dict(l=15, r=15, t=85, b=35),
                              legend=dict(orientation="h", y=1.12, x=0, title_text=""))
        if z:
            figura.update_layout(scene=dict(aspectmode="cube", camera=dict(eye=dict(x=1.5, y=1.5, z=1))))
        st.plotly_chart(figura, use_container_width=True)
        st.caption(f"{len(vista):,} de {len(datos):,} clientes visibles. Los ejes muestran unidades originales; el modelo usa las diez variables preparadas.")
        if mostrar_centroides:
            st.caption("Rombo = centroide del grupo proyectado sobre los ejes elegidos.")

with perfiles_tab:
    st.subheader("Qué caracteriza a cada grupo")
    st.caption("Promedios de toda la cartera. Las estrategias son propuestas comerciales para cada segmento.")
    tarjetas = st.columns(len(orden))
    for columna, cluster in zip(tarjetas, orden):
        perfil = perfiles[cluster]
        grupo = datos.loc[datos.Cluster.eq(int(cluster))]
        promedios = grupo[NUMERICAS].mean()
        color = colores[perfil["nombre"]]
        with columna:
            with st.container(border=True):
                st.markdown(f'<span class="segment-tag" style="color:{color}">{len(grupo):,} clientes · {100*len(grupo)/len(datos):.1f} %</span>', unsafe_allow_html=True)
                st.subheader(perfil["nombre"])
                st.write(perfil["resumen"])
                c1, c2 = st.columns(2)
                c1.metric("Compras promedio", f"{promedios.Frecuencia_Compras:.1f}")
                c2.metric("Gasto promedio", f"USD {promedios.Gasto_Total_USD:,.2f}")
                c3, c4 = st.columns(2)
                c3.metric("Recencia media", f"{promedios.Recencia_Dias:.1f} días")
                c4.metric("Satisfacción", f"{promedios.Puntaje_Satisfaccion:.2f} / 5")
                st.markdown(f'<div class="offer-box" style="border-left-color:{color}"><div class="offer-title">Propuesta comercial</div><p>{escape(perfil["oferta"])}</p></div>', unsafe_allow_html=True)
                with st.expander("Ver perfil completo"):
                    st.write(perfil["descripcion"])

def cargar_ejemplo(cluster):
    grupo = datos.loc[datos.Cluster.eq(int(cluster))]
    indice = (grupo.Gasto_Total_USD - grupo.Gasto_Total_USD.median()).abs().idxmin()
    fila = grupo.loc[indice]
    for campo in NUMERICAS + CATEGORICAS:
        valor = fila[campo]
        st.session_state["cliente_" + campo] = int(round(valor)) if campo in NUMERICAS[:3] else float(valor) if campo in NUMERICAS else str(valor)
    st.session_state["cliente_sin_satisfaccion"] = False
    st.session_state.pop("resultado_segmentacion", None)

def limpiar_formulario():
    for clave in list(st.session_state):
        if clave.startswith("cliente_"):
            del st.session_state[clave]
    st.session_state.pop("resultado_segmentacion", None)

with nuevo:
    st.subheader("Consulta el segmento de un cliente")
    st.caption("Completa sus datos o carga un ejemplo de la cartera para probar el formulario.")
    botones = st.columns([2, 2, 1])
    for boton, cluster in zip(botones, orden):
        nombre = "Ejemplo: menor frecuencia" if cluster == orden[0] else "Ejemplo: mayor valor"
        boton.button(nombre, on_click=cargar_ejemplo, args=(cluster,), use_container_width=True)
    botones[-1].button("Limpiar", on_click=limpiar_formulario, use_container_width=True)

    with st.form("cliente_nuevo"):
        st.markdown("**Perfil y canal de compra**")
        c1, c2, c3 = st.columns(3)
        pais = c1.selectbox("País", meta["opciones"]["Pais"], key="cliente_Pais")
        categoria = c2.selectbox("Categoría favorita", meta["opciones"]["Categoria_Favorita"], key="cliente_Categoria_Favorita")
        canal = c3.selectbox("Canal principal", meta["opciones"]["Canal_Principal"] + ["No disponible"], key="cliente_Canal_Principal")
        st.markdown("**Historial de compras**")
        c1, c2, c3 = st.columns(3)
        antiguedad = c1.number_input("Antigüedad (meses)", min_value=0, value=14, step=1, key="cliente_Antiguedad_Meses")
        recencia = c2.number_input("Recencia (días)", min_value=0, value=35, step=1,
                                   help="Días desde la última compra.", key="cliente_Recencia_Dias")
        frecuencia = c3.number_input("Compras realizadas", min_value=1, value=7, step=1, key="cliente_Frecuencia_Compras")
        c1, c2, c3 = st.columns(3)
        gasto = c1.number_input("Gasto total (USD)", min_value=0.0, value=520.0, step=10.0, key="cliente_Gasto_Total_USD")
        articulos = c2.number_input("Artículos por orden", min_value=1.0, value=2.6, step=0.1, key="cliente_Articulos_Por_Orden")
        descuento = c3.number_input("Descuento promedio (%)", min_value=0.0, max_value=100.0, value=11.6, step=0.1, key="cliente_Descuento_Promedio_Pct")
        st.markdown("**Experiencia del cliente**")
        c1, c2 = st.columns(2)
        satisfaccion = c1.number_input("Satisfacción (1 a 5)", min_value=1.0, max_value=5.0, value=4.1, step=0.1, key="cliente_Puntaje_Satisfaccion")
        sin_satisfaccion = c2.checkbox("Satisfacción no disponible", key="cliente_sin_satisfaccion")
        calcular = st.form_submit_button("Asignar segmento", type="primary", use_container_width=True)

    if calcular:
        st.session_state.pop("resultado_segmentacion", None)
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
            st.session_state["resultado_segmentacion"] = {
                "cluster": cluster, "entrada": entrada,
                "imputados": sin_satisfaccion or canal == "No disponible"
            }

    resultado = st.session_state.get("resultado_segmentacion")
    if resultado:
        perfil = perfiles[str(resultado["cluster"])]
        color = colores[perfil["nombre"]]
        with st.container(border=True):
            st.caption("Resultado de la última consulta")
            st.markdown(f'<div class="result-heading" style="color:{color}">{escape(perfil["nombre"])}</div>', unsafe_allow_html=True)
            st.write(perfil["resumen"])
            st.markdown(f'<div class="offer-box" style="border-left-color:{color}"><div class="offer-title">Propuesta comercial</div><p>{escape(perfil["oferta"])}</p></div>', unsafe_allow_html=True)
            if resultado["imputados"]:
                st.caption("Los valores desconocidos se completaron con los imputadores guardados.")
            with st.expander("Datos de esta consulta"):
                st.dataframe(resultado["entrada"].rename(columns=ETIQUETAS), hide_index=True, use_container_width=True)
            st.caption("Asignación al centroide más cercano. El modelo no se reentrena y la consulta no agrega un cliente al tablero.")

with modelo_tab:
    st.subheader("Cómo se eligieron los grupos")
    st.write(f"Se probaron entre 2 y 10 grupos. Se seleccionó k = {meta['k']} por el mayor silhouette entre las opciones evaluadas.")
    st.metric("Silhouette seleccionado", f"{meta['silhouette']:.3f}")
    st.caption("Mide separación entre grupos, de −1 a 1. No es una exactitud ni un porcentaje de acierto.")
    evaluacion = pd.DataFrame(meta["evaluacion_k"])
    codo, sil = st.columns(2)
    for espacio, variable, titulo in [(codo, "Inercia", "Curva del codo"), (sil, "Silhouette", "Separación de los grupos")]:
        figura = px.line(evaluacion, x="k", y=variable, markers=True, title=titulo,
                         labels={"k":"Número de grupos"}, color_discrete_sequence=["#27877C"])
        figura.add_vline(x=meta["k"], line_dash="dot", line_color="#B17B49")
        figura.update_layout(height=340, margin=dict(l=15, r=15, t=55, b=20))
        espacio.plotly_chart(figura, use_container_width=True)
    with st.expander("Resultados por número de grupos"):
        st.dataframe(evaluacion.round(4), hide_index=True, use_container_width=True)
    with st.expander("Centroides en las unidades originales"):
        st.dataframe(centroides.rename(columns=ETIQUETAS).drop(columns="Cluster"), hide_index=True, use_container_width=True)
    st.caption("Preparación: StandardScaler, KNNImputer, imputación categórica y OneHotEncoder. CustomerID no participa en el agrupamiento.")

