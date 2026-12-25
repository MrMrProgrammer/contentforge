# Release process

ContentForge has not published a release. This checklist describes the repository-side release steps; publishing remains a maintainer action.

## Before release

1. Select and add a distribution license. The repository currently has no selected license, so publishing distributions must wait until the owner resolves that decision.
2. Confirm `pyproject.toml` version and compatibility bounds for Python, PydanticAI, LangGraph, and optional SDK extras.
3. Add a dated version section to `CHANGELOG.md` and move completed entries out of `Unreleased`.
4. Review the documented integration capability table and test each advertised SDK extra.
5. Run the CI checks on every supported Python version. Build sdist and wheel and validate both with `twine check`.
6. Install the wheel in a clean environment and run the package import smoke check. For a provider integration, construct its SDK model with a fake key and do not send a request.
7. Review generated package contents for secrets, local files, and missing documentation.

## Repository release script

After the license and versioned changelog entry are in place, run:

```bash
./scripts/publish_pypi.sh --dry-run
./scripts/publish_pypi.sh
```

The script builds a fresh wheel and source distribution in a temporary directory, validates both with Twine, then uploads directly to the official PyPI endpoint. It prompts for a PyPI API token without echoing it and does not read the TestPyPI configuration. `TWINE_PASSWORD` can be supplied by a protected secret manager instead. The script refuses to publish until `pyproject.toml` declares a license, a `LICENSE*` or `COPYING*` file exists, and the changelog has a dated section for the current package version. `--dry-run` performs the release checks but skips authentication and upload.

## Versioning and publication

Use PEP 440-compatible versions and semantic versioning intent: increment the patch for compatible fixes, minor for compatible additions, and major for breaking public contract changes. Until `1.0.0`, document that public APIs may change and keep the changelog explicit about migration impact.

After maintainers approve the concrete artifacts, create an annotated `vX.Y.Z` tag matching `pyproject.toml` and publish through the project’s authorized PyPI trusted-publishing configuration or a maintainer-controlled upload environment. Do not commit PyPI tokens or publish from ordinary CI jobs. Verify the uploaded files and metadata on PyPI, then record the release date and any compatibility notes in the changelog.

## Compatibility review

For every release, review the supported Python range, required dependencies, each optional extra, provider SDK endpoint behavior, schema changes, checkpoint compatibility, and search adapter behavior. Run fake-provider tests for all supported paths. Live provider checks are opt-in and should use explicitly controlled credentials and a cost-approved test endpoint; they are not required for the default CI job.
