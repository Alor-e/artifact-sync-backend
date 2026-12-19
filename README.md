# Artifact Sync Backend

A CLI-driven change-impact analysis and software artifact synchronization tool that inspects a repository's latest modifications, highlights affected files, and collects concise, actionable remediation steps. It can optionally generate patch-level fixes, making it useful both for research-style evaluations and practical engineering workflows.


---

## Key Capabilities

- LLM-backed reasoning – Works with OpenAI (GPT-4, GPT-4o, GPT-5), Anthropic, and Google Gemini through a unified provider layer.
- Repository-aware context – Supplies directory trees, recent diffs, and README snippets so the model understands project structure.
- Concise recommendations – Prompting is tuned to keep results file-specific and non-redundant, reducing token usage and review time.
- Parallel refinement pipeline – Uncertain candidates are escalated in batches, with automatic path resolution that guards against duplicated segments in model output.
- Optional fix generation – Evaluation runs can request unified-diff patches for files that require changes, without mutating the working tree.


---

## Repository Layout

```text
artifact-sync-backend/
├── main.py                 # CLI entry point and orchestration
├── requirements.txt        # Python dependencies
├── analysis/
│   ├── fixes.py            # Fix generation prompts and diff application
│   ├── refinement.py       # Parallel refinement loop
│   ├── reporting.py        # Detailed impact reporting workflow
│   └── subfolder.py        # Focused subfolder analysis helpers
├── context/
│   ├── diff_getter.py      # Git diff + fallback builder
│   ├── readme_getter.py    # Lightweight README extractor
│   └── tree_getter.py      # Directory tree generator with .gitignore support
├── core/
│   ├── abstractions.py     # Provider and chat session interfaces
│   ├── config.py           # Environment/CLI configuration loader
│   ├── errors.py           # Retryable/non-retryable error taxonomy
│   └── schemas.py          # Pydantic schemas shared across stages
├── llm/
│   ├── manager.py          # Unified chat manager (sync + async)
│   └── providers/
│       ├── anthropic.py    # Anthropic Claude adapter
│       ├── base.py         # Provider factory/registry
│       ├── gemini.py       # Google Gemini adapter
│       └── openai.py       # OpenAI adapter with schema coercion
├── parser/
│   └── dispatcher.py       # Language-aware overview extraction
└── utils/
    ├── git_ignore_handler.py  # Gitignore parsing utilities
    ├── helpers.py             # Path resolution + file IO helpers
    └── reporting_normalizer.py# Report schema normalization utilities
```


---

## Requirements

- macOS or Linux (Windows via WSL works)
- Python 3.10+
- Git installed and available in PATH
- API keys for at least one LLM provider (OpenAI, Anthropic, or Google Gemini)


---

## Setup

```bash
# Clone the repository
git clone git@github.com:Alor-e/artifact-sync-backend.git
cd artifact-sync-backend

# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```


---

## Configuration

You can provide configuration through a .env file or environment variables. All CLI flags override environment settings when present.

| Variable | Description | Example |
|---|---|---|
| ROOT_PATH | Absolute path to the repository to analyze | /Users/me/projects/demo |
| MODEL_PROVIDER | OPENAI, GEMINI, or ANTHROPIC | OPENAI |
| MODEL_NAME | Provider-specific model ID | gpt-4o, gpt-5-mini, gemini-2.5-pro |
| OPENAI_API_KEY | Required for OpenAI models | sk-... |
| GEMINI_API_KEY | Required for Google Gemini models | ... |
| ANTHROPIC_API_KEY | Required for Anthropic models | ... |
| MAX_DEPTH | Directory traversal depth (default 3) | 14 |
| MAX_RETRIES | LLM retry attempts (default 3) | 3 |


Create a .env file for local runs:

```env
ROOT_PATH=/Users/me/projects/demo
MODEL_PROVIDER=OPENAI
MODEL_NAME=gpt-5-mini
OPENAI_API_KEY=sk-...
MAX_DEPTH=5
MAX_RETRIES=3
```


---

## Usage

### 1. Single-Pass Analysis

Run the CLI without --evaluation to analyze the latest diff and print results to stdout:

```bash
python main.py \
  --root_path /Users/me/projects/demo \
  --provider OPENAI \
  --model_name gpt-5-mini \
  --max_depth 5
```

