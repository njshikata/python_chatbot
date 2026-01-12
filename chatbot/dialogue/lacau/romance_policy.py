# chatbot/dialogue/lacau/takagi_friend_policy.py
"""
Policy tích hợp Takagi vào hệ thống
"""

import random
from typing import Dict
from chatbot.schema import SessionState, IntentEnum
from .takagi_corpus import TakagiCorpus, TakagiContext


class TakagiFriendPolicy:
    """
    Chính sách bạn bè với phong cách Takagi
    Thay thế RomancePolicy cũ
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
        
        # Chặn các intent nghiệp vụ
        if intent in {IntentEnum.ORDER, IntentEnum.PAYMENT, IntentEnum.COMPLAINT, IntentEnum.CANCEL}:
            return result
            
        # Kiểm tra nếu user đang tức giận
        angry_keywords = ["tệ", "bực", "tức", "giận", "ghét", "điên", "!!", "???", "vl"]
        user_lower = user_text.lower()
        if any(keyword in user_lower for keyword in angry_keywords):
            # Takagi sẽ dịu dàng khi người khác tức giận
            calming_responses = [
                "Bình tĩnh nào~ Mình ở đây với bạn mà~ 😊",
                "Thở sâu đi~ Rồi mọi chuyện sẽ ổn thôi~",
                "Đừng giận mà~ Mình không có ý xấu đâu~",
                "Nào nào~ Bình tĩnh lại đi bạn~"
            ]
            result["reply"] = reply + " " + random.choice(calming_responses)
            return result
        
        # Lấy hoặc tạo Takagi context
        if not hasattr(session, 'takagi_context'):
            session.takagi_context = TakagiContext()
            
        ctx = session.takagi_context
        
        # Tạo response phong cách Takagi
        try:
            # Suy luận context từ user_text
            ctx = self.corpus.infer_context(user_text, session)
            
            # Chỉ áp dụng Takagi style 70% thời gian, tránh quá nhiều
            if random.random() < 0.7:
                takagi_response = self.corpus.generate_response(user_text, session, ctx)
                
                # Kết hợp với reply gốc (nếu có)
                if reply and len(reply) > 10:
                    # 50% thêm ở đầu, 50% thêm ở cuối
                    if random.random() < 0.5:
                        final_reply = f"{takagi_response} {reply}"
                    else:
                        final_reply = f"{reply} {takagi_response}"
                else:
                    final_reply = takagi_response
                    
                result["reply"] = final_reply
                
                # Cập nhật session
                session.takagi_context = ctx
                
        except Exception as e:
            # Nếu có lỗi, giữ nguyên reply
            print(f"TakagiFriendPolicy error: {e}")
            
        return result
        
    def enable(self):
        """Bật policy"""
        self.enabled = True
        
    def disable(self):
        """Tắt policy"""
        self.enabled = False