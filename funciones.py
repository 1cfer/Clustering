from pathlib import Path
import json
import unicodedata
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

NUMERICAS = ["Antiguedad_Meses", "Recencia_Dias", "Frecuencia_Compras", "Gasto_Total_USD",
             "Articulos_Por_Orden", "Descuento_Promedio_Pct", "Puntaje_Satisfaccion"]
CATEGORICAS = ["Pais", "Categoria_Favorita", "Canal_Principal"]
ETIQUETAS = {
    "Antiguedad_Meses": "Antigüedad (meses)", "Recencia_Dias": "Recencia (días)",
    "Frecuencia_Compras": "Compras realizadas", "Gasto_Total_USD": "Gasto total (USD)",
    "Articulos_Por_Orden": "Artículos por orden", "Descuento_Promedio_Pct": "Descuento promedio (%)",
    "Puntaje_Satisfaccion": "Satisfacción (1 a 5)", "Pais": "País",
    "Categoria_Favorita": "Categoría favorita", "Canal_Principal": "Canal principal"
}
BASE = Path(__file__).resolve().parent

def normalizar_datos(datos):
    df = datos.copy()
    auditoria = []
    opciones = {
        "Pais": ["Colombia", "México", "Chile", "Perú", "Argentina"],
        "Categoria_Favorita": ["Tecnología", "Hogar y Decoración", "Moda y Accesorios", "Deportes", "Salud y Belleza"],
        "Canal_Principal": ["App Móvil", "Web Desktop", "Social Commerce"]
    }
    def clave(valor):
        if pd.isna(valor):
            return None
        texto = " ".join(str(valor).strip().casefold().split())
        return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))

    for columna in CATEGORICAS:
        mapa = {clave(valor): valor for valor in opciones[columna]}
        original = df[columna].copy()
        df[columna] = original.map(lambda valor: mapa.get(clave(valor), np.nan))
        cambios = original.notna() & df[columna].notna() & original.ne(df[columna])
        auditoria.append({"Regla": f"Etiquetas uniformadas: {columna}", "Registros": int(cambios.sum())})
    for columna in NUMERICAS:
        df[columna] = pd.to_numeric(df[columna], errors="coerce")

    validas = {
        "Antiguedad_Meses": df.Antiguedad_Meses.ge(0),
        "Recencia_Dias": df.Recencia_Dias.ge(0),
        "Frecuencia_Compras": df.Frecuencia_Compras.ge(1),
        "Gasto_Total_USD": df.Gasto_Total_USD.ge(0),
        "Articulos_Por_Orden": df.Articulos_Por_Orden.ge(1),
        "Descuento_Promedio_Pct": df.Descuento_Promedio_Pct.between(0, 100),
        "Puntaje_Satisfaccion": df.Puntaje_Satisfaccion.between(1, 5)
    }
    for columna in ["Antiguedad_Meses", "Recencia_Dias", "Frecuencia_Compras"]:
        validas[columna] &= df[columna].mod(1).eq(0)
    for columna, valida in validas.items():
        errores = df[columna].notna() & (~valida | ~np.isfinite(df[columna]))
        auditoria.append({"Regla": f"Fuera de dominio: {columna}", "Registros": int(errores.sum())})
        df.loc[errores, columna] = np.nan

    # Límite conservador: la última compra no puede ser anterior al registro.
    incoherentes = df.Recencia_Dias > (df.Antiguedad_Meses + 1) * 31
    auditoria.append({"Regla": "Recencia incompatible con antigüedad", "Registros": int(incoherentes.sum())})
    df.loc[incoherentes, "Recencia_Dias"] = np.nan
    return df, pd.DataFrame(auditoria)

@st.cache_data
def cargar_datos():
    datos = pd.read_csv(BASE / "clientes_segmentados.csv")
    meta = json.loads((BASE / "perfiles.json").read_text(encoding="utf-8"))
    return datos, meta

@st.cache_resource
def cargar_pipeline():
    import joblib
    return joblib.load(BASE / "pipeline.joblib")

def filtrar_datos(datos, segmentos, paises, categorias, canales, gasto, recencia):
    return datos.loc[
        datos.Segmento.isin(segmentos) & datos.Pais.isin(paises)
        & datos.Categoria_Favorita.isin(categorias) & datos.Canal_Principal.isin(canales)
        & datos.Gasto_Total_USD.between(*gasto) & datos.Recencia_Dias.between(*recencia)
    ].copy()