The tool reports sure/unsure files, performs targeted refinements, and prints detailed reasoning per impacted file with concise recommendations.

### 2. Targeted Fix Generation

Request a focused diagnosis and patch for one file using --action fix:

```bash
python main.py \
  --action fix \
  --root_path /Users/me/projects/demo \
  --target-path server/src/main/java/.../CatalogService.java \
  --provider OPENAI \
  --model_name gpt-5-mini
```

You receive the structured report plus a unified diff. No files are modified automatically—apply patches manually if desired.

### 3. Evaluation Runs

Evaluation mode repeats the pipeline, gathers metrics, and (optionally) generates fixes for all files flagged as needing updates:

```bash
python main.py \
  --root_path /Users/me/projects/demo \
  --evaluation \
  --evaluation-runs 3 \
  --evaluation-output eval_logs \
  --provider OPENAI \
  --model_name gpt-5-mini
```

Artifacts per run are written to eval_logs/ (configurable), and a summary file aggregates timing/token statistics across runs.


---

## Provider Notes

- OpenAI: Supports GPT-4o, and GPT-5 models. GPT-5 usage automatically falls back to the Responses API; schema mismatches are normalized.
- Google Gemini: Works with models such as gemini-2.5-pro. Provide GEMINI_API_KEY or pass --api_key via CLI.
- Anthropic: Claude models (e.g., claude-sonnet-4-20250514) are supported through the same provider interface.


---

## Outputs & Artifacts

| Artifact | Produced When | Contents |
|---|---|---|
| Stdout logs | All runs | Sure/unsure counts, per-file explanations |
| evaluation_output/run_X.json | Evaluation mode | Metrics, recommendations, generated fixes |
| evaluation_output/evaluation_summary.json | Evaluation mode | Aggregated stats and repository token counts |


Generated patches are stored in the metrics JSON; no files are altered unless you apply them manually.


---

## Troubleshooting

- Validation warnings: GPT-4/4o responses that use keys like needs_updates or steps are automatically coerced to the expected schema.
- Verbose recommendations: Prompting instructs the model to produce concise, file-specific actions. If you still encounter excessive output, try GPT-4o for shorter completion times, or adjust --model_name to a faster variant.
- Missing Git metadata: When pointed at a non-git directory, the diff loader emits an empty context and the pipeline still runs.
- Path resolution errors: Heuristic resolution automatically corrects repeated segments (server/server/...) before reading files or applying diffs.


---

## Cross-Commit Analysis Memory

Artifact Sync introduces a persistent analysis memory mechanism that extends change-impact analysis across multiple commits. Instead of treating each commit as an isolated analysis task, the tool maintains previously discovered relationships between source files and their impacted files, allowing dependency knowledge to be reused and updated as the repository evolves.

### How It Works

1. **Relationship Extraction** – Extracts relationships between source files and impacted files, identifying the evidence supporting each relationship.
2. **Persistent Storage** – Stores relationships in `.artifact-sync/memory.json` within the analyzed repository.
3. **Cross-Commit Reuse** – Reuses previously stored relationships during subsequent commit analyses.
4. **Selective Validation** – Validates only relationships originating from source files modified in the current commit.
5. **Relationship Preservation** – Preserves relationships originating from unchanged source files without unnecessarily revalidating them.
6. **Relationship Updates** – Updates relationships affected by file renames so that obsolete file paths are not retained as active relationships.
7. **Relationship Removal** – Removes relationships associated with deleted files only when explicit negative evidence confirms that they are no longer valid.

### Relationship Representation

Each relationship is stored independently with the following information:

- **Source File** – The file from which the relationship originates.
- **Impacted File** – The file potentially affected by changes to the source file.
- **Evidence Type** – The basis of the relationship, such as imports, symbols, schemas, or semantic dependencies.

No confidence score is stored for individual relationships.

### Validation Strategy

The memory validation process combines two approaches:

- **Deterministic Validation** – Uses deterministic checks to validate structural relationships.
- **LLM-based Validation** – Uses language model reasoning to validate semantic relationships that require contextual understanding.

This approach allows Artifact Sync to maintain and reuse dependency knowledge across commits, selectively validate affected relationships, and preserve previously established relationships that remain unaffected by new changes.


---

## Contributing & License

Issues and pull requests are welcome. This public repo mirrors the backend CLI; please open discussions in GitHub issues. See LICENSE for usage terms.


---

Happy analyzing!
