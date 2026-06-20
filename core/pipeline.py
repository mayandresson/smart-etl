"""
core/pipeline.py — orquestrador central do ETL
Conecta extratores → transformadores → IA → loader
"""

from __future__ import annotations
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from extractors.router import extract
from transformers.cleaner import BasicCleaner
from transformers.ai_transformer import AITransformer
from loaders.exporter import export


@dataclass
class ETLResult:
    total_rows: int = 0
    fields_fixed: int = 0
    duplicates_removed: int = 0
    warnings: list[str] = field(default_factory=list)
    output_path: Path = Path("resultado.csv")
    schema: dict[str, str] = field(default_factory=dict)


class ETLPipeline:
    def __init__(self, use_ai: bool = True):
        self.use_ai = use_ai
        self.cleaner = BasicCleaner()
        self.ai = AITransformer() if use_ai else None

    def run(self, files: list[Path], prompt: str, output_path: Path) -> ETLResult:
        result = ETLResult(output_path=output_path)

        # ── 1. EXTRACT ──────────────────────────────────────────────────────
        print("\n[1/4] Extraindo dados...")
        frames: list[pd.DataFrame] = []
        for f in files:
            print(f"  → {f.name}")
            df, warnings = extract(f)
            result.warnings.extend(warnings)
            frames.append(df)

        if not frames:
            raise RuntimeError("Nenhum dado extraído.")

        # ── 2. MERGE ─────────────────────────────────────────────────────────
        print("[2/4] Unificando arquivos...")
        combined = _smart_merge(frames)
        before_dedup = len(combined)
        combined = combined.drop_duplicates()
        result.duplicates_removed = before_dedup - len(combined)
        print(f"  → {len(combined)} linhas após remover {result.duplicates_removed} duplicatas")

        # ── 3. CLEAN ─────────────────────────────────────────────────────────
        print("[3/4] Limpando e normalizando...")
        combined, fix_count, clean_warnings = self.cleaner.clean(combined)
        result.fields_fixed = fix_count
        result.warnings.extend(clean_warnings)

        # ── 4. AI TRANSFORM ──────────────────────────────────────────────────
        if self.ai and prompt:
            print("[4/4] Aplicando inteligência artificial...")
            combined, ai_warnings, schema = self.ai.transform(combined, prompt)
            result.warnings.extend(ai_warnings)
            result.schema = schema
        else:
            print("[4/4] (IA desativada — exportando dados limpos)")

        result.total_rows = len(combined)

        # ── 5. LOAD ───────────────────────────────────────────────────────────
        export(combined, output_path)

        return result


def _smart_merge(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """
    Tenta unificar DataFrames por colunas em comum.
    Se houver uma coluna-chave (cpf, id, email), faz merge.
    Senão, concatena verticalmente.
    """
    if len(frames) == 1:
        return frames[0]

    KEY_CANDIDATES = ["cpf", "id", "email", "cnpj", "codigo", "code", "uuid"]

    # Normaliza nomes de coluna para comparação
    def norm_cols(df: pd.DataFrame) -> dict[str, str]:
        return {c.lower().strip().replace(" ", "_"): c for c in df.columns}

    norm_maps = [norm_cols(df) for df in frames]

    # Procura chave em comum
    common_key = None
    for key in KEY_CANDIDATES:
        if all(key in nm for nm in norm_maps):
            common_key = key
            break

    if common_key:
        print(f"  → Chave detectada: '{common_key}' — fazendo merge inteligente")
        base = frames[0].rename(columns={v: k for k, v in norm_maps[0].items()})
        for i, df in enumerate(frames[1:], 1):
            right = df.rename(columns={v: k for k, v in norm_maps[i].items()})
            base = pd.merge(base, right, on=common_key, how="outer", suffixes=("", f"_src{i}"))
        return base

    # Fallback: concat
    print("  → Nenhuma chave comum — concatenando verticalmente")
    return pd.concat(frames, ignore_index=True)
