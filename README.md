# 🧠 Smart ETL

Sistema de ETL inteligente com IA — extrai, limpa e estrutura qualquer dado bagunçado em segundos.

Suporta **PDF, Excel, CSV, TXT, JSON, XML** sem configuração manual.  
A IA entende o que você quer em linguagem natural e monta o schema automaticamente.

---

## Como funciona

```
[Arquivos sujos]  →  [Extração]  →  [Limpeza básica]  →  [IA Claude]  →  [Saída limpa]
PDF, Excel, CSV       Auto-detect    Datas, CPF, CNPJ    Schema + anomalias   CSV/Excel/JSON
```

---

## Instalação

```bash
git clone https://github.com/seu-usuario/smart-etl
cd smart-etl
pip install -r requirements.txt
```

Configure sua chave da API Anthropic:

```bash
# Linux / macOS
export ANTHROPIC_API_KEY="sk-ant-..."

# Windows
set ANTHROPIC_API_KEY=sk-ant-...
```

---

## Uso

### Básico

```bash
python main.py --files clientes.pdf vendas.xlsx --prompt "quero nome, CPF e valor de venda"
```

### Saída em Excel

```bash
python main.py --files dados.csv --prompt "extraia nome, email e cidade" --out resultado.xlsx
```

### Sem IA (só limpeza básica)

```bash
python main.py --files relatorio.csv --no-ai --out limpo.csv
```

---

## Argumentos

| Argumento | Descrição | Padrão |
|---|---|---|
| `--files` | Um ou mais arquivos de entrada | obrigatório |
| `--prompt` | O que você quer extrair (linguagem natural) | — |
| `--out` | Arquivo de saída (`.csv`, `.xlsx`, `.json`) | `resultado.csv` |
| `--no-ai` | Desativa a IA, só roda limpeza determinística | `False` |

---

## O que é limpo automaticamente

| Campo | O que faz |
|---|---|
| **CPF** | Detecta, valida e formata para `000.000.000-00` |
| **CNPJ** | Detecta e formata para `00.000.000/0000-00` |
| **Datas** | Normaliza 8 formatos diferentes para `DD/MM/AAAA` |
| **Telefone** | Formata para `(00) 00000-0000` |
| **Valores** | Remove `R$`, converte vírgula decimal, normaliza |
| **Headers** | Remove acentos, espaços, caracteres especiais |
| **Duplicatas** | Remove linhas idênticas |
| **Linhas vazias** | Remove automaticamente |

---

## Formatos suportados

| Formato | Observações |
|---|---|
| `.pdf` | Extrai tabelas e texto estruturado |
| `.xlsx` / `.xls` | Multi-abas, detecta onde o header começa |
| `.csv` | Auto-detect de encoding e delimitador |
| `.txt` | Detecta separadores ou importa como coluna |
| `.json` | Normaliza objetos aninhados |
| `.xml` | Extração via `pandas.read_xml` |
| `.tsv` | Tab-separated values |

---

## Estrutura do projeto

```
smart_etl/
├── main.py                    # CLI — ponto de entrada
├── requirements.txt
├── core/
│   └── pipeline.py            # Orquestrador ETL
├── extractors/
│   ├── router.py              # Detecta formato e despacha
│   ├── pdf_extractor.py       # PDF com pdfplumber
│   ├── excel_extractor.py     # Excel multi-aba
│   ├── csv_extractor.py       # CSV com auto-detect
│   └── text_extractor.py      # TXT, JSON, XML, TSV
├── transformers/
│   ├── cleaner.py             # Limpeza determinística
│   └── ai_transformer.py      # Integração com Claude API
└── loaders/
    └── exporter.py            # CSV, Excel, JSON
```

---

## Variáveis de ambiente

| Variável | Descrição |
|---|---|
| `ANTHROPIC_API_KEY` | Chave da API Anthropic (obrigatória para IA) |

---

## Roadmap

### ✅ v1.0 — CLI (atual)
- Extração de PDF, Excel, CSV, TXT, JSON, XML
- Limpeza determinística (CPF, CNPJ, datas, telefone, valores)
- IA para inferência de schema e alertas
- Exportação em CSV, Excel, JSON
- Merge inteligente de múltiplos arquivos por chave comum

---

### 🔜 v2.0 — Interface Desktop (PySide6 / Qt)

A versão 2.0 terá uma interface gráfica profissional construída com **PySide6 (Qt6)**.

**Funcionalidades planejadas:**

- **Upload por drag & drop** — arraste qualquer arquivo direto na janela
- **Preview em tempo real** — visualize os dados antes e depois da limpeza
- **Prompt de linguagem natural** — campo de texto para descrever o que extrair
- **Progress bar com etapas** — feedback visual do pipeline (Extract → Clean → AI → Load)
- **Tabela interativa** — resultado editável com ordenação e filtros
- **Relatório de qualidade** — painel lateral com estatísticas e alertas
- **Pipelines salvos** — salve e reutilize configurações para arquivos recorrentes
- **Regras de negócio** — defina validações customizadas (ex: "valor nunca negativo")
- **Exportação múltipla** — CSV, Excel, JSON, clipboard em um clique
- **Modo escuro / claro** — tema automático por sistema operacional
- **Compilação para `.exe`** — via PyInstaller, sem dependências externas

**Stack planejada:**

```
PySide6 (Qt6)        Interface gráfica
pandas               Manipulação de dados
anthropic            Claude API
pdfplumber           Extração de PDF
openpyxl             Excel
PyInstaller          Build .exe
```

**Estrutura planejada (v2.0):**

```
smart_etl/
├── ui/
│   ├── main_window.py         # QMainWindow principal
│   ├── upload_panel.py        # Drag & drop
│   ├── preview_table.py       # QTableView com modelo pandas
│   ├── pipeline_panel.py      # Progress steps
│   ├── result_panel.py        # Tabela resultado + stats
│   └── settings_dialog.py     # Configurações e regras
├── core/                      # (reutilizado da v1)
├── extractors/                # (reutilizado da v1)
├── transformers/              # (reutilizado da v1)
└── loaders/                   # (reutilizado da v1)
```

> A v1 foi projetada com separação de responsabilidades justamente para que o core seja 100% reutilizável na v2 sem reescrita.

---

### 🔮 v3.0 — Funcionalidades avançadas (futuro)

- Conexão direta com bancos de dados (PostgreSQL, SQLite, MySQL)
- Agendamento de pipelines (cron / Windows Task Scheduler)
- OCR para PDFs escaneados (Tesseract)
- Detecção automática de anomalias estatísticas
- API REST para integração com outros sistemas
- Suporte a Google Sheets como entrada/saída

---

## Licença

MIT © 2024 — Mayandresson
