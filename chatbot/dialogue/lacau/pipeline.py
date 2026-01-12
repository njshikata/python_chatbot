# chatbot/dialogue/lacau/pipeline.py
from typing import Dict, List, Protocol
from chatbot.schema import SessionState


class PostProcessPolicy(Protocol):
    def apply(self, result: Dict, user_text: str, session: SessionState) -> Dict:
        ...


class PostProcessPipeline:
    def __init__(self, policies: List[PostProcessPolicy]):
        self.policies = policies or []

    def run(self, result: Dict, user_text: str, session: SessionState) -> Dict:
        out = result
        for p in self.policies:
            out = p.apply(out, user_text=user_text, session=session)
        return out


__all__ = ["PostProcessPipeline", "PostProcessPolicy"]
