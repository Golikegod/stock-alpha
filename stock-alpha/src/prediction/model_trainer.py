"""
预测模型训练框架

从历史特征数据构建训练集 → 训练 LightGBM/XGBoost 集成模型
输出：上涨/下跌/震荡三分类概率
"""

import pandas as pd
import numpy as np
from typing import Optional, Tuple, List
from dataclasses import dataclass

from .model_persistence import ModelPersistence


class _RuleBasedClassifier:
    """无ML库时的朴素分类器（可pickle）"""
    def __init__(self):
        self.feature_cols: List[str] = []
        self.classes_: List[int] = [0, 1, 2]
        self.means: dict = {}

    def fit(self, X: pd.DataFrame, y: pd.Series):
        for c in self.classes_:
            mask = y == c
            if mask.sum() > 0:
                self.means[c] = X[mask].mean()
            else:
                self.means[c] = X.mean()

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        preds = []
        for _, row in X.iterrows():
            dists = {}
            for c in self.classes_:
                if c in self.means:
                    dists[c] = np.abs(row - self.means[c]).mean()
            preds.append(min(dists, key=dists.get))
        return np.array(preds)

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        preds = self.predict(X)
        proba = np.zeros((len(X), 3))
        for i, p in enumerate(preds):
            proba[i, p] = 0.6
            proba[i, (p + 1) % 3] = 0.2
            proba[i, (p + 2) % 3] = 0.2
        return proba

@dataclass
class TrainResult:
    """训练结果"""
    model: object
    version: str
    metrics: dict
    feature_importance: pd.DataFrame


