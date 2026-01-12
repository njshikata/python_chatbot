"""
Food Chatbot AI - Chatbot thông minh gợi ý món ăn và phục vụ khách hàng
"""

__version__ = "2.0.0"
__author__ = "Food Chatbot Team"
__description__ = "AI-powered food recommendation and customer service chatbot"

# Import main components for easier access
from chatbot.dialogue.manager import DialogueManager
from chatbot.dialogue.memory import SessionManager
from chatbot.services.menu_catalog import menu_catalog
from chatbot.services.recommender import FoodRecommender
from chatbot.config import settings

# Initialize core components
dialogue_manager = DialogueManager()
session_manager = SessionManager()
food_recommender = FoodRecommender()

__all__ = [
    'DialogueManager',
    'SessionManager',
    'menu_catalog',
    'FoodRecommender',
    'settings',
    'dialogue_manager',
    'session_manager',
    'food_recommender'
]