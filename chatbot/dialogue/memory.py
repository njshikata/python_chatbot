from typing import Dict, Optional
from datetime import datetime, timedelta
import uuid
import json
import logging

from chatbot.schema import ExtendedSessionState, UserMood
from chatbot.config import settings

logger = logging.getLogger(__name__)

class SessionManager:
    """Quản lý session của người dùng"""

    def __init__(self):
        self.sessions: Dict[str, ExtendedSessionState] = {}
        self.redis_client = None

        try:
            # THÊM THƯ VIỆN TRY-EXCEPT Ở ĐÂY
            import redis
            self.redis_client = redis.Redis(
                host="localhost",
                port=6379,
                db=0,
                decode_responses=True,
                socket_connect_timeout=3,  # Thêm timeout
                socket_timeout=3,
                retry_on_timeout=False
            )
            self.redis_client.ping()
            logger.info("✅ Connected to Redis for session storage")
        except ImportError:
            logger.warning("⚠️ Redis library not installed")
            self.redis_client = None
        except Exception as e:
            logger.warning(f"⚠️ Redis not available: {e}, using in-memory storage")
            self.redis_client = None  # QUAN TRỌNG: set None

    def get_or_create_session(self, session_id: str) -> ExtendedSessionState:
        # Try Redis first - THÊM CHECK
        if self.redis_client is not None:  # Dùng is not None
            try:
                session_data = self.redis_client.get(f"session:{session_id}")
                if session_data:
                    data = json.loads(session_data)
                    
                    # Convert datetime strings
                    date_fields = ["created_at", "last_activity", "last_interaction_time"]
                    for field in date_fields:
                        if field in data and data[field]:
                            try:
                                data[field] = datetime.fromisoformat(data[field].replace('Z', '+00:00'))
                            except:
                                pass
                    
                    session = ExtendedSessionState(**data)
                    session.last_activity = datetime.now()
                    return session
            except Exception as e:
                logger.error(f"Error loading from Redis: {e}, falling back to in-memory")

        # Try in-memory
        session = self.sessions.get(session_id)
        if session:
            if datetime.now() - session.last_activity > timedelta(minutes=settings.SESSION_TIMEOUT_MINUTES):
                logger.info(f"Session {session_id} expired, creating new one")
                return self._create_new_session(session_id)
            session.last_activity = datetime.now()
            return session

        return self._create_new_session(session_id)

    def _create_new_session(self, session_id: str) -> ExtendedSessionState:
        sid = session_id or str(uuid.uuid4())

        session = ExtendedSessionState(
            session_id=sid,
            conversation_history=[],
            mood_history=[UserMood.NEUTRAL],
            dietary_preferences=[],
            created_at=datetime.now(),
            last_activity=datetime.now()
        )

        self.sessions[sid] = session

        # CHỈ LƯU VÀO REDIS NẾU CÓ KẾT NỐI
        if self.redis_client is not None:
            try:
                session_data = json.dumps(session.dict(), default=str)
                self.redis_client.setex(
                    f"session:{sid}",
                    timedelta(minutes=settings.SESSION_TIMEOUT_MINUTES),
                    session_data
                )
            except Exception as e:
                logger.error(f"Error saving to Redis: {e}")

        logger.info(f"Created new session: {sid}")
        return session

    def save_session(self, session: ExtendedSessionState):
        session.last_activity = datetime.now()
        self.sessions[session.session_id] = session

        if self.redis_client is not None:
            try:
                session_data = json.dumps(session.dict(), default=str)
                self.redis_client.setex(
                    f"session:{session.session_id}",
                    timedelta(minutes=settings.SESSION_TIMEOUT_MINUTES),
                    session_data
                )
            except Exception as e:
                logger.error(f"Error updating Redis: {e}")

    def clear_session(self, session_id: str):
        if session_id in self.sessions:
            del self.sessions[session_id]
        if self.redis_client is not None:
            try:
                self.redis_client.delete(f"session:{session_id}")
            except Exception as e:
                logger.error(f"Error deleting from Redis: {e}")