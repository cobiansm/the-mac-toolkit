import pandas as pd

# allowed values of each column (all of them are categorical)
CATEGORIES = {
  "Outlook": ["Sunny", "Overcast", "Rain"],
  "Temperature": ["Hot", "Mild", "Cool"],
  "Humidity": ["High", "Normal"],
  "Wind": ["Weak", "Strong"],
  "PlayVoley": ["Yes", "No"],
}

class Preprocessor:

  def __init__(self, target="PlayVoley"):
    self.target = target
    self.attributes = [c for c in CATEGORIES if c != target]
    self.df = None
    self.train = None
    self.test = None

  def load_data(self, file_path):
    # load the csv as text so every value stays categorical
    self.df = pd.read_csv(file_path, dtype=str)

  def validate(self):
    # every expected column must exist
    for column in CATEGORIES:
      if column not in self.df.columns:
        raise ValueError("Missing column: {}".format(column))

    # no empty values
    if self.df[list(CATEGORIES)].isnull().values.any():
      raise ValueError("The dataset has empty values")

    # every value must be one of the allowed categories (labels must be Yes / No)
    for column, values in CATEGORIES.items():
      unknown = set(self.df[column]) - set(values)
      if unknown:
        raise ValueError("Unknown values in {}: {}".format(column, ", ".join(sorted(unknown))))

  def train_test_split(self, ratio=0.8, seed=42):
    # pick the test rows randomly inside each class, so test has both Yes and No
    test = self.df.groupby(self.target, group_keys=False).sample(frac=1 - ratio, random_state=seed)

    # the remaining rows are the train df
    self.train = self.df.drop(test.index).reset_index(drop=True)
    self.test = test.reset_index(drop=True)

  def run(self, file_path, ratio=0.8, seed=42):
    # run the preprocessing routine
    self.load_data(file_path)
    self.validate()
    self.train_test_split(ratio, seed)
    return self.train, self.test
