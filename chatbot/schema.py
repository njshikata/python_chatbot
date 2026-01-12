# chatbot/schema.py
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any, Tuple
from enum import Enum
from datetime import datetime

# ============================================
# CORE ENUMS & CLASSES
# ============================================


class IntentEnum(str, Enum):
    """Các intent chính của chatbot"""

    GREETING = "greeting"
    MENU = "menu"
    RECOMMEND = "recommend"
    PRICE = "price"
    ORDER = "order"
    TABLE = "table"
    COMPLAINT = "complaint"
    OPEN_HOURS = "open_hours"
    THANKS = "thanks"
    APOLOGY = "apology"
    PAYMENT = "payment"
    CHITCHAT = "chitchat"
    UNKNOWN = "unknown"

    # NEW INTENTS ADDED
    ITEM_DETAIL = "item_detail"
    ITEM_IMAGE = "item_image"
    ITEM_DETAIL_IMAGE = "item_detail_image"
    CANCEL = "cancel"
    CANCEL_ORDER = "cancel_order"
    MODIFY_ORDER = "modify_order"
    SPLIT_BILL = "split_bill"
    TAKEOUT = "takeout"
    DELIVERY = "delivery"


class UserMood(str, Enum):
    """Tâm trạng người dùng"""

    HAPPY = "happy"
    NEUTRAL = "neutral"
    ANGRY = "angry"
    FRUSTRATED = "frustrated"
    CONFUSED = "confused"
    EXCITED = "excited"
    SAD = "sad"


class ChatRequest(BaseModel):
    """Request từ client"""

    session_id: str = Field(default="default", description="ID phiên hội thoại")
    message: str = Field(..., description="Tin nhắn từ người dùng")
    user_info: Optional[Dict[str, Any]] = Field(default=None)

    @validator("message")
    def message_not_empty(cls, v: str):
        if not v or not v.strip():
            raise ValueError("Message cannot be empty")
        return v.strip()


class ChatResponse(BaseModel):
    """Response trả về client"""

    session_id: str
    reply: str
    intent: IntentEnum
    suggested_actions: Optional[List[str]] = None
    mood_detected: Optional[UserMood] = None
    requires_followup: bool = False
    timestamp: datetime = Field(default_factory=datetime.now)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class SessionState(BaseModel):
    """Trạng thái phiên cơ bản"""

    session_id: str
    user_name: Optional[str] = None
    table_number: Optional[int] = None
    last_order: Optional[List[Dict[str, Any]]] = None
    dietary_preferences: List[str] = Field(default_factory=list)
    budget_range: Optional[Tuple[float, float]] = None
    conversation_history: List[Dict[str, Any]] = Field(default_factory=list)
    mood_history: List[UserMood] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    last_activity: datetime = Field(default_factory=datetime.now)

    def update_activity(self):
        """Cập nhật thời gian hoạt động cuối"""
        self.last_activity = datetime.now()

    def add_to_history(
        self, role: str, content: str, intent: Optional[IntentEnum] = None
    ):
        """Thêm tin nhắn vào lịch sử hội thoại"""
        self.conversation_history.append(
            {
                "role": role,
                "content": content,
                "intent": intent.value if intent else None,
                "timestamp": datetime.now().isoformat(),
            }
        )
        if len(self.conversation_history) > 50:
            self.conversation_history = self.conversation_history[-50:]


# ============================================
# RESTAURANT SPECIFIC ENUMS & CLASSES
# ============================================


class RestaurantIntent(str, Enum):
    """Intent cụ thể cho nhà hàng"""

    MENU_INQUIRY = "menu_inquiry"
    FOOD_RECOMMENDATION = "food_recommendation"
    DRINK_RECOMMENDATION = "drink_recommendation"
    PRICE_QUESTION = "price_question"
    ORDER_PLACEMENT = "order_placement"
    TABLE_RESERVATION = "table_reservation"
    COMPLAINT_HANDLING = "complaint_handling"
    OPENING_HOURS = "opening_hours"
    PAYMENT_METHODS = "payment_methods"
    SPECIAL_OFFERS = "special_offers"
    DIETARY_CONSTRAINTS = "dietary_constraints"
    ALLERGY_CONCERN = "allergy_concern"
    WAITING_TIME = "waiting_time"
    LOCATION_INFO = "location_info"
    FEEDBACK = "feedback"
    CANCEL_ORDER = "cancel_order"
    MODIFY_ORDER = "modify_order"
    SPLIT_BILL = "split_bill"
    TAKEAWAY = "takeaway"
    DELIVERY = "delivery"


