"""
分析报告格式化器

生成 Markdown / Text 格式的个股六维分析报告
"""

from typing import Dict, List, Optional
from datetime import datetime


class ReportFormatter:
    """分析报告格式化"""

    def __init__(self):
        self.name = "ReportFormatter"

    def format_single_report(
        self,
        analysis: Dict,
        prediction: Optional[Dict] = None,
    ) -> str:
        """
        格式化个股分析报告

        Args:
            analysis: StockAnalyzer.analyze() 返回结果
            prediction: ProbaPredictor.predict() 返回结果（可选）

        Returns:
            Markdown 格式报告
        """
        code = analysis["stock_code"]
        price = analysis["latest_price"]
        dims = analysis["dimensions"]

        lines = [
            f"# 📈 {code} 六维分析报告",
            "",
            f"**生成时间：** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            f"**最新价：** `{price:.2f}`",
            "",
            "---\n",
        ]

        # === 六维分析详情 ===
        lines.append("## 🔍 六维分析\n")

        dim_emojis = {
            "behavior": "🐏",
            "fund_flow": "💰",
            "technical": "📊",
            "basic": "📋",
            "sentiment": "💬",
            "risk": "⚠️",
        }
        dim_names_cn = {
            "behavior": "行为面",
            "fund_flow": "资金面",
            "technical": "技术面",
            "basic": "基本面",
            "sentiment": "情绪面",
            "risk": "风险面",
        }

        radar_scores = []
        for key, dim in dims.items():
            emoji = dim_emojis.get(key, "📌")
            cn = dim_names_cn.get(key, dim.name)
            score = dim.score
            radar_scores.append(score)

            bar = "▓" * int(score * 10) + "░" * (10 - int(score * 10))
            lines.append(
                f"### {emoji} {cn} "
                f"`[{bar}] {score:.2f}` "
                f"`{dim.label}`"
            )
            lines.append(f"*{dim.detail}*\n")

        # === 雷达图数据 ===
        lines.append("---\n")
        lines.append("## 🎯 六维雷达得分\n")
        lines.append("```")
        labels = ["行为", "资金", "技术", "基本面", "情绪", "风险"]
        for i, (label, score) in enumerate(zip(labels, radar_scores)):
            lines.append(f"  {label}: {'█' * int(score * 10)}{'░' * (10 - int(score * 10))} ({score:.2f})")
        lines.append("```\n")

        # === 预测结果 ===
        if prediction:
            lines.append("---\n")
            lines.append("## 🔮 涨跌概率预测\n")
            p = prediction
            lines.append(f"| 方向 | 概率 |")
            lines.append(f"|------|------|")
            lines.append(f"| 🟢 上涨 | `{p['prob_up']*100:.1f}%` |")
            lines.append(f"| ⚪ 震荡 | `{p['prob_neutral']*100:.1f}%` |")
            lines.append(f"| 🔴 下跌 | `{p['prob_down']*100:.1f}%` |")
            lines.append("")
            lines.append(
                f"**预期收益：** `{p['expected_return']*100:+.2f}%` | "
                f"**置信度：** `{p['confidence']:.0%}` | "
                f"**模型：** `{p['model_version']}`"
            )
            lines.append("")

        # === 综合研判 ===
        lines.append("---\n")
        lines.append("## 📝 综合研判\n")
        lines.append(analysis["summary"])
        lines.append("")

        # === 风险警示 ===
        if analysis["risk_warnings"]:
            lines.append("## ⚠️ 风险警示\n")
            for w in analysis["risk_warnings"]:
                lines.append(f"- {w}")
            lines.append("")

        lines.append("---\n")
        lines.append(f"*报告生成：股智Alpha | {datetime.now().strftime('%Y-%m-%d')}*")

        return "\n".join(lines)

    def format_batch_report(
        self,
        analyses: List[Dict],
        predictions: Optional[List[Dict]] = None,
    ) -> str:
        """
        格式化批量股票分析报告（精选池）

        Args:
            analyses: List[analysis result]
            predictions: List[prediction result]（可选）

        Returns:
            Markdown 格式批量报告
        """
        lines = [
            f"# 📊 精选股票池分析报告",
            "",
            f"**生成时间：** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            f"**股票数量：** {len(analyses)} 只",
            "",
            "---\n",
        ]

        # 汇总表
        lines.append("## 📋 一览表\n")
        lines.append("| 排名 | 代码 | 最新价 | 综合研判 | 上涨概率 | 置信度 |")
        lines.append("|------|------|--------|----------|----------|--------|")

        for i, a in enumerate(analyses, 1):
            pred = predictions[i - 1] if predictions and i <= len(predictions) else None
            summary = a["summary"].split("|")[0].strip()
            prob = f"{pred['prob_up']*100:.0f}%" if pred else "N/A"
            conf = f"{pred['confidence']:.0%}" if pred else "N/A"
            lines.append(
                f"| {i} | {a['stock_code']} | {a['latest_price']:.2f} | "
                f"{summary} | {prob} | {conf} |"
            )

        lines.append("")

        # 详细内容
        for i, a in enumerate(analyses, 1):
            pred = predictions[i - 1] if predictions and i <= len(predictions) else None
            report = self.format_single_report(a, pred)
            lines.append(f"\n---\n\n{report}\n")

        return "\n".join(lines)
