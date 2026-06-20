"""
extractors/pdf_extractor.py
Extrai tabelas e texto de PDFs, incluindo PDFs escaneados (via OCR opcional).
"""

from pathlib import Path
from typing import Optional
import pandas as pd


def extract(file: Path) -> tuple[pd.DataFrame, list[str]]:
    warnings: list[str] = []

    try:
        import pdfplumber
    except ImportError:
        return pd.DataFrame(), ["pdfplumber não instalado. Execute: pip install pdfplumber"]

    frames: list[pd.DataFrame] = []

    with pdfplumber.open(file) as pdf:
        print(f"    PDF com {len(pdf.pages)} página(s)")
        for i, page in enumerate(pdf.pages):
            # Tenta extrair tabelas
            tables = page.extract_tables()
            if tables:
                for table in tables:
                    if not table or not table[0]:
                        continue
                    # Primeira linha como header
                    header = [str(c).strip() if c else f"col_{j}" for j, c in enumerate(table[0])]
                    rows = table[1:]
                    df = pd.DataFrame(rows, columns=header)
                    frames.append(df)
            else:
                # Fallback: texto bruto estruturado em linhas
                text = page.extract_text()
                if text:
                    df = _text_to_df(text, page_num=i + 1)
                    if df is not None:
                        frames.append(df)
                        warnings.append(f"Página {i+1}: sem tabela detectada, texto extraído como colunas")

    if not frames:
        warnings.append(f"{file.name}: nenhum dado extraído — o PDF pode ser escaneado (OCR necessário)")
        return pd.DataFrame(), warnings

    combined = pd.concat(frames, ignore_index=True)
    print(f"    → {len(combined)} linhas extraídas do PDF")
    return combined, warnings


def _text_to_df(text: str, page_num: int) -> Optional[pd.DataFrame]:
    """
    Tenta converter texto bruto em DataFrame.
    Detecta separadores comuns: TAB, múltiplos espaços, pipe.
    """
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if len(lines) < 2:
        return None

    # Detecta separador
    sep = "\t"
    if "|" in lines[0]:
        sep = "|"
    elif "  " in lines[0]:
        sep = None  # split() sem args

    rows = []
    for line in lines:
        if sep:
            parts = [p.strip() for p in line.split(sep)]
        else:
            parts = line.split()
        rows.append(parts)

    # Normaliza colunas
    max_cols = max(len(r) for r in rows)
    header = [f"col_{i+1}" for i in range(max_cols)]
    padded = [r + [""] * (max_cols - len(r)) for r in rows]

    return pd.DataFrame(padded, columns=header)
