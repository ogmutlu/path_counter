default: init native

init:
	pip install -r requirements.txt

native:
	CFLAGS="-O3" cythonize -i src/path_counter/native/frontier.pyx

test-correct:
	pytest tests/correctness/
