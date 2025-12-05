import pandas as pd

# Esquema fijo solicitado
ESQUEMA_BASE = [
    "IdArticulo",
    "Marca",
    "Descripcion",
    "Departamento",
    "SubFamilia",
    "Familia",
    "Cantidad",
]

def leer_archivos_ventas(uploaded_files) -> list[pd.DataFrame]:
    """Lee los archivos subidos y devuelve una lista de DataFrames."""
    dfs = []
    for up in uploaded_files:
        try:
            df = pd.read_excel(up)
            # Limpieza básica de nombres de columnas para evitar espacios extra
            df.columns = df.columns.astype(str).str.strip()
            dfs.append(df)
        except Exception as e:
            print(f"Error leyendo {up.name}: {e}")
    return dfs

def aplicar_mapeo_columnas(df_src: pd.DataFrame, mapeo: dict) -> pd.DataFrame:
    """Crea un nuevo DF con las columnas del esquema base, tomando los datos de las columnas mapeadas."""
    df_dest = pd.DataFrame()

    for col_destino in ESQUEMA_BASE:
        col_origen = mapeo.get(col_destino, "<ninguna>")
        
        if not col_origen or col_origen == "<ninguna>":
            # Si no hay mapeo, columna vacía (o ceros para Cantidad)
            if col_destino == "Cantidad":
                df_dest[col_destino] = 0
            else:
                df_dest[col_destino] = ""
        else:
            # Si hay mapeo, copiamos los datos
            if col_origen in df_src.columns:
                df_dest[col_destino] = df_src[col_origen]
            else:
                # Fallback si el usuario mapeó algo que no existe (raro)
                df_dest[col_destino] = None

    # Asegurar tipos de datos básicos
    df_dest["Cantidad"] = pd.to_numeric(df_dest["Cantidad"], errors="coerce").fillna(0)
    for col in ["IdArticulo", "Marca", "Descripcion", "Departamento", "SubFamilia", "Familia"]:
        df_dest[col] = df_dest[col].astype(str).str.strip().replace("nan", "")

    return df_dest

def consolidar_ventas(dfs_normalizados: list[pd.DataFrame]) -> pd.DataFrame:
    """Concatena y agrupa por todas las columnas descriptivas sumando la Cantidad."""
    if not dfs_normalizados:
        return pd.DataFrame(columns=ESQUEMA_BASE)

    df_all = pd.concat(dfs_normalizados, ignore_index=True)

    # Agrupamos por todas las columnas menos 'Cantidad'
    cols_group = [c for c in ESQUEMA_BASE if c != "Cantidad"]
    
    df_final = (
        df_all.groupby(cols_group, dropna=False, as_index=False)["Cantidad"]
        .sum()
    )
    
    # Reordenar columnas para asegurar el orden del esquema
    df_final = df_final[ESQUEMA_BASE]
    
    return df_final