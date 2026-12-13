"""Hafta 4 öğrenci görevi: model fonksiyonlarını burada tamamlayın.

Föydeki core/ml_model.py tam çözümünü adım adım yazarak öğrenin.
"""
import pandas as pd

DROP_COLUMNS = ["id", "label", "attack_cat"]
CATEGORICAL_COLUMNS = ["proto", "service", "state"]


def split_features_target(df: pd.DataFrame):
    # GÖREV 1: X ve y ayrımını yazın.
    raise NotImplementedError("GÖREV 1: split_features_target")


def build_pipeline(X_train: pd.DataFrame):
    # GÖREV 2: ColumnTransformer + DecisionTreeClassifier.
    raise NotImplementedError("GÖREV 2: build_pipeline")


def train_model(train_df: pd.DataFrame):
    # GÖREV 3: fit yalnız eğitim verisinde yapılacak.
    raise NotImplementedError("GÖREV 3: train_model")


def predict_labels(pipeline, df: pd.DataFrame):
    # GÖREV 4: Modelin predict çıktısını üretin.
    raise NotImplementedError("GÖREV 4: predict_labels")


def calculate_metrics(y_true, y_pred):
    # GÖREV 5: accuracy, precision, recall, f1 ve confusion matrix.
    raise NotImplementedError("GÖREV 5: calculate_metrics")


def evaluate_model(pipeline, test_df: pd.DataFrame):
    # GÖREV 6: Test veri setine yalnızca predict uygulayın.
    raise NotImplementedError("GÖREV 6: evaluate_model")
