# node format (read by the page to draw the tree):
#   leaf:     {"label": "Yes", "samples": 5, "gini": 0.0}
#   decision: {"attribute": "Outlook", "children": {"Sunny": node, ...},
#              "majority": "Yes", "samples": 40, "gini": 0.42, "gain": 0.12}

class DecisionTree:

  def __init__(self, target="PlayVoley"):
    self.target = target
    self.root = None

  def gini(self, data):
    # Gini(S) = 1 - sum(p_i^2) over the classes of the target column
    raise NotImplementedError

  def weighted_gini(self, data, attribute):
    # Gini(A) = sum(n_v / n * Gini(S_v)) over the values of the attribute
    raise NotImplementedError

  def gain(self, data, attribute):
    # gain = Gini(S) - Gini(A)
    raise NotImplementedError

  def best_attribute(self, data, attributes):
    # attribute with the highest gain (ties: first one in the list)
    raise NotImplementedError

  def build(self, data, attributes):
    # recursive: leaf if the node is pure (or no attributes left -> majority class),
    # otherwise split by the best attribute and build one child per value
    raise NotImplementedError

  def fit(self, train_data, attributes):
    # build the tree from the training df
    self.root = self.build(train_data, list(attributes))

  def predict(self, example):
    # walk from the root following the example values until a leaf
    # (unknown value -> majority class of that node)
    raise NotImplementedError
