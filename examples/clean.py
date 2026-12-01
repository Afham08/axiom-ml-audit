"""Runnable reference workflow with training-only fitted preprocessing."""
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import balanced_accuracy_score

X, y = make_classification(n_samples=560, random_state=73)
X_train, X_test, y_train, y_test = train_test_split(X, y, stratify=y, random_state=73)
model = make_pipeline(StandardScaler(), LogisticRegression())
model.fit(X_train, y_train)
print(balanced_accuracy_score(y_test, model.predict(X_test)))

