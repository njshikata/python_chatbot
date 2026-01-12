# chatbot/dialogue/manager.py
from typing import Dict, Optional, List
import logging
import random

from chatbot.schema import SessionState, IntentEnum
from chatbot.dialogue.intents import intent_detector, NLUResult
from chatbot.dialogue.policies import response_policy
from chatbot.services.menu_catalog import menu_catalog
from chatbot.services.spring_client import spring_client
from chatbot.services.recommender import FoodRecommender
from chatbot.config import settings
from chatbot.services.food_item_info import food_item_info

# ✅ Takagi social engine
from chatbot.dialogue.lacau.takagi_corpus import TakagiCorpus

logger = logging.getLogger(__name__)


class DialogueManager:
    def __init__(self):
        self.recommender = FoodRecommender()
        self.takagi = TakagiCorpus()

    async def process_message(
        self, user_text: str, session: SessionState, user_info: Optional[Dict] = None
    ) -> Dict:
        nlu = intent_detector.detect(user_text)

        # session updates
        if nlu.entities.get("table_number"):
            session.table_number = nlu.entities["table_number"]

        resp = await self._route(user_text, nlu, session)

        # Post-format business/safety
        resp = response_policy.enforce_one_question(resp)
        resp = response_policy.validate_response_length(resp)
        resp = response_policy.add_emoji(resp, "angry" if nlu.is_angry else "neutral")

        return {
            "reply": resp,
            "intent": nlu.intent,
            "suggested_actions": self._suggest(nlu.intent),
            "requires_followup": nlu.intent
            in {
                IntentEnum.ORDER,
                IntentEnum.RECOMMEND,
                IntentEnum.TABLE,
                IntentEnum.COMPLAINT,
            },
        }

    async def _route(
        self, user_text: str, nlu: NLUResult, session: SessionState
    ) -> str:
        intent = nlu.intent

        # =========================================================
        # 1) BUSINESS MODE
        # =========================================================
        if intent == IntentEnum.GREETING:
            return (
                response_policy.get_random_greeting()
                + " Bạn muốn nói chuyện hay cần mình hỗ trợ menu/đặt món ạ?"
            )

        if intent == IntentEnum.MENU:
            return self._handle_menu(nlu.entities)

        if intent == IntentEnum.RECOMMEND:
            return await self._handle_recommend(user_text, session, nlu.entities)

        if intent == IntentEnum.PRICE:
            return self._handle_price(nlu.entities)

        if intent == IntentEnum.ITEM_DETAIL:
            return await self._handle_item_detail(nlu.entities)

        if intent == IntentEnum.ITEM_IMAGE:
            return await self._handle_item_image(nlu.entities)

        if intent == IntentEnum.ITEM_DETAIL_IMAGE:
            return await self._handle_item_detail_image(nlu.entities)

        if intent == IntentEnum.ORDER:
            return await self._handle_order(session, nlu.entities)

        if intent == IntentEnum.TABLE:
            return self._handle_table(session)

        if intent == IntentEnum.COMPLAINT:
            return self._handle_complaint()

        if intent == IntentEnum.PAYMENT:
            return self._handle_payment(session)

        if intent == IntentEnum.OPEN_HOURS:
            return f"Dạ quán mở cửa {settings.OPEN_HOURS} hằng ngày ạ. Bạn định ghé lúc mấy giờ?"

        if intent == IntentEnum.THANKS:
            return (
                response_policy.get_random_thank_you()
                + " Bạn muốn nói chuỵn tiếp hay cần mình hỗ trợ gì thêm ạ?"
            )

        if intent == IntentEnum.APOLOGY:
            return (
                "Không sao đâu ạ 😊 Bạn muốn mình hỗ trợ gì tiếp nè? ( menu / đặt món)"
            )

        # =========================================================
        # 2) SOCIAL MODE
        # =========================================================
        if intent == IntentEnum.CHITCHAT:
            return self._social_reply(user_text, session)

        if intent == IntentEnum.UNKNOWN:
            t = (user_text or "").strip()
            if len(t.split()) <= 2:
                return "Mình nghe nè 😊 Bạn ...hihi.....hay cần mình hỗ trợ menu/đặt món ạ?"
            return self._social_reply(user_text, session)

        return "Mình chưa chắc bạn đang muốn gì 😄 Bạn muốn hihi😄.... hay cần mình hỗ trợ về menu/đặt món?"

    # ---------------------------
    # SOCIAL REPLY (Takagi)
    # ---------------------------
    def _social_reply(self, user_text: str, session: SessionState) -> str:
        t = (user_text or "").strip().lower()

        # Nếu user đang mệt/stress -> ưu tiên caring, vẫn social
        caring_keys = [
            "mệt",
            "buồn",
            "chán",
            "stress",
            "áp lực",
            "kiệt sức",
            "tệ quá",
            "chán quá",
        ]
        if any(k in t for k in caring_keys):
            # Takagi corpus có caring_concern, nhưng bạn có thể “neo” câu mở đầu:
            base = "Nghe bạn nói vậy mình thương ghê… 😥 "
            # 60% dùng Takagi, 40% hỏi bình thường
            if random.random() < 0.6:
                return base + self.takagi.generate_response(user_text, session)
            return base + "Bạn mệt vì công việc/học hay vì thiếu ngủ vậy?"

        # Social bình thường: gọi Takagi
        return self.takagi.generate_response(user_text, session)

    # ---------------------------
    # BUSINESS HANDLERS (giữ nguyên)
    # ---------------------------
    def _format_price(self, amount: float) -> str:
        amount = float(amount or 0)
        if amount >= 1000000:
            return f"{amount/1000000:.1f} triệu".replace(".", ",") + " đồng"
        if amount >= 1000:
            return f"{amount/1000:.0f}k"
        return f"{amount:,.0f}đ".replace(",", ".")

    def _handle_menu(self, entities: Dict) -> str:
        if not menu_catalog.is_initialized():
            return (
                "⚠️ Hiện chưa tải được menu. Bạn vui lòng gọi nhân viên giúp mình nhé."
            )

        category_query = entities.get("category_query")
        price_filter = entities.get("price_filter")
        taste_tags = entities.get("taste_tags") or []
        wants_list_all = bool(entities.get("wants_list_all"))

        if category_query or price_filter or taste_tags or wants_list_all:
            items = menu_catalog.filter_items(
                category_name=category_query,
                price_filter=price_filter,
                taste_tags=taste_tags,
                keyword=None,
                limit=40,
            )

            if not items:
                bits = []
                if category_query:
                    bits.append(f"nhóm {category_query}")
                if price_filter:
                    op = price_filter.get("op")
                    v = int(price_filter.get("value") or 0)
                    if op == "eq":
                        bits.append(f"giá {self._format_price(v)}")
                    elif op == "lte":
                        bits.append(f"dưới {self._format_price(v)}")
                    elif op == "gte":
                        bits.append(f"trên {self._format_price(v)}")
                    elif op == "between":
                        v2 = int(price_filter.get("value2") or 0)
                        bits.append(f"{self._format_price(v)}–{self._format_price(v2)}")
                if taste_tags:
                    bits.append("vị " + ", ".join([f"{t}" for t in taste_tags]))

                cond = ", ".join(bits) if bits else "điều kiện bạn chọn"
                return f"Mình chưa thấy món nào phù hợp với {cond} ạ. Bạn muốn nới điều kiện chút không?"

            title_bits = []
            if category_query:
                title_bits.append(category_query)
            if price_filter:
                op = price_filter.get("op")
                v = int(price_filter.get("value") or 0)
                if op == "eq":
                    title_bits.append(f"giá {self._format_price(v)}")
                elif op == "lte":
                    title_bits.append(f"dưới {self._format_price(v)}")
                elif op == "gte":
                    title_bits.append(f"trên {self._format_price(v)}")
                elif op == "between":
                    v2 = int(price_filter.get("value2") or 0)
                    title_bits.append(
                        f"{self._format_price(v)}–{self._format_price(v2)}"
                    )
            if taste_tags:
                title_bits.append("vị " + ", ".join(taste_tags))

            title = " / ".join(title_bits) if title_bits else "món"

            lines = [f"🍽️ Danh sách {title} ({len(items)} món):\n"]
            for it in items:
                name = it.get("name", "Món")
                price = self._format_price(it.get("price", 0))
                unit = it.get("unit") or "phần"
                lines.append(f"• {name} — {price}/{unit}")

            return "\n".join(lines) + "\n\nBạn muốn mình chốt món nào ạ?"

        cats = menu_catalog.get_categories()
        if not cats:
            return "Hiện menu đang trống ạ."

        lines = ["🍽️ MENU QUÁN 🍽️\n"]
        for k, c in cats.items():
            lines.append(f"• {k} ({c} món)")
        return "\n".join(lines) + "\n\nBạn muốn xem chi tiết nhóm nào ạ?"

    def _handle_price(self, entities: Dict) -> str:
        if not menu_catalog.is_initialized():
            return (
                "⚠️ Hiện chưa tải được menu để tra giá. Bạn gọi nhân viên giúp mình nhé."
            )

        q = entities.get("item_query") or ""
        item = menu_catalog.find_best_item(q) if q else None
        if item:
            price = self._format_price(item.get("price", 0))
            name = item.get("name") or "món này"
            unit = item.get("unit") or "phần"
            desc = item.get("shortDescription") or ""
            s = f"Dạ {name} giá {price}/{unit} ạ."
            if desc:
                s += f" {desc}"
            return s + f" Bạn muốn lấy mấy {unit} ạ?"

        pr = menu_catalog.get_price_range()
        return (
            f"Dạ giá menu dao động từ {self._format_price(pr['min'])} đến {self._format_price(pr['max'])}. "
            "Bạn muốn hỏi giá món nào ạ?"
        )

    async def _handle_recommend(
        self, user_text: str, session: SessionState, entities: Dict
    ) -> str:
        res = await self.recommender.recommend(user_text, session, entities)
        return res.get("response") or "Bạn thích ăn cay hay không cay ạ?"

    async def _handle_order(self, session: SessionState, entities: Dict) -> str:
        if not menu_catalog.is_initialized():
            return "⚠️ Hiện chưa tải được menu nên mình chưa đặt món được. Bạn gọi nhân viên giúp mình nhé."

        if not session.table_number:
            return "Bạn đang ngồi bàn số mấy ạ?"

        qty = int(entities.get("quantity") or 1)
        q = entities.get("item_query") or ""

        item = menu_catalog.find_best_item(q) if q else None
        if not item:
            sug = (
                menu_catalog.search_items(
                    q, limit=3, category_hint=entities.get("category_query")
                )
                if q
                else []
            )
            if sug:
                names = ", ".join([it.get("name", "") for it in sug])
                return f"Mình chưa chắc bạn muốn món nào. Có phải bạn muốn {names} không ạ?"
            return "Bạn muốn đặt món gì ạ? (Ví dụ: 2 phần bún bò)"

        try:
            order_items = [{"menuItemId": item["id"], "quantity": qty, "note": ""}]
            order_result = await spring_client.create_order(
                table_id=int(session.table_number),
                items=order_items,
                note=f"Chatbot order - Session: {session.session_id}",
            )

            code = order_result.get("code", "N/A")
            total = (item.get("price", 0) or 0) * qty

            session.last_order = [
                {
                    "id": item["id"],
                    "name": item.get("name"),
                    "price": item.get("price", 0),
                    "quantity": qty,
                }
            ]

            return (
                "✅ ĐÃ ĐẶT MÓN THÀNH CÔNG!\n\n"
                f"Mã đơn:* {code}\n"
                f"Bàn: {session.table_number}\n"
                f"• {qty}x {item.get('name')} — {self._format_price(total)}\n\n"
                "Món sẽ được phục vụ sớm ạ!"
            )
        except Exception as e:
            logger.error(f"Order error: {e}", exc_info=True)
            return "⚠️ Mình đặt món chưa được do lỗi hệ thống. Bạn vui lòng gọi nhân viên giúp mình nhé."

    def _handle_table(self, session: SessionState) -> str:
        if session.table_number:
            return f"Dạ bạn đang ngồi bàn {session.table_number} ạ. Bạn muốn đặt món luôn không?"
        return "Bạn đang ngồi bàn số mấy ạ?"

    def _handle_complaint(self) -> str:
        ap = response_policy.get_random_apology()
        return ap + " Bạn cho mình biết bạn đang gặp vấn đề gì ạ?"

    def _handle_payment(self, session: SessionState) -> str:
        if not session.last_order:
            return "Dạ mình chưa thấy đơn gần đây. Bạn muốn thanh toán bàn số mấy ạ?"
        total = sum(
            (it.get("price", 0) or 0) * (it.get("quantity", 1) or 1)
            for it in session.last_order
        )
        return f"Dạ tạm tính là {self._format_price(total)}. Bạn muốn thanh toán tiền mặt hay thẻ ạ?"

    def _suggest(self, intent: IntentEnum) -> List[str]:
        return {
            IntentEnum.GREETING: ["nói chuyện", "Xem menu", "Gợi ý món", "Đặt món"],
            IntentEnum.MENU: ["Xem nhóm ăn vặt", "Xem nhóm đồ uống", "Lọc theo giá"],
            IntentEnum.RECOMMEND: ["Đặt món", "Xem giá", "Gợi ý tiếp"],
            IntentEnum.ORDER: ["Thêm món", "Xem hóa đơn", "Gọi nhân viên"],
            IntentEnum.COMPLAINT: ["Gọi quản lý", "Đổi món", "Hoàn tiền"],
            IntentEnum.PAYMENT: ["Thanh toán tiền mặt", "Thanh toán thẻ"],
        }.get(intent, [])

    async def _handle_item_detail(self, entities: Dict) -> str:
        q = (entities.get("item_query") or "").strip()
        if not q:
            return "Bạn muốn xem chi tiết món nào ạ? (ví dụ: Bún bò Huế)"
        res = await food_item_info.get_detail(q)
        return res.get("response") or "Bạn muốn xem chi tiết món nào ạ?"

    async def _handle_item_image(self, entities: Dict) -> str:
        q = (entities.get("item_query") or "").strip()
        if not q:
            return "Bạn muốn xem ảnh món nào ạ? (ví dụ: Trà đào)"
        res = await food_item_info.get_image(q)
        return res.get("response") or "Bạn muốn xem ảnh món nào ạ?"

    async def _handle_item_detail_image(self, entities: Dict) -> str:
        q = (entities.get("item_query") or "").strip()
        if not q:
            return "Bạn muốn xem chi tiết + ảnh món nào ạ?"
        detail = await food_item_info.get_detail(q)
        img = await food_item_info.get_image(q)
        return (detail.get("response") or "") + "\n\n" + (img.get("response") or "")
