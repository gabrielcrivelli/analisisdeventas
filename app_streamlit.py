import streamlit as st
import pandas as pd
from io import BytesIO

# Importamos las funciones y constantes de nuestro core
from core_consolidacion import (
    ESQUEMA_BASE,
    leer_archivos_ventas,
    aplicar_mapeo_columnas,
    consolidar_ventas,
)

st.set_page_config(
    page_title="Consolidador de Ventas",
    layout="wide",
)

st.title("Consolidador de Ventas Mensuales")
st.markdown("""
Esta herramienta permite unificar múltiples archivos Excel de ventas en un único reporte consolidado,
respetando un esquema de columnas fijo.
""")

# --- Sidebar: Carga de archivos ---
st.sidebar.header("1. Carga de Datos")
uploaded_files = st.sidebar.file_uploader(
    "Subí tus archivos Excel (.xls, .xlsx)",
    type=["xls", "xlsx"],
    accept_multiple_files=True,
)

st.sidebar.markdown("---")
st.sidebar.info(f"**Esquema de salida fijo:**\n\n" + "\n".join([f"- {c}" for c in ESQUEMA_BASE]))

# --- Lógica Principal ---
if not uploaded_files:
    st.warning("⬅️ Por favor, subí al menos un archivo Excel en el menú lateral para comenzar.")
    st.stop()

# Leemos los archivos
dfs_fuente = leer_archivos_ventas(uploaded_files)

if not dfs_fuente:
    st.error("No se pudieron leer los archivos. Verificá que sean Excel válidos.")
    st.stop()

st.success(f"Se cargaron {len(dfs_fuente)} archivos correctamente.")

# Usamos el primer archivo como referencia para detectar columnas
df_referencia = dfs_fuente[0]
columnas_disponibles = df_referencia.columns.tolist()

st.divider()

# --- Sección de Mapeo ---
st.header("2. Mapear Columnas (Esquema)")
st.markdown("Asocia las columnas de tus archivos Excel con las columnas del esquema destino.")

mapeo = {}
cols_ui = st.columns(3) # Organizar selects en 3 columnas

for i, col_destino in enumerate(ESQUEMA_BASE):
    col_ui = cols_ui[i % 3]
    
    # Intentar adivinar la columna (si se llama igual o parecido)
    index_default = 0
    for idx, col_real in enumerate(columnas_disponibles):
        if col_destino.lower() == col_real.lower():
            index_default = idx + 1 # +1 porque el primero es <ninguna>
            break
            
    opciones = ["<ninguna>"] + columnas_disponibles
    
    mapeo[col_destino] = col_ui.selectbox(
        f"Columna para: **{col_destino}**",
        opciones,
        index=index_default,
        key=f"map_{col_destino}"
    )

# --- Botón de Procesamiento ---
st.divider()
st.header("3. Consolidación")

if st.button("Generar Reporte Consolidado", type="primary"):
    with st.spinner("Procesando y unificando archivos..."):
        try:
            # 1. Normalizar cada DF según el mapeo
            dfs_normalizados = []
            for i, df in enumerate(dfs_fuente):
                # Nota: Asumimos que todos los excels tienen la misma estructura de columnas
                # Si no, habría que mapear archivo por archivo, pero suele ser el mismo formato.
                df_norm = aplicar_mapeo_columnas(df, mapeo)
                dfs_normalizados.append(df_norm)
            
            # 2. Consolidar
            df_final = consolidar_ventas(dfs_normalizados)
            
            # 3. Mostrar resultados
            st.subheader("Resultado:")
            st.dataframe(df_final, use_container_width=True)
            
            st.metric("Total de Filas", len(df_final))
            st.metric("Cantidad Total Vendida", f"{df_final['Cantidad'].sum():,.0f}")

            # 4. Botón de descarga
            output = BytesIO()
            with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
                df_final.to_excel(writer, index=False, sheet_name="Consolidado")
            
            st.download_button(
                label="📥 Descargar Excel Consolidado",
                data=output.getvalue(),
                file_name="ventas_consolidadas.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            
        except Exception as e:
            st.error(f"Ocurrió un error durante la consolidación: {str(e)}")
            st.exception(e)