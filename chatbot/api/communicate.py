from fastapi import APIRouter, HTTPException, BackgroundTasks
from chatbot.schema import ChatRequest, ChatResponse, IntentEnum
from chatbot.dialogue.manager import DialogueManager
from chatbot.dialogue.memory import SessionManager
import logging

from chatbot.dialogue.lacau.pipeline import PostProcessPipeline
from chatbot.dialogue.lacau.affection_level_policy import AffectionLevelPolicy

from chatbot.dialogue.lacau.takagi_memory_policy import TakagiMemoryPolicy
from chatbot.dialogue.lacau.takagi_friend_policy import TakagiFriendPolicy

router = APIRouter(prefix="/api", tags=["chat"])
logger = logging.getLogger(__name__)

dialogue_manager = DialogueManager()
session_manager = SessionManager()

# ✅ THÊM: pipeline postprocess (mở rộng dễ: chỉ việc add policy vào list)
post_pipeline = PostProcessPipeline([
    TakagiMemoryPolicy(),        # nhớ nickname, cd...
    AffectionLevelPolicy(),      # tăng affection_level
    TakagiFriendPolicy(),    # trả lời Takagi (ngoài domain)
    # RomancePolicy(),
    
])


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest, background_tasks: BackgroundTasks):
    try:
        user_text = request.message.strip()
        if not user_text:
            raise HTTPException(status_code=400, detail="Message cannot be empty")

        session = session_manager.get_or_create_session(request.session_id)

        response_data = await dialogue_manager.process_message(
            user_text=user_text,
            session=session,
            user_info=request.user_info
        )

        # ✅ THÊM: chạy postprocess ở đây
        response_data = post_pipeline.run(response_data, user_text=user_text, session=session)

        session.update_activity()
        session.add_to_history("user", user_text)
        session.add_to_history("assistant", response_data["reply"], response_data["intent"])
        session_manager.save_session(session)

        return ChatResponse(
            session_id=session.session_id,
            reply=response_data["reply"],
            intent=response_data["intent"],
            suggested_actions=response_data.get("suggested_actions"),
            requires_followup=response_data.get("requires_followup", False)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing chat: {str(e)}", exc_info=True)
        return ChatResponse(
            session_id=request.session_id or "error",
            reply="⚠️ Có lỗi xảy ra. Vui lòng thử lại sau hoặc gọi nhân viên.",
            intent=IntentEnum.UNKNOWN,
            suggested_actions=["Thử lại", "Gọi nhân viên"]
        )


@router.get("/status")
async def get_status():
    from chatbot.services.menu_catalog import menu_catalog
    from chatbot.services.spring_client import spring_client

    connected = await spring_client.check_connection()
    return {
        "chatbot": "running",
        "spring_boot": {"connected": connected, "url": spring_client.base_url},
        "menu": {
            "initialized": menu_catalog.is_initialized(),
            "items": len(menu_catalog.get_all_items()) if menu_catalog.is_initialized() else 0,
            "error": menu_catalog.get_last_error()
        }
    }
