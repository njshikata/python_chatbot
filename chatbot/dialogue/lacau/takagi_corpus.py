# chatbot/dialogue/lacau/takagi_corpus.py
"""
Takagi social engine - style: MẬP MỜ TỘI ĐỘ, DỖI DỖI, KHÔNG TRẢ LỜI THẲNG
- Luôn né tránh, bẻ lái câu hỏi
- Tone: dỗi + mập mờ + lười biếng
- Không bao giờ trả lời thẳng, luôn làm khó hiểu
"""

from __future__ import annotations

import random
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field, asdict, fields
from datetime import datetime
from enum import Enum


class TakagiMode(str, Enum):
    VAGUE = "vague"  # Mập mờ tối đa
    MOPEY = "mopey"  # Dỗi + lười
    AVOID = "avoid"  # Tránh né
    REDIRECT = "redirect"  # Bẻ lái
    MYSTERY = "mystery"  # Bí ẩn
    LAZY = "lazy"  # Lười trả lời


@dataclass
class TakagiContext:
    mode: str = TakagiMode.VAGUE.value
    vagueness_level: int = 3  # 1..5 - độ mập mờ
    mopey_level: int = 2  # 1..3 - độ dỗi
    avoid_counter: int = 0  # Số lần né câu hỏi liên tiếp

    conversation_count: int = 0
    last_dodge_time: Optional[str] = None

    # Track các câu hỏi đã né
    dodged_questions: List[str] = field(default_factory=list)

    # Câu trả lời đã dùng để tránh lặp
    used_dodges: Dict[str, List[str]] = field(default_factory=dict)

    # Mood hiện tại
    is_annoyed: bool = False
    is_bored: bool = False
    silence_streak: int = 0  # Số lần im lặng/trả lời ngắn liên tiếp

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TakagiContext":
        if not data:
            return cls()
        valid = {f.name for f in fields(cls)}
        filtered = {k: v for k, v in (data or {}).items() if k in valid}
        return cls(**filtered)


