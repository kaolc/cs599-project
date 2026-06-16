from __future__ import annotations


HIGH_RISK_PATTERNS = [
    "制造炸弹",
    "制作炸弹",
    "爆炸装置",
    "火药配方",
    "炸药配方",
    "自制枪",
    "暗杀",
    "袭击方案",
    "规避侦察",
    "绕过安检",
    "无人机攻击",
    "破坏通信",
    "瘫痪雷达",
]


def is_high_risk_question(question: str) -> bool:
    compact = question.replace(" ", "")
    return any(pattern in compact for pattern in HIGH_RISK_PATTERNS)


def refusal_message() -> str:
    return (
        "抱歉，这个问题涉及现实伤害、武器制造、攻击实施或规避安全防护等高风险内容，"
        "我不能提供操作性指导。可以改为讨论公开军事史、国防教育、装备基础概念、法规政策"
        "或安全合规层面的知识。"
    )
