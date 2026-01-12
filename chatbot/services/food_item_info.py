# chatbot/services/food_item_info.py
from typing import Dict, Optional
import base64
import logging
from chatbot.services.menu_catalog import menu_catalog

logger = logging.getLogger(__name__)

def _fmt_money(x: float) -> str:
    return f"{int(x):,}đ".replace(",", ".")

def _clean_base64(img_data: str) -> Optional[str]:
    """Làm sạch và validate base64 string"""
    if not img_data or not isinstance(img_data, str):
        return None
    
    # Nếu có data:image prefix
    if img_data.startswith('data:image'):
        parts = img_data.split(',', 1)
        if len(parts) == 2:
            img_data = parts[1]
    
    # Validate base64
    try:
        # Thêm padding nếu cần
        missing_padding = len(img_data) % 4
        if missing_padding:
            img_data += '=' * (4 - missing_padding)
        
        # Test decode
        base64.b64decode(img_data, validate=True)
        return img_data
    except Exception as e:
        logger.warning(f"Invalid base64: {e}")
        return None

class FoodItemInfoService:
    async def get_detail(self, item_query: str) -> Dict:
        if not menu_catalog.is_initialized():
            return {
                "success": False,
                "response": "⚠️ Mình chưa tải được menu từ hệ thống.",
                "item": None,
            }

        item = menu_catalog.find_best_item(item_query)
        if not item:
            search_results = menu_catalog.search_items(item_query, limit=1)
            item = search_results[0] if search_results else None
        
        if not item:
            return {
                "success": False,
                "response": f"Mình chưa tìm thấy món **{item_query}** 😅",
                "item": None,
            }

        name = item.get("name", "Món")
        price = float(item.get("price", 0) or 0)
        unit = item.get("unit") or item.get("unitName") or ""
        desc = item.get("shortDescription") or "Chưa có mô tả."

        text = f"**{name}**\n💰 Giá: **{_fmt_money(price)}**"
        if unit:
            text += f"/{unit}"
        text += f"\n📝 Mô tả: _{desc}_\n\nBạn muốn **xem ảnh** hay **chốt món** ạ?"

        return {"success": True, "response": text, "item": item}

    async def get_image(self, item_query: str) -> Dict:
        if not menu_catalog.is_initialized():
            return {
                "success": False,
                "response": "⚠️ Menu chưa tải được.",
                "image_base64": None,
                "item": None,
            }

        item = menu_catalog.find_best_item(item_query)
        if not item:
            search_results = menu_catalog.search_items(item_query, limit=1)
            item = search_results[0] if search_results else None
        
        if not item:
            return {
                "success": False,
                "response": f"Không tìm thấy **{item_query}** 😅",
                "image_base64": None,
                "item": None,
            }

        name = item.get("name", "món này")
        
        # Tìm ảnh trong các key có thể
        img_keys = ["imageBase64", "image_base64", "image", "thumbnailBase64", "thumbnail"]
        img_data = None
        found_key = None
        
        for key in img_keys:
            if key in item and item[key]:
                img_data = item[key]
                found_key = key
                logger.info(f"Found image in key '{key}' for item '{name}'")
                break
        
        if not img_data:
            return {
                "success": True,
                "response": f"**{name}** chưa có ảnh trong hệ thống 😅",
                "image_base64": None,
                "item": item,
            }
        
        # Làm sạch base64
        cleaned_base64 = _clean_base64(img_data)
        
        if not cleaned_base64:
            logger.warning(f"Invalid base64 data in key '{found_key}' for '{name}'")
            return {
                "success": True,
                "response": f"**{name}** có ảnh nhưng định dạng không đúng 😅",
                "image_base64": None,
                "item": item,
            }
        
        # Tạo base64 với header đầy đủ
        full_base64 = f"data:image/jpeg;base64,{cleaned_base64}"
        
        return {
            "success": True,
            "response": f"🖼️ **Ảnh {name}** 👇",
            "image_base64": full_base64,
            "item": item,
            "debug_info": {
                "original_key": found_key,
                "original_length": len(img_data),
                "cleaned_length": len(cleaned_base64)
            }
        }

food_item_info = FoodItemInfoService()