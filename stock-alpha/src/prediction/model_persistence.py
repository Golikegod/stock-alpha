"""
模型持久化模块
保存/加载预测模型，支持版本管理
"""

import pickle
import json
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Optional, List


class ModelPersistence:
    """模型持久化管理"""

    def __init__(self, model_dir: str = "./models"):
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        self.registry_path = self.model_dir / "model_registry.json"
        self._init_registry()

    def _init_registry(self):
        """初始化模型注册表"""
        if not self.registry_path.exists():
            self._save_registry({})

    def _load_registry(self) -> dict:
        """加载注册表"""
        if self.registry_path.exists():
            return json.loads(self.registry_path.read_text(encoding="utf-8"))
        return {}

    def _save_registry(self, registry: dict):
        """保存注册表"""
        self.registry_path.write_text(
            json.dumps(registry, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

    def save_model(
        self,
        model: object,
        model_name: str,
        model_type: str,  # "lightgbm" / "xgboost" / "rule"
        metrics: dict,
        feature_names: List[str],
    ) -> str:
        """
        保存模型及元信息

        Returns:
            模型版本号 (e.g. "v001_20260417")
        """
        registry = self._load_registry()

        # 生成版本号
        date_str = datetime.now().strftime("%Y%m%d")
        version_count = len([k for k in registry if k.startswith(f"{model_name}_v")]) + 1
        version = f"v{version_count:03d}_{date_str}"

        model_path = self.model_dir / f"{model_name}_{version}.pkl"

        # 保存模型
        pickle.dump(model, open(model_path, "wb"))

        # 更新注册表
        registry[f"{model_name}_{version}"] = {
            "model_name": model_name,
            "version": version,
            "model_type": model_type,
            "model_path": str(model_path),
            "saved_at": datetime.now().isoformat(),
            "metrics": metrics,
            "feature_names": feature_names,
        }
        self._save_registry(registry)

        return version

    def load_model(self, model_name: str, version: Optional[str] = None) -> object:
        """
        加载模型

        Args:
            model_name: 模型名
            version: 版本号，默认加载最新

        Returns:
            模型对象
        """
        registry = self._load_registry()

        if version:
            key = f"{model_name}_{version}"
        else:
            # 找最新版本
            candidates = {k: v for k, v in registry.items() if k.startswith(f"{model_name}_v")}
            if not candidates:
                raise FileNotFoundError(f"模型 {model_name} 不存在")
            latest_key = sorted(candidates.keys())[-1]
            key = latest_key

        entry = registry.get(key)
        if not entry:
            raise FileNotFoundError(f"模型 {key} 不存在")

        return pickle.load(open(entry["model_path"], "rb"))

    def list_versions(self, model_name: str) -> List[dict]:
        """列出所有版本"""
        registry = self._load_registry()
        versions = []
        for k, v in registry.items():
            if k.startswith(f"{model_name}_v"):
                versions.append({
                    "version": v["version"],
                    "saved_at": v["saved_at"],
                    "metrics": v.get("metrics", {}),
                })
        return sorted(versions, key=lambda x: x["saved_at"], reverse=True)

    def get_latest(self, model_name: str) -> Optional[dict]:
        """获取最新版本信息"""
        versions = self.list_versions(model_name)
        return versions[0] if versions else None
