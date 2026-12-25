# Development

## Supported Python and setup

Python 3.11 or newer is supported. Work in a virtual environment and install the package in editable mode with development tools:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. The project uses `pyproject.toml` as the single source for package and tool configuration. No external service, database, or API key is needed for the core checks. Install `.[openai]`, `.[anthropic]`, or `.[search-tavily]` to use those optional SDK adapters locally; their constructor tests use fake credentials and make no network calls. Article workflow integration tests use PydanticAI `TestModel` instances and an injected fake search capability. Search-adapter tests use a fake async SDK client. Optional checkpoint tests use LangGraph's in-memory saver and require no database. Keep local credentials outside tracked files and use environment variables or a secure configuration source for provider settings. The complete fake-backed matrix runs in CI across Python 3.11–3.14.

## Quality commands

```bash
ruff check .
ruff format --check .
ruff format .          # apply formatting
mypy
pytest
python -m build
python -m twine check dist/*
```

Ruff enforces selected correctness and style rules and formats Python. Mypy runs in strict mode for the package. Pytest is configured to discover `tests/`, with pytest-asyncio in auto mode. Build commands create both wheel and source distributions and validate their metadata. Run focused tests during development, then the full suite before submitting.

## Engineering conventions

- Follow PEP 8 and PEP 257. Use clear names and small modules organized by responsibility.
- Add type hints to public APIs and use Pydantic v2 conventions for validation contracts.
- Prefer async APIs for I/O-bound public operations and agent execution; do not make CPU-only helpers async without reason.
- Handle expected failures explicitly. Do not swallow exceptions or use broad catches without a clear boundary and observable handling.
- Avoid mutable defaults, circular imports, unnecessary globals, and business logic in configuration modules.
- Keep provider SDK calls outside article-domain logic. Do not add a dependency until a concrete feature needs it.
- Keep provider integration (SDK/API compatibility) separate from provider instance (named credentials and endpoint settings) and agent model selection.
- Preserve per-instance `base_url` overrides through the selected SDK when supported; document integration-specific endpoint and protocol limitations. Do not add a custom HTTP client when the SDK already supports the required endpoint configuration.
- Keep agents independent; workflow nodes own transitions, while LangGraph owns graph execution.
- Every autonomous loop must have configured finite limits and visible budget accounting.

## Git and contribution workflow

Use short, imperative commit subjects, for example `docs: clarify review routing`. Keep changes focused and explain behavior or architecture changes in the relevant documentation. For a contribution:

1. Create a focused branch from the current main branch.
2. Make a small, reviewable change and update docs when contracts or behavior change.
3. Run Ruff checks, formatting verification, mypy, and pytest when applicable.
4. Review the diff for secrets, unrelated files, and claims that exceed implemented behavior.
5. Open a pull request describing the motivation, changes, and verification performed.

The repository has no release or branching policy beyond these initial conventions; maintainers can refine it as contributors and releases are established.