class ModelTrainer:
    """模型训练器"""

    def __init__(self, model_dir: str = "./models"):
        self.persistence = ModelPersistence(model_dir)
        self.name = "ModelTrainer"

    def build_label(
        self,
        price_df: pd.DataFrame,
        forward_days: int = 1,
        threshold: float = 0.005,
    ) -> pd.DataFrame:
        """
        构建标签：次日涨跌/震荡

        Args:
            price_df: 包含 stock_code/trade_date/close 的行情
            forward_days: 前看天数
            threshold: 涨跌幅阈值（>threshold=涨，<-threshold=跌，中间=震）

        Returns:
            DataFrame: stock_code, trade_date, label (0=跌, 1=震, 2=涨)
        """
        df = price_df.copy()
        df = df.sort_values(["stock_code", "trade_date"])

        # 次日收益率
        df["fwd_return"] = df.groupby("stock_code")["close"].pct_change(-forward_days)

        def label_from_return(r):
            if pd.isna(r):
                return np.nan
            if r > threshold:
                return 2  # 涨
            elif r < -threshold:
                return 0  # 跌
            else:
                return 1  # 震荡

        df["label"] = df["fwd_return"].apply(label_from_return)

        return df[["stock_code", "trade_date", "label", "fwd_return"]].dropna()

    def prepare_features(
        self,
        price_df: pd.DataFrame,
        flow_df: Optional[pd.DataFrame] = None,
        lookback: int = 20,
    ) -> pd.DataFrame:
        """
        构建特征矩阵

        使用技术指标作为特征
        """
        df = price_df.copy()
        df = df.sort_values(["stock_code", "trade_date"])

        # 收益率特征
        for n in [1, 5, 10, 20]:
            df[f"RET_{n}d"] = df.groupby("stock_code")["close"].pct_change(n)

        # 波动率特征
        for n in [5, 10, 20]:
            df[f"VOL_{n}d"] = df.groupby("stock_code")[f"RET_{n}d"].transform(
                lambda x: x.rolling(n, min_periods=3).std()
            )

        # RSI
        def calc_rsi(series, period=14):
            delta = series.diff()
            gain = delta.clip(lower=0).rolling(period).mean()
            loss = (-delta.clip(upper=0)).rolling(period).mean()
            rs = gain / loss.replace(0, np.nan)
            return 100 - (100 / (1 + rs))

        df["RSI_14"] = df.groupby("stock_code")["close"].transform(
            lambda x: calc_rsi(x, 14)
        )

        # 资金流特征
        if flow_df is not None and len(flow_df) > 0:
            flow_cols = ["net_inflow_main"]
            for col in flow_cols:
                if col in flow_df.columns:
                    df[col] = flow_df[col]

            for n in [5, 20]:
                df[f"INFLOW_SUM_{n}d"] = df.groupby("stock_code")[col].transform(
                    lambda x: x.rolling(n, min_periods=3).sum()
                )

        return df

    def train(
        self,
        features_df: pd.DataFrame,
        labels_df: pd.DataFrame,
        model_name: str = "stock_proba",
        model_type: str = "lightgbm",
        test_ratio: float = 0.2,
    ) -> TrainResult:
        """
        训练模型

        Args:
            features_df: 特征矩阵
            labels_df: 标签（from build_label）
            model_name: 模型名称
            model_type: "lightgbm" / "xgboost" / "ensemble"
            test_ratio: 测试集比例

        Returns:
            TrainResult
        """
        # 合并特征和标签
        merged = features_df.merge(
            labels_df[["stock_code", "trade_date", "label"]],
            on=["stock_code", "trade_date"],
            how="inner",
        ).dropna()

        # 特征列
        feature_cols = [
            c for c in merged.columns
            if c.startswith("RET_") or c.startswith("VOL_") or
            c.startswith("INFLOW_") or c in ["RSI_14", "net_inflow_main"]
        ]

        X = merged[feature_cols].fillna(0)
        y = merged["label"].astype(int)

        # 训练/测试分割
        split_idx = int(len(X) * (1 - test_ratio))
        X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

        # 训练
        model, metrics, importance = self._do_train(
            X_train, y_train, X_test, y_test, model_type
        )

        # 保存
        version = self.persistence.save_model(
            model=model,
            model_name=model_name,
            model_type=model_type,
            metrics=metrics,
            feature_names=feature_cols,
        )

        return TrainResult(
            model=model,
            version=version,
            metrics=metrics,
            feature_importance=importance,
        )

    def _do_train(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_test: pd.DataFrame,
        y_test: pd.Series,
        model_type: str,
    ) -> Tuple[object, dict, pd.DataFrame]:
        """
        执行实际训练

        Returns: (model, metrics, feature_importance)
        """
        # 优先尝试 LightGBM
        try:
            import lightgbm as lgb
            has_lgb = True
        except ImportError:
            has_lgb = False

        try:
            import xgboost as xgb
            has_xgb = True
        except ImportError:
            has_xgb = False

        if model_type == "lightgbm" and has_lgb:
            model = lgb.LGBMClassifier(
                n_estimators=100,
                max_depth=5,
                learning_rate=0.1,
                num_leaves=31,
                random_state=42,
                verbose=-1,
            )
            model.fit(X_train, y_train)
            importance = pd.DataFrame({
                "feature": X_train.columns,
                "importance": model.feature_importances_,
            }).sort_values("importance", ascending=False)

        elif model_type == "xgboost" and has_xgb:
            model = xgb.XGBClassifier(
                n_estimators=100,
                max_depth=5,
                learning_rate=0.1,
                random_state=42,
                use_label_encoder=False,
                eval_metric="mlogloss",
                verbosity=0,
            )
            model.fit(X_train, y_train)
            importance = pd.DataFrame({
                "feature": X_train.columns,
                "importance": model.feature_importances_,
            }).sort_values("importance", ascending=False)

        else:
            # 无 ML 库时使用朴素分类器
            model = _RuleBasedClassifier()
            model.fit(X_train, y_train)
            importance = pd.DataFrame({
                "feature": X_train.columns,
                "importance": np.ones(len(X_train.columns)) / len(X_train.columns),
            })

        # 评估
        y_pred = model.predict(X_test)
        y_proba = model.predict_proba(X_test)

        accuracy = (y_pred == y_test).mean()

        metrics = {
            "accuracy": float(accuracy),
            "train_size": len(X_train),
            "test_size": len(X_test),
            "n_features": len(X_train.columns),
        }

        return model, metrics, importance