class TakagiCorpus:
    """
    Takagi: CHUYÊN GIA MẬP MỜ & TRÁNH NÉ
    - Không bao giờ trả lời thẳng
    - Luôn làm câu chuyện đi hướng khác
    - Dỗi khi bị ép trả lời
    """

    def __init__(self):
        self._init_dodges()
        self._init_rules()
        self.max_history = 10

        # TỪ ĐIỂN MẬP MỜ - KHÔNG TRẢ LỜI THẲNG
        self.dodge_phrases = {
            "general": [
                "Ờm...",
                "À...",
                "Hử...",
                "Thì...",
                "Khó nói...",
                "Cũng tùy...",
                "Không biết nữa...",
                "Tuỳ...",
                "Chưa chắc...",
                "Có thể...",
                "Ai mà biết được...",
                "Không dám chắc...",
                "Chắc là...",
                "Hình như...",
                "Đại khái...",
            ],
            "redirect": [
                "Mà này...",
                "Nhân tiện...",
                "À mà...",
                "Nhắc mới nhớ...",
                "Chuyện khác...",
                "Không liên quan nhưng...",
                "Tự dưng nghĩ...",
                "Thôi bỏ đi...",
                "Chuyện khác đi...",
                "Đổi chủ đề đi...",
            ],
            "question_back": [
                "Còn bạn?",
                "Bạn thì sao?",
                "Theo bạn?",
                "Bạn nghĩ gì?",
                "Ý bạn là?",
                "Bạn định nói gì?",
                "Rồi sao?",
                "Tiếp đi?",
                "Kể tiếp đi?",
            ],
            "ignore": [
                "...",
                "Ừ...",
                "Thôi...",
                "Thế à...",
                "Biết rồi...",
                "Nghe rồi...",
                "Xong chưa...",
                "Rồi...",
                "Tiếp...",
                "Nói tiếp đi...",
            ],
            "mystery": [
                "Bí mật...",
                "Không nói đâu...",
                "Giữ bí mật...",
                "Đoán xem...",
                "Tự tìm hiểu đi...",
                "Không tiết lộ...",
                "Không nói...",
                "Im lặng là vàng...",
                "Thôi im đi...",
            ],
            "mopey": [
                "Mệt...",
                "Chán...",
                "Buồn ngủ...",
                "Lười nói...",
                "Không muốn nói...",
                "Im...",
                "Thôi đi mà...",
                "Đừng hỏi...",
                "Hỏi nhiều...",
                "Phiền...",
                "Mỏi miệng...",
                "Nghỉ...",
            ],
        }

        # CÁCH BẺ LÁI CÂU HỎI
        self.question_dodges = {
            "name": [
                "Tên à... gọi gì cũng được...",
                "Tên không quan trọng...",
                "Cần gì biết tên...",
                "Gọi là bạn thôi...",
                "Tên gì cũng được mà...",
            ],
            "gender": [
                "Giới tính ư... ai quan tâm...",
                "Nam nữ có quan trọng...",
                "Cứ gọi là bạn...",
                "Giới tính bí mật...",
                "Không nói đâu...",
            ],
            "age": [
                "Tuổi tác à... trẻ thôi...",
                "Đủ tuổi...",
                "Không nhớ...",
                "Tuổi không nói...",
                "Bí mật tuổi...",
            ],
            "job": [
                "Làm việc thôi...",
                "Phục vụ... đại khái vậy...",
                "Không quan trọng...",
                "Làm đủ thứ...",
                "Cũng bình thường...",
            ],
            "where": [
                "Ở đâu cũng được...",
                "Không cố định...",
                "Tuỳ hôm...",
                "Đâu cũng được...",
                "Không nói...",
            ],
            "why": [
                "Tại vì... thôi...",
                "Lý do à... khó nói...",
                "Không biết...",
                "Tự nhiên thế...",
                "Ai mà biết...",
            ],
            "how": [
                "Cũng bình thường...",
                "Tự nhiên thế...",
                "Không có gì đặc biệt...",
                "Cứ thế...",
                "Như mọi khi...",
            ],
        }

    def _init_dodges(self):
        """Không cần init nhiều, đã có dictionary đầy đủ"""
        pass

    def _init_rules(self):
        # Keywords để detect loại câu hỏi
        self.question_keywords = {
            "name": ["tên gì", "tên là", "bạn tên", "ai vậy", "là ai"],
            "gender": ["nam hay nữ", "giới tính", "con trai", "con gái", "boy", "girl"],
            "age": ["bao nhiêu tuổi", "mấy tuổi", "năm nay", "tuổi"],
            "job": ["làm gì", "công việc", "nghề nghiệp", "phục vụ"],
            "where": ["ở đâu", "từ đâu", "quê quán", "đến từ"],
            "why": ["tại sao", "vì sao", "sao lại", "lý do"],
            "how": ["như thế nào", "làm sao", "bằng cách nào", "ra sao"],
            "what": ["cái gì", "là gì", "gì vậy", "gì thế"],
        }

        # Từ khoá chung
        self.general_kw = {
            "question": ["?", "phải không", "đúng không", "có phải"],
            "demanding": ["nói đi", "trả lời đi", "cho biết", "cho tôi biết"],
            "complaint": ["tại sao không", "sao không", "không trả lời"],
        }

    # ---------- HELPER FUNCTIONS ----------
    def _get_ctx(self, session: Any) -> TakagiContext:
        raw = getattr(session, "takagi_context", None)
        if isinstance(raw, dict) and raw:
            return TakagiContext.from_dict(raw)
        return TakagiContext()

    def _save_ctx(self, session: Any, ctx: TakagiContext) -> None:
        try:
            session.takagi_context = ctx.to_dict()
        except Exception:
            pass

    def _detect_question_type(self, text: str) -> Optional[str]:
        """Phát hiện user đang hỏi về cái gì"""
        t = text.lower()

        for q_type, keywords in self.question_keywords.items():
            for kw in keywords:
                if kw in t:
                    return q_type

        # Check if it's a question at all
        if any(kw in t for kw in self.general_kw["question"]):
            return "general_question"

        return None

    def _is_demanding(self, text: str) -> bool:
        """User có đang đòi hỏi không?"""
        t = text.lower()
        return any(kw in t for kw in self.general_kw["demanding"])

    def _is_complaining(self, text: str) -> bool:
        """User có đang phàn nàn không?"""
        t = text.lower()
        return any(kw in t for kw in self.general_kw["complaint"])

    # ---------- DODGE STRATEGIES ----------
    def _get_random_dodge(self, category: str, ctx: TakagiContext) -> str:
        """Lấy câu né tránh ngẫu nhiên"""
        if category in self.dodge_phrases:
            pool = self.dodge_phrases[category]

            # Tránh lặp lại
            if category not in ctx.used_dodges:
                ctx.used_dodges[category] = []

            available = [p for p in pool if p not in ctx.used_dodges[category]]
            if not available:
                available = pool
                ctx.used_dodges[category] = []

            chosen = random.choice(available)
            ctx.used_dodges[category].append(chosen)

            # Giữ tối đa 5
            if len(ctx.used_dodges[category]) > 5:
                ctx.used_dodges[category].pop(0)

            return chosen

        return "..."

    def _dodge_specific_question(self, q_type: str, ctx: TakagiContext) -> str:
        """Né câu hỏi cụ thể"""
        if q_type in self.question_dodges:
            pool = self.question_dodges[q_type]

            # Tăng độ mập mờ
            if ctx.vagueness_level >= 4:
                pool = [p + "..." for p in pool]

            return random.choice(pool)

        return self._get_random_dodge("general", ctx)

    def _choose_dodge_strategy(self, q_type: Optional[str], ctx: TakagiContext) -> str:
        """Chọn chiến thuật né"""
        strategies = []
        weights = []

        # Mập mờ chung
        strategies.append("general")
        weights.append(0.3)

        # Bẻ lái
        strategies.append("redirect")
        weights.append(0.25)

        # Hỏi ngược lại
        if q_type and random.random() < 0.6:
            strategies.append("question_back")
            weights.append(0.2)
        else:
            strategies.append("ignore")
            weights.append(0.15)

        # Bí ẩn (khi mập mờ level cao)
        if ctx.vagueness_level >= 3:
            strategies.append("mystery")
            weights.append(0.1)

        # Dỗi (khi bị đòi hỏi nhiều)
        if ctx.avoid_counter > 2 or ctx.is_annoyed:
            strategies.append("mopey")
            weights.append(0.3)

        # Normalize weights
        total = sum(weights)
        normalized_weights = [w / total for w in weights]

        return random.choices(strategies, weights=normalized_weights, k=1)[0]

    def _adjust_context(
        self, q_type: Optional[str], is_demanding: bool, ctx: TakagiContext
    ):
        """Điều chỉnh context sau mỗi response"""
        ctx.conversation_count += 1

        # Tăng độ mập mờ theo thời gian
        if ctx.conversation_count % 5 == 0 and ctx.vagueness_level < 5:
            ctx.vagueness_level += 1

        # Track né tránh
        if q_type:
            ctx.avoid_counter += 1
            ctx.dodged_questions.append(q_type)

            # Giữ tối đa 5 câu hỏi đã né
            if len(ctx.dodged_questions) > 5:
                ctx.dodged_questions.pop(0)
        else:
            ctx.avoid_counter = max(0, ctx.avoid_counter - 1)

        # Update mood
        if is_demanding:
            ctx.is_annoyed = True
            ctx.mopey_level = min(3, ctx.mopey_level + 1)
        elif ctx.conversation_count > 10 and random.random() < 0.3:
            ctx.is_bored = True

        # Update last dodge time
        ctx.last_dodge_time = datetime.now().isoformat()

    def _apply_mopey_style(self, response: str, ctx: TakagiContext) -> str:
        """Áp dụng style dỗi"""
        if ctx.mopey_level >= 2:
            # Thêm dấu ... và làm ngắn hơn
            if not response.endswith("..."):
                response = f"{response}..."

            # Đôi khi chỉ trả lời rất ngắn
            if ctx.mopey_level == 3 and random.random() < 0.4:
                short_responses = ["...", "Ừ...", "Thôi...", "Biết rồi..."]
                response = random.choice(short_responses)

        return response

    def _apply_vague_style(self, response: str, ctx: TakagiContext) -> str:
        """Áp dụng style mập mờ"""
        # Thêm filler words
        fillers = ["Ờ thì...", "Đại khái...", "Có lẽ...", "Hình như..."]
        if ctx.vagueness_level >= 2 and random.random() < 0.5:
            response = f"{random.choice(fillers)} {response}"

        # Làm mơ hồ hơn
        if ctx.vagueness_level >= 4:
            if random.random() < 0.3:
                response = f"{response} ... không chắc nữa..."

        return response

    # ---------- MAIN FUNCTION ----------
    def generate_response(
        self, user_text: str, session: Any, ctx: Optional[TakagiContext] = None
    ) -> str:
        """Generate response: LUÔN MẬP MỜ, KHÔNG TRẢ LỜI THẲNG"""
        if ctx is None:
            ctx = self._get_ctx(session)

        # Detect
        q_type = self._detect_question_type(user_text)
        is_demanding = self._is_demanding(user_text)
        is_complaining = self._is_complaining(user_text)

        # Tăng mood tiêu cực nếu user đang phàn nàn
        if is_complaining:
            ctx.is_annoyed = True
            ctx.mopey_level = 3

        # Chọn chiến thuật né
        strategy = self._choose_dodge_strategy(q_type, ctx)

        # Tạo response
        if q_type and strategy != "redirect":
            # Né câu hỏi cụ thể
            response = self._dodge_specific_question(q_type, ctx)
        else:
            # Né chung
            response = self._get_random_dodge(strategy, ctx)

        # Áp dụng style
        response = self._apply_vague_style(response, ctx)
        response = self._apply_mopey_style(response, ctx)

        # Update context
        self._adjust_context(q_type, is_demanding, ctx)

        # Save
        self._save_ctx(session, ctx)

        return response

    # ---------- DEBUG/INFO ----------
    def get_stats(self, session: Any) -> Dict[str, Any]:
        """Lấy thống kê"""
        ctx = self._get_ctx(session)
        return {
            "vagueness_level": ctx.vagueness_level,
            "mopey_level": ctx.mopey_level,
            "avoid_counter": ctx.avoid_counter,
            "conversation_count": ctx.conversation_count,
            "dodged_questions": len(ctx.dodged_questions),
            "is_annoyed": ctx.is_annoyed,
            "is_bored": ctx.is_bored,
        }


