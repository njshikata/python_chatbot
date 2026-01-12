# chatbot/services/spring_client.py
import httpx
import asyncio
from typing import List, Dict, Optional
import logging
from chatbot.config import settings

logger = logging.getLogger(__name__)

class SpringClient:
    """Client giao tiếp với Spring Boot API - KHÔNG có fallback"""
    
    def __init__(self):
        self.base_url = settings.SPRING_BASE_URL
        self.timeout = settings.SPRING_TIMEOUT_SECONDS
        self._menu_cache = None
        self._cache_time = None
        self.CACHE_TTL = settings.MENU_CACHE_TTL_SECONDS
    
    async def _make_request(self, method: str, endpoint: str, **kwargs) -> Optional[Dict]:
        """Thực hiện request tới Spring Boot"""
        url = f"{self.base_url}{endpoint}"
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.request(method, url, **kwargs)
                response.raise_for_status()
                return response.json()
        except httpx.TimeoutException:
            logger.error(f"Timeout khi gọi {url}")
            raise ConnectionError("Không thể kết nối tới server. Vui lòng thử lại sau.")
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error {e.response.status_code} từ {url}: {e.response.text}")
            if e.response.status_code == 404:
                raise ValueError("Không tìm thấy dữ liệu.")
            elif e.response.status_code == 400:
                error_data = e.response.json()
                raise ValueError(error_data.get("message", "Dữ liệu không hợp lệ."))
            else:
                raise ConnectionError(f"Lỗi server: {e.response.status_code}")
        except httpx.RequestError as e:
            logger.error(f"Request error: {e}")
            raise ConnectionError(f"Lỗi kết nối: {str(e)}")
    
    async def get_menu_items(self, force_refresh: bool = False) -> List[Dict]:
        """Lấy danh sách menu items từ Spring Boot"""
        # Kiểm tra cache
        if (not force_refresh and 
            self._menu_cache and 
            self._cache_time and
            (asyncio.get_event_loop().time() - self._cache_time) < self.CACHE_TTL):
            return self._menu_cache
        
        data = await self._make_request("GET", "/api/public/menu-items")
        
        if isinstance(data, list):
            self._menu_cache = data
            self._cache_time = asyncio.get_event_loop().time()
            logger.info(f"Đã tải {len(data)} món từ menu")
            return data
        else:
            raise ValueError("Dữ liệu menu không hợp lệ")
    
    async def get_menu_item_by_id(self, item_id: int) -> Optional[Dict]:
        """Lấy thông tin chi tiết menu item"""
        return await self._make_request("GET", f"/api/public/menu-items/{item_id}")
    
    async def get_menu_items_by_category(self, category_id: int) -> List[Dict]:
        """Lấy menu items theo category"""
        data = await self._make_request("GET", f"/api/public/menu-items/by-category/{category_id}")
        return data if isinstance(data, list) else []
    
    async def create_order(self, table_id: int, items: List[Dict], note: str = "") -> Dict:
        """Tạo order mới"""
        order_data = {
            "tableId": table_id,
            "items": items,
            "note": note
        }
        return await self._make_request("POST", "/api/orders", json=order_data)
    
    async def get_order_status(self, order_id: int) -> Optional[Dict]:
        """Lấy trạng thái order"""
        return await self._make_request("GET", f"/api/orders/{order_id}")
    
    async def submit_complaint(self, complaint_data: Dict) -> Optional[Dict]:
        """Gửi khiếu nại"""
        return await self._make_request("POST", "/api/complaints", json=complaint_data)
    
    async def get_restaurant_info(self) -> Optional[Dict]:
        """Lấy thông tin nhà hàng"""
        try:
            return await self._make_request("GET", "/api/public/restaurant-info")
        except:
            # Không có fallback, ném lỗi
            raise ConnectionError("Không thể lấy thông tin nhà hàng")
    
    async def check_connection(self) -> bool:
        """Kiểm tra kết nối tới Spring Boot"""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/public/menu-items")
                return response.status_code == 200
        except:
            return False

# Singleton instance
spring_client = SpringClient()