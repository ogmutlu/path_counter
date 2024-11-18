# Path Counter

Counts the number of paths between two nodes in a graph.

#### Setup

- Install python 3.11.10
- Open up a new virtual environemnt e.g. 
```python -m venv ./venv```
```source /venv/bin/activate```
- Run ```pip install -r requirements.txt```

#### Testing

To run basic tests on one of the solvers,
use ```pytest tests/correctness -k "<solver ID>"```.
To also include benchmarking,
just run ```pytest -k "<solver ID>"```.
