"""
概率预测引擎

使用 LightGBM/XGBoost 集成预测涨跌概率
输入：六维特征向量
输出：上涨/下跌/震荡概率
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, List
from dataclasses import dataclass
import pickle
from pathlib import Path


@dataclass
class PredictionResult:
    """预测结果"""
    stock_code: str
    prob_up: float      # 上涨概率
    prob_down: float    # 下跌概率
    prob_neutral: float # 震荡概率
    expected_return: float  # 预期收益
    confidence: float   # 置信度（0~1）
    model_version: str
    feature_importance: Optional[Dict[str, float]] = None


class ProbaPredictor:
    """概率预测器"""

    def __init__(self, model_dir: str = "./models"):
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        self.name = "ProbaPredictor"
        self._model = None
        self._model_type = None

    def predict(
        self,
        stock_code: str,
        features: pd.Series,
    ) -> PredictionResult:
        """
        预测涨跌概率

        Args:
            stock_code: 股票代码
            features: 六维特征向量（各维度得分）

        Returns:
            PredictionResult
        """
        # 特征向量构建
        feature_vec = self._build_feature_vector(features)

        if self._model is None:
            # 无模型时使用规则预测
            return self._rule_based_predict(stock_code, features)

        # 模型预测
        try:
            proba = self._model.predict_proba(feature_vec)[0]
            # proba = [prob_down, prob_neutral, prob_up]
            confidence = float(np.max(proba))
            expected_return = float(
                proba[2] * 0.05 - proba[0] * 0.03 + proba[1] * 0.0
            )
            return PredictionResult(
                stock_code=stock_code,
                prob_up=float(proba[2]),
                prob_down=float(proba[0]),
                prob_neutral=float(proba[1]),
                expected_return=expected_return,
                confidence=confidence,
                model_version=self._model_type or "unknown",
            )
        except Exception:
            return self._rule_based_predict(stock_code, features)

    def _build_feature_vector(self, features: pd.Series) -> pd.DataFrame:
        """构建模型输入特征"""
        dim_names = ["behavior", "fund_flow", "technical", "basic", "sentiment", "risk"]
        vec = {}
        for dim in dim_names:
            vec[dim] = features.get(dim, 0.5)
        return pd.DataFrame([vec])

    def _rule_based_predict(
        self,
        stock_code: str,
        features: pd.Series,
    ) -> PredictionResult:
        """
        规则预测（无模型时的备选方案）

        基于六维得分加权计算概率
        """
        dim_names = ["behavior", "fund_flow", "technical", "basic", "sentiment", "risk"]
        weights = [0.25, 0.20, 0.15, 0.20, 0.10, 0.10]

        scores = []
        for dim in dim_names:
            val = features.get(dim, features.get(f"score_{dim}", 0.5))
            if isinstance(val, pd.Series):
                val = float(val.iloc[0]) if len(val) > 0 else 0.5
            elif isinstance(val, (int, float, np.number)):
                val = float(val)
            else:
                val = 0.5
            scores.append(val)

        avg_score = np.average(scores, weights=weights)

        # 概率映射
        if avg_score >= 0.65:
            prob_up = 0.50 + (avg_score - 0.65) * 1.5
            prob_down = 0.15
            prob_neutral = 1 - prob_up - prob_down
            confidence = 0.7
        elif avg_score <= 0.35:
            prob_up = 0.15
            prob_down = 0.50 + (0.35 - avg_score) * 1.5
            prob_neutral = 1 - prob_up - prob_down
            confidence = 0.7
        else:
            prob_up = 0.30
            prob_down = 0.30
            prob_neutral = 0.40
            confidence = 0.5

        # 归一化
        total = prob_up + prob_down + prob_neutral
        prob_up /= total
        prob_down /= total
        prob_neutral /= total

        expected_return = prob_up * 0.05 - prob_down * 0.03

        return PredictionResult(
            stock_code=stock_code,
            prob_up=round(prob_up, 3),
            prob_down=round(prob_down, 3),
            prob_neutral=round(prob_neutral, 3),
            expected_return=round(expected_return, 4),
            confidence=round(confidence, 2),
            model_version="rule-based",
        )

    def train(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        model_type: str = "lightgbm",
    ):
        """
        训练预测模型

        Args:
            X: 特征矩阵
            y: 标签（0=下跌，1=震荡，2=上涨）
            model_type: "lightgbm" / "xgboost"
        """
        # 注意：实际训练需要真实数据和 ML 库
        # 这里仅记录接口，实际模型需另行加载
        self._model_type = model_type
        self.save_model()

    def save_model(self, path: Optional[str] = None):
        """保存模型"""
        if path is None:
            path = str(self.model_dir / f"model_{self._model_type}.pkl")
        # 占位：实际保存 pickle.dump(self._model, open(path, 'wb'))

    def load_model(self, path: Optional[str] = None):
        """加载模型"""
        if path is None:
            path = str(self.model_dir / f"model_{self._model_type}.pkl")
        p = Path(path)
        if p.exists():
            self._model = pickle.load(open(path, "rb"))
            return True
        return False
