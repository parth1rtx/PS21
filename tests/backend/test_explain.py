import numpy as np
import pandas as pd
from app.services.explain import lightgbm_drivers
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression


def toy():
    rng = np.random.default_rng(0)
    X = pd.DataFrame({"a": rng.random(300), "b": rng.random(300)})
    return X, (X["a"] > 0.5).astype(int)


def test_drivers_point_at_the_informative_feature():
    X, y = toy()
    model = LGBMClassifier(n_estimators=20, verbose=-1, random_state=0).fit(X, y)
    drivers = lightgbm_drivers(model, pd.DataFrame({"a": [0.95], "b": [0.5]}))
    assert drivers and drivers[0][0] == "a" and drivers[0][2] > 0


def test_non_tree_model_gives_no_drivers():
    X, y = toy()
    assert lightgbm_drivers(LogisticRegression().fit(X, y), X.iloc[[0]]) == []