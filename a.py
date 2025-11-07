# ==========================================================
# Descripción: Dashboard interactivo de ventas con filtros y gráficos
# ==========================================================

import streamlit as st
import pandas as pd

# Configuración general de la página (título, ícono y formato)
st.set_page_config(page_title="Dashboard de Ventas", page_icon="📊", layout="wide")

# Título principal del dashboard
st.title("📊 Dashboard de Ventas")

st.write("Carga un archivo CSV con las columnas de Región, Vendedor, Unidades Vendidas y Ventas Totales.")

# === 1. CARGA DE ARCHIVO ===
# Permite al usuario subir un archivo CSV
uploaded_file = st.file_uploader("📂 Cargar archivo CSV", type=["csv"])

if uploaded_file is not None:
    # Intentamos leer el archivo con codificación UTF-8
    # Si hay error (acentos o caracteres especiales), usamos Latin-1
    try:
        df = pd.read_csv(uploaded_file, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(uploaded_file, encoding="latin-1")

    # Normalizamos los nombres de las columnas a minúsculas para facilitar su búsqueda
    cols = {c.lower(): c for c in df.columns}

    # --- Identificamos la columna de Región ---
    col_region = None
    for posible in ["region", "región"]:
        if posible in cols:
            col_region = cols[posible]
            break

    # --- Identificamos o construimos la columna de Vendedor ---
    col_vendedor = None
    if "vendedor" in cols:
        col_vendedor = cols["vendedor"]
    elif "nombre" in cols and "apellido" in cols:
        # Si vienen separadas, las unimos en una sola columna
        df["VENDEDOR"] = df[cols["nombre"]].astype(str) + " " + df[cols["apellido"]].astype(str)
        col_vendedor = "VENDEDOR"

    # --- Identificamos la columna de Unidades Vendidas ---
    col_unidades = None
    for posible in ["unidades_vendidas", "unidades vendidas", "unidades"]:
        if posible in cols:
            col_unidades = cols[posible]
            break

    # --- Identificamos la columna de Ventas Totales ---
    col_ventas = None
    for posible in ["ventas_totales", "venta_total", "ventas totales", "monto", "ventas"]:
        if posible in cols:
            col_ventas = cols[posible]
            break

    # Validamos que todas las columnas necesarias existan
    if not all([col_region, col_vendedor, col_unidades, col_ventas]):
        st.error(
            "⚠️ Verifica que tu CSV tenga columnas de **Región**, **Vendedor**, "
            "**Unidades Vendidas** y **Ventas Totales**.\n\n"
            "Puedes renombrar tus columnas para que coincidan."
        )
    else:
        # Renombramos internamente las columnas para trabajar con nombres uniformes
        df_work = df.rename(
            columns={
                col_region: "REGION",
                col_vendedor: "VENDEDOR",
                col_unidades: "UNIDADES_VENDIDAS",
                col_ventas: "VENTAS_TOTALES",
            }
        ).copy()

        # Convertimos las columnas numéricas a tipo float, remplazando errores con 0
        df_work["UNIDADES_VENDIDAS"] = pd.to_numeric(df_work["UNIDADES_VENDIDAS"], errors="coerce").fillna(0)
        df_work["VENTAS_TOTALES"] = pd.to_numeric(df_work["VENTAS_TOTALES"], errors="coerce").fillna(0)

        # Calculamos el % de participación en ventas de cada registro
        total_ventas = df_work["VENTAS_TOTALES"].sum()
        if total_ventas > 0:
            df_work["%_PART_VENTAS"] = (df_work["VENTAS_TOTALES"] / total_ventas * 100).round(2)
        else:
            df_work["%_PART_VENTAS"] = 0

        # === 2. FILTRO POR REGIÓN (SIDEBAR) ===
        # Creamos una barra lateral con filtros
        st.sidebar.header("🎯 Filtros")

        # Obtenemos todas las regiones únicas disponibles
        regiones = sorted(df_work["REGION"].dropna().unique())

        # Creamos un filtro múltiple para seleccionar una o varias regiones
        regiones_sel = st.sidebar.multiselect(
            "Selecciona Región(es):",
            options=regiones,
            default=regiones
        )

        # Filtramos el dataframe según la(s) región(es) seleccionada(s)
        if regiones_sel:
            df_filtrado = df_work[df_work["REGION"].isin(regiones_sel)]
        else:
            df_filtrado = df_work.copy()

        # === 3. TABLA FILTRADA ===
        st.subheader("📋 Tabla de datos filtrada")
        # Mostramos los datos filtrados en formato tabla
        st.dataframe(df_filtrado, use_container_width=True)

        # === 4. GRÁFICAS ===
        st.subheader("📈 Gráficas de desempeño")

        # Dividimos el espacio en tres columnas
        col1, col2, col3 = st.columns(3)

        # --- Gráfica 1: Unidades Vendidas por Región ---
        with col1:
            st.markdown("**Unidades Vendidas por Región**")
            unidades_region = (
                df_filtrado.groupby("REGION")["UNIDADES_VENDIDAS"]
                .sum()
                .sort_values(ascending=False)
            )
            st.bar_chart(unidades_region)

        # --- Gráfica 2: Ventas Totales por Región ---
        with col2:
            st.markdown("**Ventas Totales por Región**")
            ventas_region = (
                df_filtrado.groupby("REGION")["VENTAS_TOTALES"]
                .sum()
                .sort_values(ascending=False)
            )
            st.bar_chart(ventas_region)

        # --- Gráfica 3: % de participación de Ventas por Región ---
        with col3:
            st.markdown("**% de Ventas por Región**")
            if ventas_region.sum() > 0:
                pct_region = (ventas_region / ventas_region.sum() * 100).round(2)
            else:
                pct_region = ventas_region * 0
            st.bar_chart(pct_region)

        # === 5. DATOS DE UN VENDEDOR ESPECÍFICO ===
        st.subheader("🧑‍💼 Detalle de un vendedor específico")

        # Creamos un menú desplegable con todos los vendedores disponibles
        vendedores = sorted(df_filtrado["VENDEDOR"].dropna().unique())
        vendedor_sel = st.selectbox("Selecciona un vendedor:", vendedores)

        # Filtramos solo los datos del vendedor seleccionado
        vendedor_df = df_filtrado[df_filtrado["VENDEDOR"] == vendedor_sel]

        # Mostramos tres métricas clave: unidades, ventas y % de participación
        colv1, colv2, colv3 = st.columns(3)
        colv1.metric("Unidades Vendidas", int(vendedor_df["UNIDADES_VENDIDAS"].sum()))
        colv2.metric("Ventas Totales", f"${vendedor_df['VENTAS_TOTALES'].sum():,.2f}")
        colv3.metric(
            "% Participación Ventas",
            f"{(vendedor_df['VENTAS_TOTALES'].sum() / total_ventas * 100):.2f}%" if total_ventas > 0 else "0.00%"
        )

        # Mostramos la tabla completa con el detalle del vendedor
        st.write("📄 Detalle de ventas del vendedor seleccionado:")
        st.dataframe(vendedor_df, use_container_width=True)

# Si no se ha cargado ningún archivo, mostramos un mensaje informativo
else:
    st.info("👆 Carga un archivo CSV para comenzar.")