class FoodCategory(str, Enum):
    """Danh mục món ăn"""

    APPETIZER = "appetizer"
    MAIN_COURSE = "main_course"
    DESSERT = "dessert"
    BEVERAGE = "beverage"
    SIDEDISH = "sidedish"
    SPECIALTY = "specialty"
    COMBO = "combo"
    VEGETARIAN = "vegetarian"
    SEAFOOD = "seafood"
    MEAT = "meat"


class OrderStatus(str, Enum):
    """Trạng thái đơn hàng"""

    DRAFT = "draft"
    PLACED = "placed"
    PREPARING = "preparing"
    READY = "ready"
    SERVED = "served"
    CANCELLED = "cancelled"
    PAID = "paid"


# ============================================
# MEMORY & CONVERSATION MANAGEMENT
# ============================================


class Message(BaseModel):
    """Lưu từng tin nhắn trong cuộc trò chuyện"""

    role: str  # "user" hoặc "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class ConversationMemory(BaseModel):
    """Bộ nhớ phiên trò chuyện"""

    messages: List[Message] = Field(default_factory=list)
    summary: Optional[str] = None
    key_points: List[str] = Field(default_factory=list)
    inside_jokes: List[str] = Field(default_factory=list)
    last_tease_type: Optional[str] = None
    emotion_flow: List[Dict[str, Any]] = Field(default_factory=list)


class MemoryManager:
    """Quản lý bộ nhớ thông minh"""

    def __init__(self, max_messages: int = 50):
        self.max_messages = max_messages

    def add_message(
        self, session: SessionState, role: str, content: str, **metadata
    ) -> None:
        """Thêm tin nhắn vào bộ nhớ"""
        msg = Message(role=role, content=content, metadata=metadata)

        if not hasattr(session, "conversation_memory"):
            session.conversation_memory = ConversationMemory()

        session.conversation_memory.messages.append(msg)

        if len(session.conversation_memory.messages) > self.max_messages:
            session.conversation_memory.messages = session.conversation_memory.messages[
                -self.max_messages :
            ]

    def get_recent_context(self, session: SessionState, n: int = 10) -> List[Message]:
        """Lấy ngữ cảnh gần đây"""
        if (
            not hasattr(session, "conversation_memory")
            or not session.conversation_memory.messages
        ):
            return []
        return session.conversation_memory.messages[-n:]

    def summarize_conversation(self, session: SessionState) -> str:
        """Tạo tóm tắt cuộc trò chuyện"""
        if (
            not hasattr(session, "conversation_memory")
            or len(session.conversation_memory.messages) < 5
        ):
            return "Cuộc trò chuyện mới bắt đầu"

        user_msgs = [
            m for m in session.conversation_memory.messages if m.role == "user"
        ]
        assistant_msgs = [
            m for m in session.conversation_memory.messages if m.role == "assistant"
        ]

        summary = f"Cuộc trò chuyện có {len(user_msgs)} tin nhắn từ user và {len(assistant_msgs)} từ assistant."

        session.conversation_memory.summary = summary
        return summary

    def detect_patterns(self, session: SessionState, user_text: str) -> None:
        """Phát hiện mẫu hành vi người dùng"""
        if not hasattr(session, "user_patterns"):
            session.user_patterns = {}

        text_lower = user_text.lower()

        greetings = ["chào", "hello", "hi", "xin chào", "hey"]
        if any(g in text_lower for g in greetings):
            if "greeting_style" not in session.user_patterns:
                session.user_patterns["greeting_style"] = []
            session.user_patterns["greeting_style"].append(text_lower[:20])

        if "haha" in text_lower or "hihi" in text_lower:
            if "laughter_style" not in session.user_patterns:
                session.user_patterns["laughter_style"] = []
            session.user_patterns["laughter_style"].append("ngắn")
        elif "hahaha" in text_lower or "hihihi" in text_lower:
            if "laughter_style" not in session.user_patterns:
                session.user_patterns["laughter_style"] = []
            session.user_patterns["laughter_style"].append("dài")


# ============================================
# EXTENDED SESSION STATE FOR TAKAGI
# ============================================


