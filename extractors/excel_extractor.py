"""
extractors/excel_extractor.py
Suporta .xlsx, .xls, .xlsm com múltiplas abas.
Detecta automaticamente onde começa o header real.
"""

from pathlib import Path
import pandas as pd


def extract(file: Path) -> tuple[pd.DataFrame, list[str]]:
    warnings: list[str] = []

    try:
        xl = pd.ExcelFile(file)
    except Exception as e:
        return pd.DataFrame(), [f"Erro ao abrir Excel {file.name}: {e}"]

    frames: list[pd.DataFrame] = []
    print(f"    Excel com {len(xl.sheet_names)} aba(s): {xl.sheet_names}")

    for sheet in xl.sheet_names:
        try:
            df_raw = pd.read_excel(xl, sheet_name=sheet, header=None)
            df, w = _find_header_and_clean(df_raw, sheet)
            warnings.extend(w)
            if not df.empty:
                df["_source_sheet"] = sheet
                frames.append(df)
        except Exception as e:
            warnings.append(f"Aba '{sheet}': erro ao ler — {e}")

    if not frames:
        return pd.DataFrame(), warnings

    combined = pd.concat(frames, ignore_index=True)
    print(f"    → {len(combined)} linhas extraídas do Excel")
    return combined, warnings


def _find_header_and_clean(df_raw: pd.DataFrame, sheet: str) -> tuple[pd.DataFrame, list[str]]:
    """
    Detecta a primeira linha que parece um header real
    (maioria das células preenchidas, sem valores numéricos apenas).
    """
    warnings: list[str] = []

    # Remove colunas e linhas 100% vazias
    df_raw = df_raw.dropna(how="all").dropna(axis=1, how="all").reset_index(drop=True)

    if df_raw.empty:
        return pd.DataFrame(), [f"Aba '{sheet}' está vazia"]

    header_row = 0
    for i, row in df_raw.iterrows():
        filled = row.notna().sum()
        total = len(row)
        if filled / total >= 0.5:
            # Verifica se a maioria são strings (header candidato)
            str_ratio = sum(isinstance(v, str) for v in row if pd.notna(v)) / max(filled, 1)
            if str_ratio >= 0.5:
                header_row = i
                break

    if header_row > 0:
        warnings.append(f"Aba '{sheet}': header detectado na linha {header_row + 1} (linhas anteriores ignoradas)")

    header = df_raw.iloc[header_row].tolist()
    header = [str(h).strip() if pd.notna(h) else f"col_{j}" for j, h in enumerate(header)]

    data = df_raw.iloc[header_row + 1:].reset_index(drop=True)
    data.columns = header

    return data, warnings
