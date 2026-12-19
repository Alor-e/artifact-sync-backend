# Artifact Sync Backend

A CLI-driven change-impact analysis and software artifact synchronization tool that inspects a repository's latest modifications, highlights affected files, and collects concise, actionable remediation steps. It can optionally generate patch-level fixes, making it useful both for research-style evaluations and practical engineering workflows.

---

## Key Capabilities

- **LLM-backed reasoning** – Works with OpenAI (GPT-4, GPT-4o, GPT-5), Anthropic, and Google Gemini through a unified provider layer.
- **Repository-aware context** – Supplies directory trees, recent diffs, and README snippets so the model understands project structure.
- **Concise recommendations** – Prompting is tuned to keep results file-specific and non-redundant, reducing token usage and review time.
- **Parallel refinement pipeline** – Uncertain candidates are escalated in batches, with automatic path resolution that guards against duplicated segments in model output.
- **Optional fix generation** – Evaluation runs can request unified-diff patches for files that require changes, without mutating the working tree.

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