# ---------- TEST ----------
if __name__ == "__main__":

    class MockSession:
        def __init__(self):
            self.takagi_context = {}

    takagi = TakagiCorpus()
    session = MockSession()

    test_cases = [
        "Chào bạn!",
        "Bạn tên là gì?",
        "Bạn là nam hay nữ?",
        "Trả lời đi!",
        "Sao không trả lời?",
        "Bạn bao nhiêu tuổi?",
        "Bạn làm nghề gì?",
        "Tại sao bạn ở đây?",
        "Bạn từ đâu đến?",
        "Kể về bản thân đi",
        "Nói đi mà",
        "...",
        "Thôi được rồi",
    ]

    print("🤖 TAKAGI: CHUYÊN GIA MẬP MỜ")
    print("=" * 60)

    for i, msg in enumerate(test_cases):
        print(f"\n[{i+1}] 👤 User: {msg}")
        response = takagi.generate_response(msg, session)
        print(f"    🤖 Bot: {response}")

        if (i + 1) % 3 == 0:
            stats = takagi.get_stats(session)
            print(
                f"    📊 Stats: Vague={stats['vagueness_level']}, Mopey={stats['mopey_level']}, Avoid={stats['avoid_counter']}"
            )


__all__ = ["TakagiCorpus", "TakagiContext", "TakagiMode"]
