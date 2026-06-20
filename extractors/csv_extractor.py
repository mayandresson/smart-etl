"""
extractors/csv_extractor.py
Detecta automaticamente: encoding, delimitador, header ausente.
"""

from pathlib import Path
import pandas as pd
import csv


def extract(file: Path) -> tuple[pd.DataFrame, list[str]]:
    warnings: list[str] = []

    encoding = _detect_encoding(file, warnings)
    delimiter = _detect_delimiter(file, encoding, warnings)

    try:
        df = pd.read_csv(file, sep=delimiter, encoding=encoding, dtype=str, on_bad_lines="warn")
    except Exception as e:
        return pd.DataFrame(), [f"Erro ao ler CSV {file.name}: {e}"]

    # Verifica se o header parece dados e não nomes de coluna
    if _header_looks_like_data(df):
        warnings.append(f"{file.name}: sem header detectado — colunas nomeadas automaticamente")
        df = pd.read_csv(
            file, sep=delimiter, encoding=encoding, dtype=str,
            header=None, on_bad_lines="warn"
        )
        df.columns = [f"col_{i+1}" for i in range(len(df.columns))]

    # Remove colunas Unnamed
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
    df = df.dropna(how="all")

    print(f"    → {len(df)} linhas extraídas do CSV (delim='{delimiter}', enc={encoding})")
    return df, warnings


def _detect_encoding(file: Path, warnings: list[str]) -> str:
    try:
        import chardet
        raw = file.read_bytes()[:10000]
        result = chardet.detect(raw)
        enc = result.get("encoding") or "utf-8"
        if enc.lower() not in ("utf-8", "ascii"):
            warnings.append(f"{file.name}: encoding detectado como '{enc}'")
        return enc
    except ImportError:
        return "utf-8"


def _detect_delimiter(file: Path, encoding: str, warnings: list[str]) -> str:
    try:
        sample = file.read_text(encoding=encoding, errors="replace")[:4096]
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        delim = dialect.delimiter
        if delim != ",":
            warnings.append(f"{file.name}: delimitador detectado como '{delim}'")
        return delim
    except Exception:
        return ","


def _header_looks_like_data(df: pd.DataFrame) -> bool:
    """Retorna True se o header parece ser uma linha de dados (números, datas)."""
    numeric_headers = sum(
        1 for c in df.columns
        if str(c).replace(".", "").replace("-", "").replace("/", "").isdigit()
    )
    return numeric_headers > len(df.columns) * 0.5
