.PHONY: help install dev test lint build check clean publish-test publish tag

PYTHON ?= python3

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	  awk 'BEGIN {FS=":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

install:  ## Install the package
	$(PYTHON) -m pip install .

dev:  ## Install with dev extras (pytest, build, twine)
	$(PYTHON) -m pip install -e ".[dev]"

test:  ## Run the test suite
	$(PYTHON) -m pytest -q

build: clean  ## Build sdist + wheel into dist/
	$(PYTHON) -m build

check: build  ## Validate the built artifacts with twine
	$(PYTHON) -m twine check dist/*

clean:  ## Remove build artifacts and caches
	rm -rf dist build *.egg-info src/*.egg-info .pytest_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +

publish-test: check  ## Upload to TestPyPI
	$(PYTHON) -m twine upload --repository testpypi dist/*

publish: check  ## Upload to PyPI (prefer the tag-triggered GitHub Action instead)
	$(PYTHON) -m twine upload dist/*

tag:  ## Create+push a git tag from the version in pyproject.toml (triggers CI publish)
	@v=$$($(PYTHON) -c "import tomllib;print(tomllib.load(open('pyproject.toml','rb'))['project']['version'])"); \
	  echo "Tagging v$$v"; git tag "v$$v" && git push origin "v$$v"
