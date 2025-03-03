# Path Counter

Counts the number of paths between two nodes in a graph.

## Setup

### With Virtualenv

System-wide dependencies:
 - gcc
 - SageMath
 - Python 3

To set up for use with all available solvers:
```
$ git clone
$ virtualenv --system-site-packages path_counter
$ cd path_counter
$ source ./bin/activate
$ make
```

### With Anaconda

System-wide dependencies:
 - gcc
 - Anaconda
 - Python 3

To set up for use with all available solvers:
```
$ git clone
$ conda config --add channels conda-forge
$ conda config --set channel_priority strict
$ conda create -n sage sage python=3.12
$ conda activate sage
$ cd path_counter
$ source ./bin/activate
$ make
```

## Usage

Run the solver on a specific instance (in .col format) via:
`PYTHONPATH=src python -m path_counter.main --solver <solver> <instance>`

## Test Suite

To run basic tests on one of the solvers,
use ```pytest tests/correctness -k "<solver ID>"```.
To also include benchmarking,
just run ```pytest -k "<solver ID>"```.
Note that weaker solvers in particular may take a long time to complete the tests.
