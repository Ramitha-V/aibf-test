import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.model_selection import TimeSeriesSplit, RandomizedSearchCV

def train_model(df: pd.DataFrame):
    """Trains the XGBoost model on the prepared data."""
    feature_cols = [col for col in df.columns if col.lower() != 'target']
    X = df[feature_cols]
    y = df['Target']
    
    # Use fewer estimators and iterations for faster training in a web context
    param_grid = {
        'n_estimators': [100, 200],
        'learning_rate': [0.05, 0.1],
        'max_depth': [3, 4, 5]
    }

    clf_model = xgb.XGBClassifier(objective='binary:logistic', eval_metric='logloss', use_label_encoder=False, random_state=42)
    tscv = TimeSeriesSplit(n_splits=5)
    
    random_search = RandomizedSearchCV(
        estimator=clf_model, 
        param_distributions=param_grid, 
        n_iter=10, 
        cv=tscv, 
        scoring='f1', 
        n_jobs=-1, 
        random_state=42
    )
    random_search.fit(X, y)
    return random_search.best_estimator_

def get_signals(model, df: pd.DataFrame):
    """Generates trading signals using the trained model."""
    feature_cols = [col for col in df.columns if col.lower() not in ['target', 'signal']]
    X = df[feature_cols]

    predictions = model.predict(X)
    signals = np.where(predictions == 1, 1, -1)
    
    df['Signal'] = signals
    df['Signal'] = df['Signal'].shift(1).fillna(0) # Shift to prevent look-ahead bias
    return df