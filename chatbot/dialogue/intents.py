# chatbot/dialogue/intents/intent_detector.py
from dataclasses import dataclass
from typing import Dict, List
import re

from chatbot.schema import IntentEnum


@dataclass
class NLUResult:
    intent: IntentEnum
    confidence: float
    entities: Dict
    is_angry: bool = False
    is_thankful: bool = False
    is_question: bool = False


class IntentDetector:
    """
    Rule-based NLU (khôn hơn):
    - Greeting: match whole-word cho hi/hey/chào để tránh 'hi' trong 'nhiêu'
    - Strong signals: PAYMENT/OPEN_HOURS/PRICE/ORDER win trước
    - Menu query thông minh: "tất cả món ăn vặt", "đồ uống", "món 30k", "món cay", ...
    - Entities: table_number / quantity / budget / category_query / price_filter / taste_tags / wants_list_all / item_query
    - ✅ NEW: ITEM_DETAIL / ITEM_IMAGE / ITEM_DETAIL_IMAGE
    """

    def __init__(self):
        # Greeting tách 2 nhóm để tránh substring bug
        self.greeting_phrases = {
            "xin chào",
            "chào bạn",
            "chào anh",
            "chào chị",
            "good morning",
            "good afternoon",
            "good evening",
            "chào buổi sáng",
            "chào buổi tối",
            "hello",
        }
        self.greeting_words = {"hi", "hey", "chào"}  # match whole word

        # ✅ MENU keywords: bỏ "có gì" để tránh ăn nhầm câu hỏi chi tiết món
        self.menu_keywords = {
            "menu",
            "thực đơn",
            "bán gì",
            "cho xem menu",
            "món gì",
            "danh sách",
            "liệt kê",
            "có những",
            "bao gồm",
            "toàn bộ",
            "full",
        }

        self.recommend_keywords = {
            "gợi ý",
            "tư vấn",
            "ăn gì",
            "uống gì",
            "đề xuất",
            "recommend",
        }
        self.price_keywords = {
            "giá",
            "bao nhiêu",
            "price",
            "đắt",
            "rẻ",
            "giá bao nhiêu",
        }
        self.order_keywords = {
            "gọi món",
            "đặt món",
            "order",
            "cho tôi",
            "tôi muốn",
            "lấy",
            "mua",
        }
        self.table_keywords = {
            "bàn",
            "table",
            "ngồi",
            "chỗ",
            "đặt bàn",
            "còn bàn không",
        }
        self.complaint_keywords = {
            "tệ",
            "bực",
            "ức",
            "lâu",
            "chậm",
            "khó chịu",
            "sai",
            "thiếu",
            "không đúng",
        }
        self.thanks_keywords = {
            "cảm ơn",
            "thanks",
            "thank you",
            "tốt lắm",
            "tuyệt vời",
            "hài lòng",
        }
        self.apology_keywords = {"xin lỗi", "sorry", "lỗi của tôi", "tôi xin lỗi"}
        self.payment_keywords = {
            "thanh toán",
            "tính tiền",
            "hóa đơn",
            "bill",
            "trả tiền",
        }
        self.open_hours_keywords = {
            "mở cửa",
            "đóng cửa",
            "mấy giờ",
            "giờ mở",
            "giờ đóng",
        }

        # ✅ NEW: hỏi chi tiết món / xin ảnh món
        self.item_detail_keywords = {
            "có gì",
            "gồm gì",
            "thành phần",
            "nguyên liệu",
            "mô tả",
            "chi tiết",
            "như nào",
            "ra sao",
        }
        self.item_image_keywords = {
            "ảnh",
            "hình",
            "photo",
            "image",
            "cho xem ảnh",
            "xem ảnh",
            "xem hình",
            "gửi ảnh",
        }

        # Angry markers: KHÔNG dựa vào '?' '!' đơn lẻ để tránh nhầm câu hỏi
        self.angry_markers = {"!!!", "🤬", "😠", "👿", "💢"}
        self.angry_words = {
            "bực",
            "tức",
            "giận",
            "không thể chấp nhận",
            "quá tệ",
            "tồi tệ",
            "phát điên",
        }

        self.question_words = {
            "ai",
            "gì",
            "nào",
            "đâu",
            "sao",
            "tại sao",
            "bao nhiêu",
            "khi nào",
        }

        # Stopwords để bóc keyword món tốt hơn
        self.stopwords = {
            "cho",
            "tôi",
            "mình",
            "bạn",
            "anh",
            "chị",
            "em",
            "ơi",
            "ạ",
            "với",
            "muốn",
            "lấy",
            "gọi",
            "đặt",
            "order",
            "giá",
            "bao",
            "nhiêu",
            "tiền",
            "phần",
            "tô",
            "ly",
            "cốc",
            "chai",
            "lon",
            "đĩa",
            "bát",
            "suất",
            "cái",
            "xem",
            "menu",
            "thực",
            "đơn",
            "có",
            "không",
            "nào",
            "giúp",
            "tất",
            "cả",
            "liệt",
            "kê",
            "full",
            "toàn",
            "bộ",
            "món",
            "ảnh",
            "hình",
            "photo",
            "image",
            "chi",
            "tiết",
            "mô",
            "tả",
        }

    def _is_greeting(self, t: str) -> bool:
        if any(p in t for p in self.greeting_phrases):
            return True
        for w in self.greeting_words:
            if re.search(rf"\b{re.escape(w)}\b", t):
                return True
        return False

    def detect(self, text: str) -> NLUResult:
        t = (text or "").lower().strip()

        is_angry = self._is_angry(t)
        is_thankful = self._is_thankful(t)
        is_question = self._is_question(t)

        entities = self._extract_entities(t)
        intent = self._classify_intent(t, is_angry, is_thankful, entities)
        confidence = self._confidence(intent)

        return NLUResult(
            intent=intent,
            confidence=confidence,
            entities=entities,
            is_angry=is_angry,
            is_thankful=is_thankful,
            is_question=is_question,
        )

    def _is_angry(self, t: str) -> bool:
        if any(m in t for m in self.angry_markers):
            return True
        if any(w in t for w in self.angry_words):
            return True
        # chỉ coi là angry khi có dấu "!!" hoặc "???" (mức độ cao)
        if "!!" in t or "???" in t:
            return True
        return False

    def _is_thankful(self, t: str) -> bool:
        return any(k in t for k in self.thanks_keywords) or "❤️" in t or "👍" in t

    def _is_question(self, t: str) -> bool:
        if t.endswith("?"):
            return True
        words = t.split()
        if any(w in self.question_words for w in words):
            return True
        if re.search(r"(có|được|phải).*(không)\b", t):
            return True
        return False

    def _extract_entities(self, t: str) -> Dict:
        entities = {
            "table_number": None,
            "budget": None,
            "quantity": None,
            "item_query": None,
            "category_query": None,  # "ăn vặt" / "đồ uống" / "bún" / "cơm"
            "price_filter": None,  # {"op": "eq|lte|gte|between", "value": int, "value2": int?}
            "taste_tags": [],  # ["cay","ngọt",...]
            "wants_list_all": False,  # True nếu câu dạng "tất cả/liệt kê/full..."
        }

        # table: "bàn 5", "bàn số 12"
        m = re.search(r"\bbàn\s*(số\s*)?(\d{1,3})\b", t)
        if m:
            entities["table_number"] = int(m.group(2))

        # quantity: "2 phần", "1 tô", "3 ly"
        mq = re.search(r"\b(\d{1,2})\s*(phần|tô|ly|cốc|chai|lon|đĩa|bát|suất|cái)\b", t)
        if mq:
            entities["quantity"] = int(mq.group(1))

        # budget: "dưới 50k", "tầm 30", "khoảng 100k"
        mb = re.search(
            r"\b(dưới|trên|tầm|khoảng)\s*(\d{1,4})\s*(k|ngàn|nghìn|đ|đồng|vnd)?\b", t
        )
        if mb:
            typ = {"dưới": "under", "trên": "over", "tầm": "exact", "khoảng": "approx"}[
                mb.group(1)
            ]
            amt = int(mb.group(2))
            unit = mb.group(3) or ""
            if unit in {"k", "ngàn", "nghìn"} or (unit == "" and amt < 1000):
                amt *= 1000
            entities["budget"] = {"amount": amt, "type": typ}

        # wants_list_all
        list_markers = {
            "tất cả",
            "liệt kê",
            "kể",
            "full",
            "có những",
            "bao gồm",
            "toàn bộ",
            "danh sách",
        }
        entities["wants_list_all"] = any(mk in t for mk in list_markers)

        # category_query
        # ✅ chỉ set category khi user có ý hỏi theo NHÓM / DANH SÁCH
        is_category_request = any(
            x in t
            for x in [
                "nhóm",
                "danh sách",
                "menu",
                "thực đơn",
                "có những",
                "liệt kê",
                "tất cả",
                "full",
                "toàn bộ",
            ]
        )

        if any(x in t for x in ["ăn vặt", "snack"]):
            entities["category_query"] = "ăn vặt"
        elif (
            any(x in t for x in ["đồ uống", "nước uống", "thức uống"])
            and is_category_request
        ):
            entities["category_query"] = "đồ uống"
        elif "bún" in t and is_category_request:
            entities["category_query"] = "bún"
        elif "cơm" in t and is_category_request:
            entities["category_query"] = "cơm"

        # taste_tags (dựa vào text/desc)
        taste_map = {
            "cay": ["cay", "cay nhẹ", "cay vừa"],
            "ngọt": ["ngọt", "ngọt dịu"],
            "chua": ["chua"],
            "mặn": ["mặn", "mặn ngọt"],
            "đậm đà": ["đậm đà", "đậm"],
            "thanh": ["thanh", "nhẹ"],
            "giòn": ["giòn"],
        }
        taste_tags: List[str] = []
        for tag, keys in taste_map.items():
            if any(k in t for k in keys):
                taste_tags.append(tag)
        entities["taste_tags"] = list(dict.fromkeys(taste_tags))  # unique giữ thứ tự

        # price_filter: "từ 20k đến 40k" / "dưới 30k" / "trên 50k" / "món 30k"
        m_between = re.search(
            r"(từ|khoảng)\s*(\d{1,4})\s*(k|nghìn|ngàn)?\s*(đến|-)\s*(\d{1,4})\s*(k|nghìn|ngàn)?",
            t,
        )
        if m_between:
            a = int(m_between.group(2))
            b = int(m_between.group(5))
            a *= (
                1000
                if (m_between.group(3) in {"k", "nghìn", "ngàn"} or a < 1000)
                else 1
            )
            b *= (
                1000
                if (m_between.group(6) in {"k", "nghìn", "ngàn"} or b < 1000)
                else 1
            )
            entities["price_filter"] = {
                "op": "between",
                "value": min(a, b),
                "value2": max(a, b),
            }
        else:
            m_cmp = re.search(r"(dưới|<=|≤|trên|>=|≥)\s*(\d{1,4})\s*(k|nghìn|ngàn)?", t)
            if m_cmp:
                op_word = m_cmp.group(1)
                v = int(m_cmp.group(2))
                v *= (
                    1000
                    if (m_cmp.group(3) in {"k", "nghìn", "ngàn"} or v < 1000)
                    else 1
                )
                op = "lte" if op_word in {"dưới", "<=", "≤"} else "gte"
                entities["price_filter"] = {"op": op, "value": v}
            else:
                # "tất cả món 30k", "món 20k"
                m_eq = re.search(r"\b(\d{1,4})\s*(k|nghìn|ngàn)\b", t)
                if m_eq:
                    v = int(m_eq.group(1)) * 1000
                    entities["price_filter"] = {"op": "eq", "value": v}

        # item_query: lấy keywords còn lại để search món
        tokens = re.findall(r"[a-zA-ZÀ-ỹ0-9]+", t)
        kept = [w for w in tokens if w not in self.stopwords and not w.isdigit()]
        if kept:
            entities["item_query"] = " ".join(kept[:6])

        return entities

    def _classify_intent(
        self, t: str, is_angry: bool, is_thankful: bool, entities: Dict
    ) -> IntentEnum:
        if is_angry:
            return IntentEnum.COMPLAINT
        if is_thankful:
            return IntentEnum.THANKS

        # Strong signals win first
        if any(k in t for k in self.payment_keywords):
            return IntentEnum.PAYMENT
        if any(k in t for k in self.open_hours_keywords):
            return IntentEnum.OPEN_HOURS

        # ✅ ITEM DETAIL / IMAGE ưu tiên hơn MENU
        has_item = bool((entities.get("item_query") or "").strip())
        wants_image = any(k in t for k in self.item_image_keywords)
        wants_detail = any(k in t for k in self.item_detail_keywords)

        if has_item and wants_image and wants_detail:
            return IntentEnum.ITEM_DETAIL_IMAGE
        if has_item and wants_image:
            return IntentEnum.ITEM_IMAGE
        if has_item and wants_detail:
            return IntentEnum.ITEM_DETAIL

        # PRICE ưu tiên cao (hỏi giá 1 món)
        if any(k in t for k in self.price_keywords):
            return IntentEnum.PRICE

        # ORDER
        if any(k in t for k in self.order_keywords):
            return IntentEnum.ORDER
        if entities.get("quantity") and entities.get("item_query"):
            return IntentEnum.ORDER

        # ✅ Menu query thông minh (lọc list)
        if (
            entities.get("wants_list_all")
            or entities.get("category_query")
            or entities.get("price_filter")
            or (entities.get("taste_tags") and ("món" in t or "đồ" in t))
        ):
            return IntentEnum.MENU

        # Greeting chỉ bắt khi câu ngắn
        if self._is_greeting(t) and len(t.split()) <= 5:
            return IntentEnum.GREETING

        if any(k in t for k in self.recommend_keywords):
            return IntentEnum.RECOMMEND
        if any(k in t for k in self.menu_keywords):
            return IntentEnum.MENU
        if any(k in t for k in self.table_keywords):
            return IntentEnum.TABLE
        if any(k in t for k in self.apology_keywords):
            return IntentEnum.APOLOGY
        if any(k in t for k in self.complaint_keywords):
            return IntentEnum.COMPLAINT
        if any(k in t for k in self.thanks_keywords):
            return IntentEnum.THANKS

        return IntentEnum.CHITCHAT if len(t.split()) >= 2 else IntentEnum.UNKNOWN

    def _confidence(self, intent: IntentEnum) -> float:
        base = {
            IntentEnum.GREETING: 0.9,
            IntentEnum.THANKS: 0.85,
            IntentEnum.APOLOGY: 0.8,
            IntentEnum.COMPLAINT: 0.9,
            IntentEnum.ORDER: 0.78,
            IntentEnum.PRICE: 0.75,
            IntentEnum.RECOMMEND: 0.72,
            IntentEnum.MENU: 0.72,
            IntentEnum.TABLE: 0.6,
            IntentEnum.PAYMENT: 0.75,
            IntentEnum.OPEN_HOURS: 0.8,
            # ✅ NEW intents
            IntentEnum.ITEM_DETAIL: 0.86,
            IntentEnum.ITEM_IMAGE: 0.86,
            IntentEnum.ITEM_DETAIL_IMAGE: 0.88,
            IntentEnum.CHITCHAT: 0.4,
            IntentEnum.UNKNOWN: 0.2,
        }
        return min(0.95, base.get(intent, 0.5))


# ✅ IMPORTANT: export singleton
intent_detector = IntentDetector()

__all__ = ["NLUResult", "IntentDetector", "intent_detector"]
