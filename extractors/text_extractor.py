"""
extractors/text_extractor.py
Suporta: .txt, .json, .xml, .tsv
"""

from pathlib import Path
import json
import pandas as pd


def extract(file: Path) -> tuple[pd.DataFrame, list[str]]:
    suffix = file.suffix.lower()

    if suffix == ".json":
        return _from_json(file)
    elif suffix == ".xml":
        return _from_xml(file)
    elif suffix == ".tsv":
        return _from_tsv(file)
    else:
        return _from_txt(file)


def _from_json(file: Path) -> tuple[pd.DataFrame, list[str]]:
    warnings: list[str] = []
    try:
        data = json.loads(file.read_text(encoding="utf-8", errors="replace"))
        if isinstance(data, list):
            df = pd.json_normalize(data)
        elif isinstance(data, dict):
            # Tenta achara lista dentro do dict
            for v in data.values():
                if isinstance(v, list) and v:
                    df = pd.json_normalize(v)
                    break
            else:
                df = pd.json_normalize([data])
        else:
            return pd.DataFrame(), [f"{file.name}: JSON com formato inesperado"]
        print(f"    → {len(df)} linhas extraídas do JSON")
        return df, warnings
    except Exception as e:
        return pd.DataFrame(), [f"Erro ao ler JSON {file.name}: {e}"]


def _from_xml(file: Path) -> tuple[pd.DataFrame, list[str]]:
    warnings: list[str] = []
    try:
        df = pd.read_xml(file)
        print(f"    → {len(df)} linhas extraídas do XML")
        return df, warnings
    except Exception as e:
        return pd.DataFrame(), [f"Erro ao ler XML {file.name}: {e}"]


def _from_tsv(file: Path) -> tuple[pd.DataFrame, list[str]]:
    try:
        df = pd.read_csv(file, sep="\t", dtype=str)
        print(f"    → {len(df)} linhas extraídas do TSV")
        return df, []
    except Exception as e:
        return pd.DataFrame(), [f"Erro ao ler TSV {file.name}: {e}"]


def _from_txt(file: Path) -> tuple[pd.DataFrame, list[str]]:
    """
    TXT: tenta detectar estrutura. Se tiver separadores, vira tabela.
    Senão, uma coluna com cada linha.
    """
    warnings: list[str] = []
    text = file.read_text(encoding="utf-8", errors="replace")
    lines = [l.strip() for l in text.splitlines() if l.strip()]

    if not lines:
        return pd.DataFrame(), [f"{file.name}: arquivo vazio"]

    # Detecta se tem separador
    for sep in ["\t", "|", ";"]:
        if sep in lines[0]:
            rows = [l.split(sep) for l in lines]
            max_cols = max(len(r) for r in rows)
            rows = [r + [""] * (max_cols - len(r)) for r in rows]
            df = pd.DataFrame(rows[1:], columns=[c.strip() for c in rows[0]])
            warnings.append(f"{file.name}: TXT tratado como tabela com separador '{sep}'")
            print(f"    → {len(df)} linhas extraídas do TXT")
            return df, warnings

    # Sem estrutura: cada linha é um registro
    df = pd.DataFrame({"texto": lines})
    warnings.append(f"{file.name}: TXT sem estrutura tabular — importado como coluna única")
    print(f"    → {len(df)} linhas extraídas do TXT")
    return df, warnings
