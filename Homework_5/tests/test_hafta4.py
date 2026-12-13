"""CyberGuard Hafta 4: önceki hafta kodlarını bozmadan ML testleri."""
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from core.data_loader import load_testing_data, load_training_data
from core.ml_model import (
    DROP_COLUMNS, split_features_target, build_pipeline, train_model,
    predict_labels, calculate_metrics, evaluate_model,
)


def tiny_df():
    return pd.DataFrame({
        "id": [1, 2, 3, 4, 5, 6],
        "proto": ["tcp", "udp", "tcp", "udp", "tcp", "udp"],
        "service": ["http", "dns", "http", "dns", "http", "dns"],
        "state": ["FIN", "CON", "FIN", "CON", "FIN", "CON"],
        "dur": [0.1, 0.4, 0.2, 0.5, 0.3, 0.6],
        "sbytes": [100, 1200, 200, 1300, 300, 1400],
        "attack_cat": ["Normal", "Generic", "Normal", "Generic", "Normal", "Generic"],
        "label": [0, 1, 0, 1, 0, 1],
    })


def test_feature_columns_exclude_leakage():
    X, y = split_features_target(tiny_df())
    assert not set(DROP_COLUMNS).intersection(X.columns)
    assert len(X) == len(y) == 6
    assert list(y) == [0, 1, 0, 1, 0, 1]


def test_build_pipeline_is_trainable():
    from sklearn.pipeline import Pipeline
    X, y = split_features_target(tiny_df())
    pipeline = build_pipeline(X)
    assert isinstance(pipeline, Pipeline)
    assert hasattr(pipeline, "fit")
    pipeline.fit(X, y)
    assert len(pipeline.predict(X)) == len(X)


def test_tiny_train_and_predict():
    data = tiny_df()
    model = train_model(data)
    pred = predict_labels(model, data)
    assert len(pred) == 6
    assert set(pred).issubset({0, 1})


def test_metrics_known_matrix():
    result = calculate_metrics([0, 0, 1, 1], [0, 1, 0, 1])
    assert result["confusion_matrix"] == [[1, 1], [1, 1]]
    assert result["accuracy"] == pytest.approx(.5)
    assert result["precision"] == pytest.approx(.5)
    assert result["recall"] == pytest.approx(.5)
    assert result["f1"] == pytest.approx(.5)


def test_metrics_zero_division_safe():
    r = calculate_metrics([0, 0], [0, 0])
    assert r["precision"] == 0.0 and r["recall"] == 0.0


def test_invalid_labels_rejected():
    d = tiny_df()
    d.loc[0, "label"] = 2
    with pytest.raises(ValueError):
        split_features_target(d)


def test_unknown_categories_are_ignored():
    d = tiny_df()
    model = train_model(d)
    d.loc[0, "proto"] = "never-seen-protocol"
    p = predict_labels(model, d)
    assert len(p) == 6


def test_mismatched_feature_columns_rejected():
    d = tiny_df()
    model = train_model(d)
    altered = d.drop(columns=["sbytes"])
    with pytest.raises(ValueError):
        predict_labels(model, altered)


def test_evaluate_does_not_fit(monkeypatch):
    d = tiny_df()
    model = train_model(d)
    def forbidden_fit(*args, **kwargs):
        raise AssertionError("TEST setinde fit çalıştırılmamalı")
    monkeypatch.setattr(model, "fit", forbidden_fit)
    metrics = evaluate_model(model, d)
    assert 0 <= metrics["f1"] <= 1


def test_real_train_and_test_sizes_and_columns():
    train = load_training_data()
    test = load_testing_data()
    assert len(train) == 175341
    assert len(test) == 82332
    Xtrain, _ = split_features_target(train)
    Xtest, _ = split_features_target(test)
    assert list(Xtrain.columns) == list(Xtest.columns)


def test_real_data_test_labels():
    test = load_testing_data()
    assert int((test["label"] == 0).sum()) == 37000
    assert int((test["label"] == 1).sum()) == 45332
