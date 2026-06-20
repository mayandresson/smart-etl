"""
loaders/exporter.py
Exporta o DataFrame final para o formato solicitado.
Detecta formato pelo sufixo do arquivo de saída.
"""

from pathlib import Path
import pandas as pd


def export(df: pd.DataFrame, output_path: Path) -> None:
    suffix = output_path.suffix.lower()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if suffix == ".xlsx":
        _to_excel(df, output_path)
    elif suffix == ".json":
        _to_json(df, output_path)
    else:
        _to_csv(df, output_path)

    print(f"\n  Arquivo salvo: {output_path} ({output_path.stat().st_size // 1024} KB)")


def _to_csv(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False, encoding="utf-8-sig")  # utf-8-sig abre certo no Excel BR


def _to_excel(df: pd.DataFrame, path: Path) -> None:
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Dados_Limpos")

        # Auto-ajusta largura das colunas
        ws = writer.sheets["Dados_Limpos"]
        for col_cells in ws.columns:
            max_len = max(len(str(c.value or "")) for c in col_cells)
            ws.column_dimensions[col_cells[0].column_letter].width = min(max_len + 4, 50)


def _to_json(df: pd.DataFrame, path: Path) -> None:
    df.to_json(path, orient="records", force_ascii=False, indent=2)
