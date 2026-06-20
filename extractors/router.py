"""
extractors/router.py — detecta o tipo e chama o extrator certo
"""

from pathlib import Path
import pandas as pd
from extractors import pdf_extractor, excel_extractor, csv_extractor, text_extractor


def extract(file: Path) -> tuple[pd.DataFrame, list[str]]:
    suffix = file.suffix.lower()

    if suffix == ".pdf":
        return pdf_extractor.extract(file)
    elif suffix in (".xlsx", ".xls", ".xlsm"):
        return excel_extractor.extract(file)
    elif suffix == ".csv":
        return csv_extractor.extract(file)
    elif suffix in (".txt", ".json", ".xml", ".tsv"):
        return text_extractor.extract(file)
    else:
        return pd.DataFrame(), [f"Formato não suportado: {file.suffix}"]
