import random
from typing import List, Optional
from chatbot.config import settings

class ResponsePolicy:
    def __init__(self):
        self.greetings = [
            "Chào bạn! 😊 Mình giúp gì cho bạn hôm nay?",
            "Xin chào! 👋 Bạn muốn ăn gì ạ?",
            "Chào mừng bạn đến quán! 🍽️"
        ]
        self.apologies = [
            "Mình xin lỗi vì sự bất tiện này! 🙏",
            "Rất tiếc vì trải nghiệm chưa tốt! 🙏",
        ]
        self.thank_yous = [
            "Cảm ơn bạn nhiều nhé! ❤️",
            "Rất vui được phục vụ bạn! 😊",
        ]
        self.mood_emojis = {
            "neutral": ["🙂", "👍", "👌"],
            "angry": ["😔", "😟", "🙁"],
        }

    def get_random_greeting(self) -> str:
        return random.choice(self.greetings)

    def get_random_apology(self) -> str:
        return random.choice(self.apologies)

    def get_random_thank_you(self) -> str:
        return random.choice(self.thank_yous)

    def add_emoji(self, text: str, mood: str = "neutral") -> str:
        if not settings.ENABLE_EMOJIS:
            return text
        emoji = random.choice(self.mood_emojis.get(mood, self.mood_emojis["neutral"]))
        # tránh spam emoji
        if text.strip() and text[-1] not in "🙂👍👌😔😟🙁😊❤️":
            return f"{text} {emoji}"
        return text

    def enforce_one_question(self, text: str) -> str:
        if text.count("?") <= 1:
            return text
        first = text.find("?")
        return text[:first + 1].strip()

    def validate_response_length(self, text: str) -> str:
        max_len = settings.RESPONSE_MAX_LENGTH
        if len(text) <= max_len:
            return text
        return text[: max_len - 3] + "..."

response_policy = ResponsePolicy()
