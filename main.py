"""
Smart ETL — ponto de entrada CLI
Uso: python main.py --files dados.pdf vendas.xlsx --prompt "quero nome, CPF e valor"
"""

import argparse
import sys
from pathlib import Path
from core.pipeline import ETLPipeline


def parse_args():
    parser = argparse.ArgumentParser(
        prog="smart-etl",
        description="Smart ETL com IA — extrai, limpa e estrutura qualquer dado",
    )
    parser.add_argument(
        "--files", nargs="+", required=True,
        help="Arquivos a processar (PDF, Excel, CSV, TXT, JSON, XML)",
    )
    parser.add_argument(
        "--prompt", type=str, default="",
        help="O que você quer extrair em linguagem natural",
    )
    parser.add_argument(
        "--out", type=str, default="resultado.csv",
        help="Arquivo de saída (csv, xlsx, json)",
    )
    parser.add_argument(
        "--no-ai", action="store_true",
        help="Roda só limpeza básica, sem chamar a API",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    files = [Path(f) for f in args.files]
    missing = [f for f in files if not f.exists()]
    if missing:
        print(f"[ERRO] Arquivo(s) não encontrado(s): {', '.join(str(f) for f in missing)}")
        sys.exit(1)

    pipeline = ETLPipeline(use_ai=not args.no_ai)
    result = pipeline.run(files=files, prompt=args.prompt, output_path=Path(args.out))

    print("\n✓ Concluído!")
    print(f"  Linhas extraídas : {result.total_rows}")
    print(f"  Campos corrigidos: {result.fields_fixed}")
    print(f"  Duplicatas       : {result.duplicates_removed}")
    print(f"  Alertas          : {len(result.warnings)}")
    print(f"  Saída            : {result.output_path}")

    if result.warnings:
        print("\nAlertas:")
        for w in result.warnings:
            print(f"  ⚠ {w}")


if __name__ == "__main__":
    main()
