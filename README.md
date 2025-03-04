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
$ make
```

## Usage

Run the solver on a specific instance (in .col format) via:
`PYTHONPATH=src python -m path_counter.main --solver <solver> <instance>`

Due to the limitations of native integer types, the final path count will be modulo 2^64.

## Test Suite

To run basic tests on one of the solvers,
use ```pytest tests/correctness -k "<solver ID>"```.
To also include benchmarking,
just run ```pytest -k "<solver ID>"```.
Note that weaker solvers in particular may take a long time to complete the tests.

If you want to test on challenge instances with small pathwidth where python solvers can solve almost all,
you can run ```pytest tests/instances/test_challenge_instances.py::test_instance_smallpw -k "<solver ID>"```.

Similarly, you can test on challenge instances with larger pathwidths where Native Simpath can solve almost all,
you can run ```pytest tests/instances/test_challenge_instances.py::test_instance_largepw -k "<solver ID>"```

## Project Structure

The project directory contains the following components:

- `benchmark_data/`: Results of benchmarking both our solvers and comparable solvers
- `data/`: Challenge instances in the `.col` format, split into public and private instances
- `data_analysis/`: CSV files and Jupyter notebooks with statistics on the challenge instances (Oguz)
- `src/`: Source code for the solvers and benchmarks:
  - `benchmarking/`: Code to perform benchmarks and collect and plot their results (Oguz)
  - `native/`: Native SimPath (Philip)
  - `frontier*.py`, `zdd.py`: Python frontier search (Oguz)
  - `dfs_rx.py`: Depth-first search (Oguz)
  - `dp_on_td.py`, `dp_solver.py`, `tree_decomp.py`: Edge-based dynamic programming on tree decompositions (Oguz)
  - `graphillion_solver.py`: Interface to Graphillion (Oguz)
  - `grid_solver.py`: Python solver for grid graphs (Oguz)
  - `node_dp*.py`: Proof-of-concept node-based dynamic programming approch on tree decompositions (Philip)
  - `simple_reducer.py`: Simple (and weighted) reductions for instances (shared)
  - `cut_reducer.py`: Instance decomposer using cuts (Philip)
  - `edge_orderer.py`: Creates edge orderings for frontier-based solvers (Oguz)
- `tests/`: Unit tests for the solvers. Split into subdirectories for different test categories. (Philip)


