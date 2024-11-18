#import sys
#sys.path.append('./')

from path_counter import sample

import unittest

E, L, T = sample.E, sample.L, sample.T

class BasicTestSuite(unittest.TestCase):
    """Basic test cases."""

    def test_absolute_truth_and_meaning(self):
        assert sample.count_sample(E, L, T) == 2


if __name__ == '__main__':
    unittest.main()
