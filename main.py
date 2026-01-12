from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import logging
from contextlib import asynccontextmanager

from chatbot.api.communicate import router as communicate_router
from chatbot.api.health import router as health_router
from chatbot.config import settings
from chatbot.services.menu_catalog import menu_catalog

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # -----------------
    # STARTUP
    # -----------------
    logger.info("=" * 50)
    logger.info("🚀 Starting Food Chatbot AI")
    logger.info(f"📡 Spring Boot URL: {settings.SPRING_BASE_URL}")
    logger.info("=" * 50)

    logger.info("🔄 Loading menu from Spring Boot...")
    ok = await menu_catalog.initialize()
    if ok:
        try:
            logger.info(f"✅ Menu loaded: {len(menu_catalog.get_all_items())} items")
        except Exception:
            logger.info("✅ Menu loaded.")
    else:
        logger.error(f"❌ FAILED to load menu: {menu_catalog.get_last_error()}")

    yield

    # -----------------
    # SHUTDOWN (optional)
    # -----------------
    logger.info("🛑 Shutting down Food Chatbot AI")


app = FastAPI(
    title="Food Chatbot AI",
    description="Chatbot thông minh gợi ý món ăn và xử lý order tại quán",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(communicate_router)


@app.get("/")
async def root():
    return {
        "service": "Food Chatbot AI",
        "version": "2.0.0",
        "status": "running",
        "menu_initialized": menu_catalog.is_initialized(),
        "spring_boot": settings.SPRING_BASE_URL,
    }


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Chatbot-Version"] = "2.0.0"
    response.headers["X-Spring-Backend"] = settings.SPRING_BASE_URL
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response
