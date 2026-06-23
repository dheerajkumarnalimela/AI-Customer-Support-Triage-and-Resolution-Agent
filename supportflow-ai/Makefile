.PHONY: install dev run test lint format evaluate

install:
	python -m pip install -r requirements.txt

dev:
	python -m pip install -r requirements-dev.txt

run:
	python -m streamlit run app.py

test:
	python -m pytest -q

lint:
	python -m ruff check .
	python -m ruff format --check .

format:
	python -m ruff check . --fix
	python -m ruff format .

evaluate:
	python -m src.evaluation.evaluator