class ExtendedSessionState(SessionState):
    """Trạng thái phiên mở rộng cho Takagi"""

    conversation_memory: ConversationMemory = Field(default_factory=ConversationMemory)
    user_personality_traits: Dict[str, Any] = Field(default_factory=dict)
    topic_history: List[str] = Field(default_factory=list)
    detailed_mood_history: List[Dict[str, Any]] = Field(default_factory=list)
    inside_jokes_count: int = 0
    tease_cooldown: int = 0
    last_interaction_time: datetime = Field(default_factory=datetime.now)

    # Takagi-specific traits
    takagi_context: Dict[str, Any] = Field(default_factory=dict)

    # User interaction traits
    user_weaknesses: List[str] = Field(default_factory=list)
    successful_teases: List[str] = Field(default_factory=list)
    user_patterns: Dict[str, List[str]] = Field(default_factory=dict)
    conversation_depth: int = 0
    affection_level: int = 0
    nickname: Optional[str] = None

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


# ============================================
# RESTAURANT SESSION STATE
# ============================================


class RestaurantSessionState(ExtendedSessionState):
    """Trạng thái phiên nhà hàng"""

    current_order: List[Dict[str, Any]] = Field(default_factory=list)
    order_status: OrderStatus = OrderStatus.DRAFT
    preferred_cuisine: Optional[str] = None
    spice_level: Optional[str] = None  # mild, medium, spicy
    food_allergies: List[str] = Field(default_factory=list)
    favorite_dishes: List[str] = Field(default_factory=list)
    disliked_ingredients: List[str] = Field(default_factory=list)
    reservation_time: Optional[datetime] = None
    number_of_guests: Optional[int] = None
    visit_count: int = 0
    total_spent: float = 0.0
    loyalty_points: int = 0
    special_occasions: List[Dict[str, Any]] = Field(default_factory=list)

    # Takagi restaurant-specific
    waiter_interactions: List[Dict[str, Any]] = Field(default_factory=list)
    food_compliments: List[str] = Field(default_factory=list)
    customization_requests: List[Dict[str, Any]] = Field(default_factory=list)

    def add_to_order(self, item: Dict[str, Any]) -> None:
        """Thêm món vào đơn hàng hiện tại"""
        self.current_order.append(
            {**item, "added_at": datetime.now().isoformat(), "status": "pending"}
        )

    def calculate_bill(self) -> Dict[str, Any]:
        """Tính tổng hóa đơn"""
        subtotal = sum(item.get("price", 0) for item in self.current_order)
        tax = subtotal * 0.1  # 10% VAT
        service_charge = subtotal * 0.05  # 5% phí dịch vụ
        total = subtotal + tax + service_charge

        return {
            "subtotal": subtotal,
            "tax": tax,
            "service_charge": service_charge,
            "total": total,
            "items_count": len(self.current_order),
        }


# ============================================
# MENU RELATED MODELS
# ============================================


class MenuItem(BaseModel):
    """Món ăn trong menu"""

    id: str
    name: str
    description: str
    category: FoodCategory
    price: float
    ingredients: List[str]
    preparation_time: int  # phút
    spicy_level: Optional[str] = None
    vegetarian: bool = False
    vegan: bool = False
    gluten_free: bool = False
    popular_score: float = Field(default=0.0, ge=0.0, le=5.0)
    chef_recommendation: bool = False
    seasonal: bool = False
    available: bool = True

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class RestaurantMenu(BaseModel):
    """Menu nhà hàng"""

    appetizers: List[MenuItem] = Field(default_factory=list)
    main_courses: List[MenuItem] = Field(default_factory=list)
    desserts: List[MenuItem] = Field(default_factory=list)
    beverages: List[MenuItem] = Field(default_factory=list)
    specialties: List[MenuItem] = Field(default_factory=list)

    def get_item_by_name(self, name: str) -> Optional[MenuItem]:
        """Tìm món theo tên"""
        all_items = (
            self.appetizers
            + self.main_courses
            + self.desserts
            + self.beverages
            + self.specialties
        )
        for item in all_items:
            if item.name.lower() == name.lower():
                return item
        return None

    def get_recommendations(
        self,
        category: Optional[FoodCategory] = None,
        max_price: Optional[float] = None,
        vegetarian: bool = False,
    ) -> List[MenuItem]:
        """Lấy gợi ý món ăn"""
        all_items = (
            self.appetizers
            + self.main_courses
            + self.desserts
            + self.beverages
            + self.specialties
        )

        filtered = all_items
        if category:
            filtered = [item for item in filtered if item.category == category]
        if max_price:
            filtered = [item for item in filtered if item.price <= max_price]
        if vegetarian:
            filtered = [item for item in filtered if item.vegetarian]

        filtered.sort(key=lambda x: x.popular_score, reverse=True)
        return filtered[:5]