def dispersion(datos, x, y, z=None):
    argumentos = dict(data_frame=datos, x=x, y=y, color="Segmento", labels=ETIQUETAS,
                      hover_data=["CustomerID", "Pais", "Canal_Principal"],
                      color_discrete_sequence=["#226b64", "#b67535", "#5279ac", "#966ca1"])
    if z:
        figura = px.scatter_3d(z=z, **argumentos)
        figura.update_traces(marker_size=4, marker_opacity=0.7)
    else:
        figura = px.scatter(**argumentos)
        figura.update_traces(marker_size=6, marker_opacity=0.6)
    figura.update_layout(margin=dict(l=10, r=10, t=20, b=10), legend_title_text="Segmento")
    return figura

def controles_dispersion(datos, prefijo):
    dimension = st.radio("Vista", ["2D", "3D"], horizontal=True, key=prefijo + "_dimension")
    columnas = st.columns(3 if dimension == "3D" else 2)
    x = columnas[0].selectbox("Eje X", NUMERICAS, index=1, format_func=ETIQUETAS.get, key=prefijo + "_x")
    disponibles = [c for c in NUMERICAS if c != x]
    y = columnas[1].selectbox("Eje Y", disponibles, index=disponibles.index("Gasto_Total_USD") if "Gasto_Total_USD" in disponibles else 0,
                              format_func=ETIQUETAS.get, key=prefijo + "_y")
    z = None
    if dimension == "3D":
        z = columnas[2].selectbox("Eje Z", [c for c in NUMERICAS if c not in [x, y]], format_func=ETIQUETAS.get, key=prefijo + "_z")
    st.plotly_chart(dispersion(datos, x, y, z), use_container_width=True)

def descripcion_seleccion(datos, detallada=True):
    if datos.empty:
        return "No hay clientes en la selección."
    promedios = datos[NUMERICAS].mean()
    if not detallada:
        return (f"Frecuencia media: {promedios.Frecuencia_Compras:.1f} compras. "
                f"Antigüedad media: {promedios.Antiguedad_Meses:.1f} meses.")
    cantidad = len(datos)
    texto = (
        f"La selección contiene {cantidad:,} {'cliente' if cantidad == 1 else 'clientes'} de este segmento. "
        f"Promedios: {promedios.Antiguedad_Meses:.1f} meses de antigüedad, "
        f"{promedios.Frecuencia_Compras:.1f} compras, USD {promedios.Gasto_Total_USD:,.2f} de gasto, "
        f"{promedios.Recencia_Dias:.2f} días de recencia y satisfacción {promedios.Puntaje_Satisfaccion:.2f}/5."
    )
    for columna, etiqueta in [("Pais", "País"), ("Canal_Principal", "Canal"), ("Categoria_Favorita", "Categoría")]:
        conteos = datos[columna].value_counts()
        maximo = conteos.max()
        principales = conteos[conteos.eq(maximo)].index.tolist()
        porcentaje = 100 * maximo / cantidad
        if len(principales) == 1:
            texto += f" {etiqueta} más frecuente: {principales[0]} ({porcentaje:.1f} %)."
        else:
            texto += f" Mayor presencia en {etiqueta.lower()}: {', '.join(principales)} ({porcentaje:.1f} % cada opción)."
    return texto

def tabla_resumen(datos, meta):
    resumen = datos.groupby(["Cluster", "Segmento"], observed=True).agg(
        Clientes=("CustomerID", "count"), Gasto_promedio_USD=("Gasto_Total_USD", "mean"),
        Recencia_media_dias=("Recencia_Dias", "mean"), Satisfaccion=("Puntaje_Satisfaccion", "mean")
    ).reset_index()
    resumen["Descripción"] = resumen.Cluster.map(lambda c: descripcion_seleccion(datos.loc[datos.Cluster.eq(c)], detallada=False))
    resumen["Oferta"] = resumen.Cluster.map(lambda c: meta["perfiles"][str(c)]["oferta_corta"])
    return resumen.drop(columns="Cluster").rename(columns={
        "Gasto_promedio_USD": "Gasto promedio (USD)",
        "Recencia_media_dias": "Recencia media (días)",
        "Satisfaccion": "Satisfacción"
    }).round(2)
