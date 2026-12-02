.PHONY: install api ui test
install:
	python -m pip install -r requirements.txt
api:
	uvicorn backend.main:app --reload --reload-dir backend
ui:
	streamlit run streamlit_app/app.py
test:
	pytest
