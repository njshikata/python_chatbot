def recommend_items(preference: dict) -> dict:
    """
    Móng service để sau này bạn mở rộng:
    - nhận preference
    - gọi model/logic
    - trả gợi ý
    """
    taste = (preference or {}).get("taste", "bất kỳ")
    return {
        "taste": taste,
        "items": ["Cà phê sữa", "Trà sữa", "Bánh mì"],
        "note": "Đây là gợi ý demo; sau này bạn thay bằng thuật toán/LLM."
    }
