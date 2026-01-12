from typing import Dict, List, Optional
from chatbot.services.menu_catalog import menu_catalog
from chatbot.schema import SessionState
import random

class FoodRecommender:
    """
    Recommender rule-based nhưng hiệu quả thực tế:
    - Nếu user có item_query: search items theo name/desc
    - Nếu có budget: lọc theo giá
    - Nếu có category_hint: ưu tiên category
    """
    async def recommend(self, user_query: str, session_state: SessionState, entities: Dict) -> Dict:
        if not menu_catalog.is_initialized():
            return {
                "success": False,
                "response": "⚠️ Hiện chưa tải được menu từ hệ thống. Bạn vui lòng gọi nhân viên giúp mình nhé.",
                "items": []
            }

        item_query = entities.get("item_query") or ""
        budget = entities.get("budget")
        category_hint = entities.get("category_hint")

        candidates: List[Dict] = []

        # 1) ưu tiên match theo item_query
        if item_query:
            candidates = menu_catalog.search_items(item_query, limit=12, category_hint=category_hint)

        # 2) nếu không có query rõ, fallback theo category_hint
        if not candidates and category_hint:
            # cố gắng lấy category name gần giống
            # (tuỳ backend categoryName, nên không ép tuyệt đối)
            all_items = menu_catalog.get_all_items()
            # soft filter: chứa chữ
            candidates = [it for it in all_items if category_hint in (it.get("categoryName","").lower())][:12]

        # 3) fallback: lấy random vài món
        if not candidates:
            all_items = menu_catalog.get_all_items()
            candidates = random.sample(all_items, k=min(12, len(all_items)))

        # 4) lọc budget nếu có
        if budget:
            amt = budget["amount"]
            typ = budget["type"]
            if typ == "under":
                candidates = [it for it in candidates if (it.get("price", 0) or 0) <= amt] or candidates
            elif typ == "over":
                candidates = [it for it in candidates if (it.get("price", 0) or 0) >= amt] or candidates
            else:
                lo, hi = amt * 0.8, amt * 1.2
                filtered = [it for it in candidates if lo <= (it.get("price", 0) or 0) <= hi]
                candidates = filtered or candidates

        top = candidates[:5]
        response = self._format_reco(top, budget, category_hint, item_query)

        return {"success": True, "response": response, "items": top}

    def _format_reco(self, items: List[Dict], budget: Optional[Dict], category_hint: Optional[str], item_query: str) -> str:
        if not items:
            return "Mình chưa tìm được món phù hợp. Bạn nói rõ bạn muốn món nước hay món khô giúp mình nhé?"

        pref_bits = []
        if item_query:
            pref_bits.append(f"từ khóa **{item_query}**")
        if category_hint:
            pref_bits.append(f"nhóm **{category_hint}**")
        if budget:
            pref_bits.append(f"ngân sách tầm **{budget['amount']:,}đ**".replace(",", "."))

        head = "Mình gợi ý vài món phù hợp"
        if pref_bits:
            head += " theo " + ", ".join(pref_bits)
        head += ":\n\n"

        lines = []
        for i, it in enumerate(items[:3], 1):
            name = it.get("name", "Món")
            price = it.get("price", 0) or 0
            desc = it.get("shortDescription") or ""
            line = f"{i}. **{name}** — **{int(price):,}đ**".replace(",", ".")
            if desc:
                line += f"\n   _{desc}_"
            lines.append(line)

        return head + "\n\n".join(lines) + "\n\nBạn muốn mình chốt món nào ạ?"
