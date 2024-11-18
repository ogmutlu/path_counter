import sys
sys.path.append('./src/')

import instance
import dfs_rx as d
import instance
import sample
import rustworkx as rx
import unittest
import matplotlib.pyplot as plt
from rustworkx.visualization import mpl_draw
import random

def inst_to_ELT(inst):
    E = list(inst.graph.edge_list())
    L = inst.max_length
    T = (inst.start, inst.target)
    return (E, L, T)


inst_simple = instance.Instance(G=rx.generators.generalized_petersen_graph(5, 2), s=1, t=2, k=3) 

num_nodes = 20  
probability = 0.3  

#random_graph = rx.undirected_gnp_random_graph(num_nodes, probability)
#s, t = random.sample(list(random_graph.node_indices()), 2)
#k = random.sample(range(1, 5), 1)[0]
#print(s, t, k)
#inst_random = instance.Instance(G=random_graph, s=s, t=t, k=k)
#E, L, T = inst_to_ELT(inst_random)

samples = 5
# Generate a random Erdős-Rényi graph
random_graphs = [rx.undirected_gnp_random_graph(num_nodes, probability, seed=i) for i in range(samples)]
random_instances = [instance.Instance(G=G, 
                                      s=random.sample(list(G.node_indices()), 1)[0], 
                                      t=random.sample(list(G.node_indices()), 1)[0], 
                                      k=random.sample(range(1, 5), 1)[0]) for G in random_graphs]


list_ELT = [inst_to_ELT(inst) for inst in random_instances]

print(random_instances[0])
mpl_draw(random_graphs[0], with_labels=True)
plt.show()


class BasicTestSuite(unittest.TestCase):

    def test_against_sample(self):
        for i in range(samples):
            try:
                assert (len(d.find_all_simple_paths_inst(inst=random_instances[i])) == 
                        len(d.find_all_simple_paths2_inst(inst=random_instances[i])) ==
                        sample.count_sample(list_ELT[i][0], list_ELT[i][1], list_ELT[i][2])
                        )
                print(f"instance {i} successfull")
            except:
                print(random_instances[i])
                mpl_draw(random_graphs[i], with_labels=True)
                plt.show()
        

if __name__ == '__main__':
    unittest.main()
    