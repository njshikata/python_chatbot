# chatbot/dialogue/lacau/takagi_memory_policy.py
from typing import Dict
import re
from chatbot.schema import SessionState


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


class TakagiMemoryPolicy:
    """
    Nhớ nhẹ để nói chuyện giống người hơn:
    - nickname (nếu user tự xưng hoặc bảo gọi)
    - last_topic, last_mood
    - cooldown cho teasing
    """

    def apply(self, result: Dict, user_text: str, session: SessionState) -> Dict:
        t = _norm(user_text)

        # 1) nickname
        # ví dụ: "gọi t là Khải", "gọi mình là Huy", "tên t là ..."
        m = re.search(r"(gọi|kêu)\s+(t|mình)\s+(là)\s+([a-zA-ZÀ-ỹ0-9_]{2,20})", t)
        if not m:
            m = re.search(r"(tên)\s+(t|mình)\s+(là)\s+([a-zA-ZÀ-ỹ0-9_]{2,20})", t)
        if m:
            nick = m.group(len(m.groups()))
            session.__dict__["nickname"] = nick.capitalize()

        # 2) cooldown counters (nếu chưa có)
        if "takagi_cd" not in session.__dict__:
            session.__dict__["takagi_cd"] = 0

        return result
