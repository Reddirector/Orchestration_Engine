.PHONY: test verify

test:
	uv run pytest tests

verify:
	(cd ../.. && uv run pytest -q tests)
	uv run pytest -q tests
	uv run pytest -s tests/test_mode_m_gold.py
	uv run pytest -s tests/test_no_silent_except.py
	uv run python scripts/make_report.py
	uv run python scripts/verify_results.py
