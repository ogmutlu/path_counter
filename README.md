# Path Counter

Counts the number of paths between two nodes in a graph.

#### Setup

##### To use sage library:

- Install anaconda
- Add the conda-forge channel: ```conda config --add channels conda-forge```
- Change channel priority to strict: ```conda config --set channel_priority strict```
- cretae new environment with "sage": ```conda create -n sage sage python=3.12```
- ```conda activate sage```
- Install other requirements: ```pip install -r requirements.txt```


#### Testing

To run basic tests on one of the solvers,
use ```pytest tests/correctness -k "<solver ID>"```.
To also include benchmarking,
just run ```pytest -k "<solver ID>"```.
