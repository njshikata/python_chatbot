# chatbot/dialogue/lacau/takagi_friend_policy.py
"""
Policy tích hợp Takagi vào hệ thống
- Mục tiêu bản sửa:
  ✅ Fix lỗi ctx dict (không truyền ctx dict vào generate_response)
  ✅ Bỏ vibe "tâm sự/caring" kiểu sến, chuyển genz/mập mờ/ nghi ngờ nhẹ
  ✅ Không chen Takagi vào nghiệp vụ (MENU/RECOMMEND/PRICE/ITEM_DETAIL/ORDER/...)
"""

import random
from typing import Dict

from chatbot.schema import SessionState, ExtendedSessionState
from .takagi_corpus import TakagiCorpus


class TakagiFriendPolicy:
    """
    Chính sách bạn bè với phong cách Takagi
    Lưu ý: Chỉ hoạt động với ExtendedSessionState
    """

    def __init__(self):
        self.corpus = TakagiCorpus()
        self.enabled = True

    def apply(self, result: Dict, user_text: str, session: SessionState) -> Dict:
        """
        Áp dụng phong cách Takagi vào response
        """
        if not self.enabled:
            return result

        reply = (result.get("reply") or "").strip()
        intent = result.get("intent")

        # -------------------------------------------------
        # Chuẩn hoá tên intent
        # -------------------------------------------------
        if hasattr(intent, "name"):  # Enum
            intent_name = intent.name
        elif isinstance(intent, str):  # String
            intent_name = intent.split(".")[-1].upper()
        else:
            intent_name = str(intent).upper()

        # -------------------------------------------------
        # Chặn các intent nghiệp vụ (KHÔNG Takagi chen vào)
        # -------------------------------------------------
        blocked_intents = {
            "ORDER",
            "PAYMENT",
            "COMPLAINT",
            "CANCEL",
            "CANCEL_ORDER",
            "MENU",
            "PRICE",
            "RECOMMEND",
            "TABLE",
            "OPEN_HOURS",
            "ITEM_DETAIL",
            "ITEM_IMAGE",
            "ITEM_DETAIL_IMAGE",
        }
        if intent_name in blocked_intents:
            return result

        # -------------------------------------------------
        # Nếu không phải ExtendedSessionState -> bỏ qua
        # -------------------------------------------------
        if not isinstance(session, ExtendedSessionState):
            return result

        # -------------------------------------------------
        # Nếu user đang tức/khó chịu -> genz calm (nhẹ, không sến)
        # -------------------------------------------------
        angry_keywords = [
            "tệ",
            "bực",
            "tức",
            "giận",
            "ghét",
            "điên",
            "!!",
            "???",
            "vl",
            "ức",
        ]
        user_lower = (user_text or "").lower()

        if any(k in user_lower for k in angry_keywords):
            calming = [
                "Ok ok. Chill. 😌",
                "Ừ. Bình tĩnh. Nói 1 câu rõ thôi.",
                "Được. Mình nghe đây, không cãi.",
                "Ok. Bạn nói tiếp đi.",
            ]
            # không chèn thêm nếu reply đã là nghiệp vụ dài
            result["reply"] = (
                (reply + " " + random.choice(calming)).strip()
                if reply
                else random.choice(calming)
            )
            return result

        # -------------------------------------------------
        # Sinh response phong cách Takagi (mập mờ/ nghi ngờ)
        # - Chỉ chèn tỉ lệ thấp để không bị lố
        # - Không truyền ctx dict vào generate_response nữa
        # -------------------------------------------------
        try:
            # chèn nhẹ 35% thôi (đỡ spam)
            if random.random() < 0.35:
                takagi_reply = self.corpus.generate_response(user_text, session)

                # Nếu reply đang có nội dung -> ghép kiểu mập mờ
                if reply:
                    # 50-50 chèn trước hoặc sau
                    if random.random() < 0.5:
                        final_reply = f"{takagi_reply}\n{reply}"
                    else:
                        final_reply = f"{reply}\n{takagi_reply}"
                else:
                    final_reply = takagi_reply

                result["reply"] = final_reply

        except Exception as e:
            print(f"TakagiFriendPolicy error: {e}")
            import traceback

            traceback.print_exc()

        return result

    def enable(self):
        """Bật policy"""
        self.enabled = True

    def disable(self):
        """Tắt policy"""
        self.enabled = False
