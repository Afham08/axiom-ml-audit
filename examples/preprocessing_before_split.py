"""Intentionally flawed teaching fixture. Compare with clean.py."""
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score

X, y = make_classification(n_samples=560, random_state=73)
X = StandardScaler().fit_transform(X)
X_train, X_test, y_train, y_test = train_test_split(X, y, stratify=y, random_state=73)
model = LogisticRegression().fit(X_train, y_train)
print(balanced_accuracy_score(y_test, model.predict(X_test)))

