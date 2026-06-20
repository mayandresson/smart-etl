"""
transformers/ai_transformer.py
Usa a API do Claude para:
  1. Inferir schema com base no prompt do usuário
  2. Renomear/filtrar colunas
  3. Detectar anomalias e gerar alertas
"""

from __future__ import annotations
import json
import os
import pandas as pd
import anthropic


SYSTEM_PROMPT = """Você é um especialista em ETL e qualidade de dados.
Receberá uma amostra de um DataFrame (em JSON) e uma instrução do usuário.
Responda SOMENTE com um objeto JSON válido, sem markdown, sem explicações extras.

O JSON deve ter exatamente esta estrutura:
{
  "schema": {
    "nome_coluna_original": "nome_coluna_saida"
  },
  "drop_columns": ["col_que_nao_serve"],
  "warnings": ["alerta 1", "alerta 2"],
  "insight": "Uma frase resumindo o que foi detectado nos dados"
}

Regras:
- Inclua em "schema" APENAS as colunas relevantes para o pedido do usuário
- Renomeie para nomes limpos em português, sem acentos, com underscore
- "drop_columns" são colunas que existem mas não foram pedidas
- "warnings" são problemas encontrados nos dados (valores negativos, nulos, inconsistências)
- "insight" é um resumo do que a IA percebeu sobre os dados
"""


class AITransformer:
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

    def transform(
        self,
        df: pd.DataFrame,
        prompt: str,
    ) -> tuple[pd.DataFrame, list[str], dict[str, str]]:
        warnings: list[str] = []

        # Manda amostra pra não estourar contexto
        sample = df.head(20).to_dict(orient="records")
        sample_json = json.dumps(sample, ensure_ascii=False, default=str)

        user_message = f"""Instrução do usuário: {prompt}

Colunas disponíveis: {list(df.columns)}

Amostra dos dados (primeiras 20 linhas):
{sample_json}"""

        print("    → Consultando IA...")
        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=1000,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_message}],
            )
            raw = response.content[0].text.strip()
            result = json.loads(raw)
        except json.JSONDecodeError as e:
            warnings.append(f"IA retornou resposta inválida: {e} — usando colunas originais")
            return df, warnings, {}
        except Exception as e:
            warnings.append(f"Erro na API: {e} — usando colunas originais")
            return df, warnings, {}

        schema: dict[str, str] = result.get("schema", {})
        drop_cols: list[str] = result.get("drop_columns", [])
        ai_warnings: list[str] = result.get("warnings", [])
        insight: str = result.get("insight", "")
        warnings.extend(ai_warnings)

        if insight:
            print(f"    IA: {insight}")

        # Aplica renomeação e filtragem
        if schema:
            # Mantém só colunas do schema que existem no df
            valid = {k: v for k, v in schema.items() if k in df.columns}
            if valid:
                df = df[list(valid.keys())].rename(columns=valid)
        elif drop_cols:
            # Remove colunas indesejadas
            to_drop = [c for c in drop_cols if c in df.columns]
            df = df.drop(columns=to_drop)

        print(f"    → Schema final: {list(df.columns)}")
        return df, warnings, schema
