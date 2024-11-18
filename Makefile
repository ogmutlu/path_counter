init:
	pip install -r requirements.txt

test-correct:
	pytest tests/correctness/
