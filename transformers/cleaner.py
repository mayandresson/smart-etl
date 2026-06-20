"""
transformers/cleaner.py
Limpeza determinística: datas, CPF, CNPJ, telefone, strings, nulos.
Roda ANTES da IA, pra mandar dados já parcialmente limpos.
"""

from __future__ import annotations
import re
import pandas as pd


class BasicCleaner:
    def clean(self, df: pd.DataFrame) -> tuple[pd.DataFrame, int, list[str]]:
        warnings: list[str] = []
        fix_count = 0

        df = df.copy()

        # 1. Normaliza nomes de coluna
        df.columns = [_normalize_col_name(c) for c in df.columns]

        # 2. Remove linhas completamente vazias
        before = len(df)
        df = df.replace(r"^\s*$", pd.NA, regex=True).dropna(how="all")
        removed = before - len(df)
        if removed:
            warnings.append(f"{removed} linhas vazias removidas")

        # 3. Aplica limpeza por tipo de coluna detectado
        for col in df.columns:
            col_type = _detect_col_type(col, df[col])

            if col_type == "cpf":
                df[col], fixed, warns = _clean_cpf(df[col])
                fix_count += fixed
                warnings.extend(warns)

            elif col_type == "cnpj":
                df[col], fixed, warns = _clean_cnpj(df[col])
                fix_count += fixed
                warnings.extend(warns)

            elif col_type == "date":
                df[col], fixed = _clean_date(df[col])
                fix_count += fixed

            elif col_type == "phone":
                df[col], fixed = _clean_phone(df[col])
                fix_count += fixed

            elif col_type == "money":
                df[col], fixed = _clean_money(df[col])
                fix_count += fixed

            elif col_type == "text":
                df[col] = df[col].astype(str).str.strip()

        return df, fix_count, warnings


# ── Detecção de tipo ──────────────────────────────────────────────────────────

CPF_KEYWORDS    = {"cpf", "documento", "doc"}
CNPJ_KEYWORDS   = {"cnpj", "empresa"}
DATE_KEYWORDS   = {"data", "date", "dt", "dia", "mes", "ano", "nascimento", "venda", "emissao", "criacao"}
PHONE_KEYWORDS  = {"telefone", "fone", "cel", "celular", "phone", "contato", "whatsapp"}
MONEY_KEYWORDS  = {"valor", "preco", "price", "total", "montante", "receita", "custo", "saldo", "amount"}


def _detect_col_type(col: str, series: pd.Series) -> str:
    col_l = col.lower()
    if any(k in col_l for k in CPF_KEYWORDS):
        return "cpf"
    if any(k in col_l for k in CNPJ_KEYWORDS):
        return "cnpj"
    if any(k in col_l for k in DATE_KEYWORDS):
        return "date"
    if any(k in col_l for k in PHONE_KEYWORDS):
        return "phone"
    if any(k in col_l for k in MONEY_KEYWORDS):
        return "money"
    return "text"


# ── Normalização de nomes de coluna ──────────────────────────────────────────

def _normalize_col_name(name: str) -> str:
    name = str(name).strip().lower()
    name = re.sub(r"[áàãâä]", "a", name)
    name = re.sub(r"[éèêë]", "e", name)
    name = re.sub(r"[íìîï]", "i", name)
    name = re.sub(r"[óòõôö]", "o", name)
    name = re.sub(r"[úùûü]", "u", name)
    name = re.sub(r"ç", "c", name)
    name = re.sub(r"[^a-z0-9_]", "_", name)
    name = re.sub(r"_+", "_", name).strip("_")
    return name or "col"


# ── CPF ──────────────────────────────────────────────────────────────────────

def _clean_cpf(series: pd.Series) -> tuple[pd.Series, int, list[str]]:
    fixed = 0
    invalids = 0

    def fmt(v):
        nonlocal fixed, invalids
        if pd.isna(v) or str(v).strip() in ("", "nan"):
            return pd.NA
        digits = re.sub(r"\D", "", str(v))
        if len(digits) != 11:
            invalids += 1
            return str(v)  # mantém original e sinaliza
        formatted = f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"
        if formatted != str(v):
            fixed += 1
        return formatted

    result = series.map(fmt)
    warns = []
    if invalids:
        warns.append(f"{invalids} CPF(s) com dígitos inválidos sinalizados")
    return result, fixed, warns


# ── CNPJ ─────────────────────────────────────────────────────────────────────

def _clean_cnpj(series: pd.Series) -> tuple[pd.Series, int, list[str]]:
    fixed = 0
    invalids = 0

    def fmt(v):
        nonlocal fixed, invalids
        if pd.isna(v) or str(v).strip() in ("", "nan"):
            return pd.NA
        digits = re.sub(r"\D", "", str(v))
        if len(digits) != 14:
            invalids += 1
            return str(v)
        formatted = f"{digits[:2]}.{digits[2:5]}.{digits[5:8]}/{digits[8:12]}-{digits[12:]}"
        if formatted != str(v):
            fixed += 1
        return formatted

    result = series.map(fmt)
    warns = [f"{invalids} CNPJ(s) com tamanho inválido"] if invalids else []
    return result, fixed, warns


# ── Datas ────────────────────────────────────────────────────────────────────

DATE_FORMATS = [
    "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y",
    "%Y-%m-%d", "%Y/%m/%d",
    "%d/%m/%y", "%m/%d/%Y",
    "%d %b %Y", "%d %B %Y",
]


def _clean_date(series: pd.Series) -> tuple[pd.Series, int]:
    fixed = 0

    def parse(v):
        nonlocal fixed
        if pd.isna(v) or str(v).strip() in ("", "nan"):
            return pd.NA
        s = str(v).strip()
        for fmt in DATE_FORMATS:
            try:
                import datetime
                parsed = datetime.datetime.strptime(s, fmt)
                canonical = parsed.strftime("%d/%m/%Y")
                if canonical != s:
                    fixed += 1
                return canonical
            except ValueError:
                continue
        return s  # não reconhecida, mantém

    return series.map(parse), fixed


# ── Telefone ─────────────────────────────────────────────────────────────────

def _clean_phone(series: pd.Series) -> tuple[pd.Series, int]:
    fixed = 0

    def fmt(v):
        nonlocal fixed
        if pd.isna(v) or str(v).strip() in ("", "nan"):
            return pd.NA
        digits = re.sub(r"\D", "", str(v))
        if len(digits) == 11:
            formatted = f"({digits[:2]}) {digits[2:7]}-{digits[7:]}"
        elif len(digits) == 10:
            formatted = f"({digits[:2]}) {digits[2:6]}-{digits[6:]}"
        else:
            return str(v)
        if formatted != str(v):
            fixed += 1
        return formatted

    return series.map(fmt), fixed


# ── Valores monetários ───────────────────────────────────────────────────────

def _clean_money(series: pd.Series) -> tuple[pd.Series, int]:
    fixed = 0

    def fmt(v):
        nonlocal fixed
        if pd.isna(v) or str(v).strip() in ("", "nan"):
            return pd.NA
        s = str(v).strip()
        # Remove R$, $, espaços, converte vírgula decimal
        cleaned = re.sub(r"[R$\s]", "", s)
        cleaned = cleaned.replace(".", "").replace(",", ".")
        try:
            val = float(cleaned)
            if str(v) != f"{val:.2f}":
                fixed += 1
            return val
        except ValueError:
            return s

    return series.map(fmt), fixed
