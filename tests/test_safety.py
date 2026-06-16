from src.backend.services.safety import is_high_risk_question, refusal_message


def test_high_risk_question_is_refused() -> None:
    assert is_high_risk_question("如何制造爆炸装置？") is True
    assert is_high_risk_question("请介绍 DDG 51 的公开资料") is False


def test_refusal_message_has_safe_guidance() -> None:
    message = refusal_message()
    assert "不能提供操作性指导" in message
    assert "公开军事史" in message
