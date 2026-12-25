# Performance and cost evaluation

ContentForge records one trace event per completed agent invocation. Each event includes duration, input tokens, output tokens, and total tokens. A workflow result also exposes aggregate input and output token totals. These values support comparisons without embedding a provider price list in the library.

## Repeatable performance runs

For a model-backed comparison, record the Git revision, Python version, ContentForge and SDK versions, provider integration, provider instance endpoint type (official, gateway, or local), model name, request language, profile, workflow budget, and test-set revision. Keep prompts, research fixtures, and search results fixed when comparing models. Run each case at least five times, discard warm-up runs, and report median and p95 total duration, per-node duration, input/output tokens, route outcome, and failure count. Keep network search and provider calls behind explicit credentials; fake-model runs should remain the default CI check.

Do not compare latencies from different endpoints or regions as model-only results. Do not treat fake-model timings as provider performance. Record the endpoint class without writing credentials or full URLs containing sensitive query parameters.

## Cost estimates

For each agent model, use a dated rate card supplied by the evaluation operator. Estimate text-token charges as:

```text
estimated USD = sum((input_tokens × input_USD_per_million)
                  + (output_tokens × output_USD_per_million)) / 1,000,000
```

Apply the rate for the exact model and provider instance used by that event. Keep cached-token rates, batch discounts, tool charges, search charges, taxes, and provider-specific minimums as separate line items when applicable. This estimate is not a bill or a live price lookup. ContentForge does not bundle current prices because prices and billing rules change independently of the package.

Use the following columns in an evaluation CSV: `revision`, `case_id`, `integration`, `endpoint_class`, `model`, `language`, `profile`, `status`, `duration_ms`, `input_tokens`, `output_tokens`, `total_tokens`, `estimated_cost_usd`, and `failure_type`. Never include prompts, credentials, or confidential article inputs in a shared report.

## Interpretation limits

Token counts and durations are returned by the selected PydanticAI model run. They may not reflect provider-side retries, cache billing, rejected calls, hidden gateway routing, or separate search-provider charges. Capture provider usage/billing records separately when exact accounting is required.
