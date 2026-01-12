# chatbot/dialogue/lacau/affection_level_policy.py
from typing import Dict
from chatbot.schema import SessionState


class AffectionLevelPolicy:
    """
    TRAINED:
    - tăng level theo mức độ thân thiện / flirty
    - giảm level khi user khó chịu
    - lưu bằng session.__dict__ (pydantic-safe)
    """

    def apply(self, result: Dict, user_text: str, session: SessionState) -> Dict:
        t = (user_text or "").lower()

        mild_up = [
            "dễ thương", "cute", "nice", "ok đó", "tốt quá", "chu đáo", "tư vấn hay", "vui ghê",
            "thương", "ấm áp", "ngầu", "xịn"
        ]
        strong_up = [
            "yêu", "iu", "crush", "mê", "thích bạn", "cưng", "đáng yêu quá", "xinh quá",
            "nhớ bạn", "muốn ôm", "muốn ở cạnh"
        ]
        down = [
            "tệ", "bực", "lâu", "chậm", "khó chịu", "tức", "cọc", "phàn nàn",
            "sai", "thiếu", "không đúng", "chán", "mệt", "cút", "im đi"
        ]

        level = int(getattr(session, "affection_level", 0) or 0)

        if any(w in t for w in down):
            level = max(level - 1, 0)
        else:
            if any(w in t for w in strong_up):
                level = min(level + 2, 3)  # cho phép lên 3 (vì Takagi corpus dùng 0..3)
            elif any(w in t for w in mild_up):
                level = min(level + 1, 3)

        session.__dict__["affection_level"] = level
        return result


__all__ = ["AffectionLevelPolicy"]