# ============================================
# RESTAURANT RESPONSE
# ============================================


class RestaurantResponse(ChatResponse):
    """Phản hồi mở rộng cho nhà hàng"""

    suggested_dishes: Optional[List[MenuItem]] = None
    current_order_summary: Optional[Dict[str, Any]] = None
    estimated_wait_time: Optional[int] = None  # phút
    table_availability: Optional[bool] = None
    special_offers: Optional[List[str]] = None
    chef_recommendation: Optional[str] = None
    menu_category: Optional[FoodCategory] = None
    order_total: Optional[float] = None
    loyalty_info: Optional[Dict[str, Any]] = None


# ============================================
# RESTAURANT MEMORY
# ============================================


class RestaurantMemory(BaseModel):
    """Bộ nhớ nhà hàng"""

    order_history: List[Dict[str, Any]] = Field(default_factory=list)
    favorite_orders: List[Dict[str, Any]] = Field(default_factory=list)
    dietary_notes: Dict[str, str] = Field(default_factory=dict)
    special_requests_history: List[Dict[str, Any]] = Field(default_factory=list)
    feedback_history: List[Dict[str, Any]] = Field(default_factory=list)

    def add_order_to_history(self, order: Dict[str, Any]) -> None:
        """Thêm đơn hàng vào lịch sử"""
        self.order_history.append({**order, "timestamp": datetime.now().isoformat()})
        if len(self.order_history) > 100:
            self.order_history = self.order_history[-100:]


# ============================================
# TAKAGI PERSONALITY
# ============================================


class TakagiPersonality(BaseModel):
    """Tính cách Takagi"""

    service_style: str = "playful_professional"  # professional, playful, caring
    recommendation_style: str = "subtle_tease"  # direct, subtle, humorous
    upsell_tendency: float = Field(default=0.3, ge=0.0, le=1.0)
    memory_strength: float = Field(default=0.8, ge=0.0, le=1.0)
    joke_frequency: float = Field(default=0.4, ge=0.0, le=1.0)
    empathy_level: float = Field(default=0.7, ge=0.0, le=1.0)

    # Takagi-specific phrases
    food_teasing_phrases: List[str] = Field(
        default_factory=lambda: [
            "Món này hợp với bạn lắm, mình đoán bạn sẽ thích~",
            "Bạn chọn món này là biết bạn có gu ăn uống rồi~",
            "Mình biết bạn sẽ gọi thêm món này mà~",
            "Bạn ăn món này chắc phải khen ngon lắm~",
            "Hình như bạn thích đồ ngọt phải không? Mình đoán vậy~",
        ]
    )

    order_prediction_accuracy: float = Field(default=0.6, ge=0.0, le=1.0)
    custom_recommendations: Dict[str, List[str]] = Field(default_factory=dict)


# ============================================
# UTILITY FUNCTIONS
# ============================================


def create_test_session(session_id: str = "test_123") -> ExtendedSessionState:
    """Tạo session test"""
    return ExtendedSessionState(
        session_id=session_id,
        conversation_history=[],
        mood_history=[UserMood.NEUTRAL],
        dietary_preferences=[],
        created_at=datetime.now(),
        last_activity=datetime.now(),
        takagi_context={},
    )


def format_currency(amount: float) -> str:
    """Định dạng tiền tệ"""
    if amount >= 1000000:
        return f"{amount/1000000:.1f} triệu".replace(".", ",") + " đồng"
    if amount >= 1000:
        return f"{amount/1000:.0f}k đồng"
    return f"{amount:,.0f}đ".replace(",", ".")


# ============================================
# EXPORT ALL CLASSES
# ============================================

__all__ = [
    # Core enums & classes
    "IntentEnum",
    "UserMood",
    "ChatRequest",
    "ChatResponse",
    "SessionState",
    # Restaurant specific
    "RestaurantIntent",
    "FoodCategory",
    "OrderStatus",
    "MenuItem",
    "RestaurantMenu",
    "RestaurantResponse",
    "RestaurantSessionState",
    "RestaurantMemory",
    # Memory & Conversation
    "Message",
    "ConversationMemory",
    "MemoryManager",
    "ExtendedSessionState",
    # Personality
    "TakagiPersonality",
    # Utility functions
    "create_test_session",
    "format_currency",
]
