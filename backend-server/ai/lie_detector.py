from __future__ import annotations

import json
import logging

from schemas.common import to_score
from schemas.emotion import LieAnalysisResult
from .groq_client import LLMUnavailableError, call_groq_chat, get_groq_settings

logger = logging.getLogger(__name__)

_LIE_DETECTOR_PROMPT = """
Bạn là hệ thống phân tích độ chân thực lời khai trong game trinh thám.
So sánh câu trả lời vừa phát ngôn của nghi phạm với hồ sơ bí mật của nhân vật và sự thật vụ án.

Chỉ trả về JSON hợp lệ theo định dạng:
{
  "lie_detected": <true hoặc false>,
  "lie_confidence": <số thực từ 0.0 đến 1.0>,
  "lie_spans": [
    {"text": "<trích nguyên văn cụm từ nói dối hoặc lấp liếm trong câu trả lời>"}
  ],
  "lie_explanation": "<giải thích ngắn gọn 1 câu vì sao câu này đáng ngờ hoặc trung thực>"
}
Nếu nghi phạm nói thật hoặc chỉ né tránh mà không bịa đặt sai sự thật, đặt lie_detected = false và lie_spans = [].
""".strip()


class LieDetector:
    def __init__(self, model: str | None = None) -> None:
        self.model = model or get_groq_settings().evaluator_model

    def analyze_reply(
        self,
        *,
        npc_name: str,
        npc_secret_prompt: str | None,
        is_culprit: bool,
        player_question: str,
        npc_reply: str,
    ) -> tuple[LieAnalysisResult, float | None]:
        """
        Trả về (LieAnalysisResult cho schema, raw_confidence 0.0-1.0 để lưu DB).
        """
        user_prompt = (
            f"Nghi phạm: {npc_name} (Là hung thủ: {'Có' if is_culprit else 'Không'})\n"
            f"Hồ sơ bí mật: {npc_secret_prompt or 'Không có'}\n"
            f"Câu hỏi thám tử: \"{player_question}\"\n"
            f"Câu trả lời của nghi phạm: \"{npc_reply}\""
        )

        try:
            raw = call_groq_chat(
                messages=[
                    {"role": "system", "content": _LIE_DETECTOR_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                model=self.model,
                temperature=0.1,
                max_tokens=220,
                json_mode=True,
            )
            data = json.loads(raw)
            detected = bool(data.get("lie_detected", False))
            raw_conf = max(0.0, min(1.0, round(float(data.get("lie_confidence", 0.5)), 3)))
            spans = data.get("lie_spans") if isinstance(data.get("lie_spans"), list) else []
            clean_spans = [
                {"text": str(item.get("text", item))}
                for item in spans
                if (isinstance(item, dict) and item.get("text")) or isinstance(item, str)
            ]
            explanation = str(data.get("lie_explanation", "")).strip() or None

            return (
                LieAnalysisResult(
                    lie_detected=detected,
                    lie_confidence=to_score(raw_conf),
                    lie_spans=clean_spans,
                    lie_explanation=explanation,
                ),
                raw_conf,
            )
        except LLMUnavailableError:
            raise
        except Exception as exc:
            logger.warning("LieDetector parse lỗi: %s", exc)
            return (
                LieAnalysisResult(
                    lie_detected=False,
                    lie_confidence=50,
                    lie_spans=[],
                    lie_explanation="Tín hiệu giọng nói chưa đủ rõ để kết luận.",
                ),
                0.5,
            )