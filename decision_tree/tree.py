# node format (read by the page to draw the tree):
#   leaf:     {"label": "Yes", "samples": 5, "gini": 0.0}
#   decision: {"attribute": "Outlook", "children": {"Sunny": node, ...},
#              "majority": "Yes", "samples": 40, "gini": 0.42, "gain": 0.12}

class DecisionTree:

  def __init__(self, target="PlayVoley"):
    self.target = target
    self.root = None

  def gini(self, data):
    # Gini(S) = 1 - sum(p_i^2)
    total = 0
    for count in data[self.target].value_counts():
      total += (count / len(data)) ** 2
    return 1 - total

  def weighted_gini(self, data, attribute):
    # Gini(A) = sum(n_v / n * Gini(S_v)) 
    weighted_total = 0
    pondered_gini = 0
    for value in data[attribute].unique():
      group = data[data[attribute] == value]
      group_gini = self.gini(group)   
      weight = len(group) / len(data)
      pondered_gini += group_gini * weight
    return pondered_gini                     

  def gain(self, data, attribute):
    # gain = Gini(S) - Gini(A)
    return self.gini(data) - self.weighted_gini(data, attribute)

  def best_attribute(self, data, attributes):
    # attribute with the highest gain (ties: first one in the list)
    best = attributes[0]
    max_gain = self.gain(data, best)
    for attribute in attributes[1:]:
      gain = self.gain(data, attribute)
      if gain > max_gain:
        max_gain = gain
        best = attribute
    return best

  def build(self, data, attributes):
    # recursive: leaf if the node is pure (or no attributes left -> majority class),
    # otherwise split by the best attribute and build one child per value
    # Build the decision tree recursively from a pandas DataFrame
    if data.empty:
      raise ValueError("Training data cannot be empty")

    # Calculate the majority class and node impurity
    majority = data[self.target].value_counts().idxmax()
    impurity = self.gini(data)
    samples = len(data)

    # Return a leaf if the node is pure or no attributes remain
    if impurity == 0 or not attributes:
      return {
        "label": majority,
        "samples": samples,
        "gini": impurity
      }

    # Choose the attribute with the highest Gini gain
    attribute = self.best_attribute(data, attributes)
    if attribute not in attributes:
      raise ValueError("Best attribute is not in the available attributes")

    # Do not reuse the selected attribute in descendants
    remaining = [attr for attr in attributes if attr != attribute]
    children = {}

    # Create one child for each observed attribute value
    for value in data[attribute].unique():
      subset = data[data[attribute] == value]
      children[value] = self.build(subset, remaining)

    # Return the decision node in the format expected by the GUI
    return {
      "attribute": attribute,
      "children": children,
      "majority": majority,
      "samples": samples,
      "gini": impurity,
      "gain": self.gain(data, attribute)
    }

  def fit(self, train_data, attributes):
    # build the tree from the training df
    self.root = self.build(train_data, list(attributes))

  def predict(self, example):
    # Walk from the root until a leaf is reached
    if self.root is None:
      raise ValueError("The decision tree has not been trained")

    node = self.root

    while "label" not in node:
      # Read the attribute and its value in the example
      attribute = node["attribute"]
      value = example.get(attribute)

      # Use the majority class if the branch is not known
      if value not in node["children"]:
        return node["majority"]

      # Follow the matching branch
      node = node["children"][value]

    # Return the class stored in the leaf
    return node["label"]

    
