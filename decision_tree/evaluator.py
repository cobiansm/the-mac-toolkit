import pandas as pd
import numpy as np

class Evaluator:

  def __init__(self, y_true, y_pred, classes=("Yes", "No")):
    self.y_pred = pd.Series(list(y_pred), name="Predicted")
    self.y_true = pd.Series(list(y_true), name="Real")
    # the first class is the positive one
    self.classes = list(classes)
    self.df_confusion = None

  def get_confusion_matrix(self):
    #          Predicted
    #          Pos   Neg
    #        +-----+-----+
    #    Pos |  TP |  FN |
    # Actual +-----+-----+
    #    Neg |  FP |  TN |
    #        +-----+-----+
    self.df_confusion = pd.crosstab(self.y_true, self.y_pred)
    self.df_confusion = self.df_confusion.reindex(index=self.classes, columns=self.classes, fill_value=0)
    return self.df_confusion

  def counts(self):
    # TP, FN, FP, TN from the confusion matrix
    if self.df_confusion is None:
      self.get_confusion_matrix()
    (tp, fn), (fp, tn) = self.df_confusion.to_numpy()
    return int(tp), int(fn), int(fp), int(tn)

  def accuracy(self):
    # accuracy = success (diagonal sum) / total
    tp, fn, fp, tn = self.counts()
    return (tp + tn) / (tp + fn + fp + tn)

  def precision(self):
    # precision = TP / (TP + FP)
    tp, fn, fp, tn = self.counts()
    return tp / (tp + fp) if tp + fp else 0.0

  def sensitivity(self):
    # sensitivity (recall) = TP / (TP + FN)
    tp, fn, fp, tn = self.counts()
    return tp / (tp + fn) if tp + fn else 0.0

  def specificity(self):
    # specificity = TN / (TN + FP)
    tp, fn, fp, tn = self.counts()
    return tn / (tn + fp) if tn + fp else 0.0

  def report(self):
    # print the confusion matrix and the metrics
    confusion_matrix = self.get_confusion_matrix()
    success = int(np.diag(confusion_matrix.to_numpy()).sum())
    total = int(confusion_matrix.to_numpy().sum())
    print("Confusion matrix (rows = real, columns = predicted):")
    print(confusion_matrix)
    print()
    print("Aciertos: {} de {}".format(success, total))
    print("Exactitud: {:.2%}".format(self.accuracy()))
    print("Precisión: {:.2%}".format(self.precision()))
    print("Sensibilidad: {:.2%}".format(self.sensitivity()))
    print("Especificidad: {:.2%}".format(self.specificity()))
