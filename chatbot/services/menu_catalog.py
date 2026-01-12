from typing import List, Dict, Optional
import logging
import re

from chatbot.services.spring_client import spring_client

logger = logging.getLogger(__name__)


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


class MenuCatalog:
    """
    Menu từ Spring.
    - build categories
    - find_best_item(query)
    - search_items(query)
    - find_category_name_by_hint(hint)
    - filter_items(category/price/taste)
    """

    def __init__(self):
        self._items: List[Dict] = []
        self._categories: Dict[str, List[Dict]] = {}
        self._initialized = False
        self._last_error: Optional[str] = None

    async def initialize(self) -> bool:
        try:
            items = await spring_client.get_menu_items(force_refresh=True)
            active = [it for it in items if it.get("status") == "ACTIVE"]
            self._items = active
            self._build_categories()
            self._initialized = True
            self._last_error = None
            logger.info(f"Menu initialized: {len(self._items)} items, {len(self._categories)} categories")
            return True
        except Exception as e:
            self._initialized = False
            self._last_error = str(e)
            logger.error(f"Failed to initialize menu: {e}", exc_info=True)
            return False

    def _build_categories(self):
        self._categories = {}
        for it in self._items:
            cat = it.get("categoryName") or "Khác"
            self._categories.setdefault(cat, []).append(it)

    def is_initialized(self) -> bool:
        return self._initialized

    def get_last_error(self) -> Optional[str]:
        return self._last_error

    def get_all_items(self) -> List[Dict]:
        if not self._initialized:
            raise RuntimeError("Menu chưa được khởi tạo")
        return list(self._items)

    def get_categories(self) -> Dict[str, int]:
        if not self._initialized:
            raise RuntimeError("Menu chưa được khởi tạo")
        return {k: len(v) for k, v in self._categories.items()}

    def get_items_by_category_name(self, category_name: str) -> List[Dict]:
        if not self._initialized:
            raise RuntimeError("Menu chưa được khởi tạo")
        cn = _norm(category_name)
        for k, items in self._categories.items():
            if _norm(k) == cn:
                return list(items)
        return []

    def find_category_name_by_hint(self, hint: str) -> Optional[str]:
        """
        hint: "đồ uống" / "ăn vặt" / "bún" / "cơm"
        categoryName thực tế có thể là: "Đồ uống", "Món ăn vặt", ...
        """
        if not self._initialized:
            raise RuntimeError("Menu chưa được khởi tạo")

        h = _norm(hint)
        if not h:
            return None

        # match contains
        for cat in self._categories.keys():
            if h in _norm(cat):
                return cat

        mapping = {
            "đồ uống": ["đồ uống", "thức uống", "nước"],
            "ăn vặt": ["ăn vặt", "snack"],
            "bún": ["bún"],
            "cơm": ["cơm"],
        }
        for _, variants in mapping.items():
            if h in variants:
                for cat in self._categories.keys():
                    if any(v in _norm(cat) for v in variants):
                        return cat

        return None

    def find_best_item(self, query: str) -> Optional[Dict]:
        """
        Best match theo:
        - name contains query tokens
        - shortDescription contains
        - bonus nếu query là substring của name
        """
        if not self._initialized:
            raise RuntimeError("Menu chưa được khởi tạo")

        q = _norm(query)
        if not q:
            return None

        tokens = [t for t in q.split() if t]
        best = None
        best_score = -1

        for it in self._items:
            name = _norm(it.get("name", ""))
            desc = _norm(it.get("shortDescription", ""))
            score = 0
            for tk in tokens:
                if tk in name:
                    score += 3
                elif tk in desc:
                    score += 1
            if q in name:
                score += 4

            if score > best_score:
                best_score = score
                best = it

        return best if best_score >= 3 else None

    def search_items(self, query: str, limit: int = 8, category_hint: Optional[str] = None) -> List[Dict]:
        if not self._initialized:
            raise RuntimeError("Menu chưa được khởi tạo")

        q = _norm(query)
        tokens = [t for t in q.split() if t]
        if not tokens:
            return []

        scored = []
        for it in self._items:
            cat_penalty = 0
            if category_hint:
                cat = _norm(it.get("categoryName", ""))
                if category_hint in {"đồ uống", "ăn vặt", "bún", "cơm"} and category_hint not in cat:
                    cat_penalty = -1

            name = _norm(it.get("name", ""))
            desc = _norm(it.get("shortDescription", ""))
            score = cat_penalty
            for tk in tokens:
                if tk in name:
                    score += 3
                elif tk in desc:
                    score += 1
            if score > 0:
                scored.append((score, it))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [it for _, it in scored[:limit]]

    def filter_items(
        self,
        category_name: Optional[str] = None,
        price_filter: Optional[Dict] = None,
        taste_tags: Optional[List[str]] = None,
        keyword: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict]:
        """
        Lọc món theo:
        - category_name: "ăn vặt"/"đồ uống"/...
        - price_filter: {"op":"eq|lte|gte|between","value":int,"value2"?:int}
        - taste_tags: list tag, match trên shortDescription (contains)
        - keyword: match name/desc (optional)
        """
        if not self._initialized:
            raise RuntimeError("Menu chưa được khởi tạo")

        items = list(self._items)

        # category
        if category_name:
            h = _norm(category_name)
            real_cat = self.find_category_name_by_hint(h) or category_name
            real_norm = _norm(real_cat)

            filtered = []
            for it in items:
                cat = _norm(it.get("categoryName", ""))
                if h in cat or cat == real_norm or real_norm in cat:
                    filtered.append(it)
            items = filtered

        # keyword (optional)
        if keyword:
            q = _norm(keyword)
            if q:
                items = [it for it in items if q in _norm(it.get("name", "")) or q in _norm(it.get("shortDescription", ""))]

        # taste tags (must all appear)
        if taste_tags:
            def has_all_tags(it: Dict) -> bool:
                desc = _norm(it.get("shortDescription", "") or "")
                return all(tag in desc for tag in taste_tags)
            items = [it for it in items if has_all_tags(it)]

        # price filter
        if price_filter:
            op = price_filter.get("op")
            v = float(price_filter.get("value", 0) or 0)
            v2 = float(price_filter.get("value2", 0) or 0)

            def ok(p: float) -> bool:
                if op == "eq":
                    return p == v
                if op == "lte":
                    return p <= v
                if op == "gte":
                    return p >= v
                if op == "between":
                    return v <= p <= v2
                return True

            items = [it for it in items if ok(float(it.get("price", 0) or 0))]

        # sort by price asc
        items.sort(key=lambda it: float(it.get("price", 0) or 0))

        return items[:limit]

    def get_price_range(self) -> Dict[str, float]:
        if not self._initialized or not self._items:
            return {"min": 0, "max": 0, "avg": 0}
        prices = [float(it.get("price", 0) or 0) for it in self._items]
        return {"min": min(prices), "max": max(prices), "avg": sum(prices) / len(prices)}


menu_catalog = MenuCatalog()
