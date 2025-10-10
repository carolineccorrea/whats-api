install:
	venv\Scripts\python.exe -m pip install -e .

run:
	venv\Scripts\python.exe -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

format:
	venv\Scripts\python.exe -m pip install black isort
	venv\Scripts\python.exe -m black src
	venv\Scripts\python.exe -m isort src
