from __future__ import annotations

import json
import logging
from typing import Sequence

from schemas.common import AppraisalEventType
from schemas.emotion import AppraisalEvent
from .groq_client import LLMUnavailableError, call_groq_chat, get_groq_settings

logger = logging.getLogger(__name__)

_VALID_EVENT_TYPES = {item.value for item in AppraisalEventType} - {
    AppraisalEventType.UNKNOWN.value
}

_EVALUATOR_SYSTEM_PROMPT = """
Bạn là bộ phân tích sự kiện hội thoại trong game trinh thám thẩm vấn (OCC Appraisal Evaluator).
Nhiệm vụ của bạn KHÔNG phải đóng vai nhân vật, mà phân loại tác động tâm lý của lượt nói/hành động từ thám tử (người chơi) lên nghi phạm (NPC).

Chỉ trả về JSON hợp lệ theo đúng schema sau:
{
  "event_type": "<một trong các giá trị bên dưới>",
  "severity": <số thực từ 0.0 đến 1.0>,
  "directed_at_self": <true hoặc false>,
  "intentional": <true hoặc false>
}

Danh sách event_type hợp lệ:
- "neutral": Câu hỏi xã giao, trung tính, chưa tạo áp lực.
- "greeting": Chào hỏi mở đầu lịch sự.
- "empathy": Thể hiện sự thấu hiểu, đồng cảm, lắng nghe.
- "reassurance": Trấn an, hứa bảo vệ hoặc giảm bớt lo lắng cho nghi phạm.
- "agreement": Đồng tình, xác nhận lời khai của nghi phạm là hợp lý.
- "question": Hỏi thông tin sự kiện, thời gian, mối quan hệ một cách trực diện.
- "accusation": Buộc tội, nghi ngờ trực tiếp nghi phạm có liên quan đến vụ án.
- "insult": Xúc phạm, mỉa mai, hạ thấp nhân phẩm nghi phạm.
- "threat": Đe dọa hậu quả pháp lý, ép cung, dọa nạt.
- "contradiction": Chỉ ra điểm mâu thuẫn rõ ràng trong lời khai trước đó của nghi phạm.
- "clue_confront": Dùng manh mối để chất vấn nghi phạm.
- "evidence_confront": Xuất trình vật chứng cụ thể để đối chất trực diện.

Quy tắc chấm severity (0.0 - 1.0):
- 0.1 - 0.3: Nhẹ nhàng, thăm dò.
- 0.4 - 0.6: Rõ ràng, có trọng lượng.
- 0.7 - 1.0: Gay gắt, trực diện, hoặc xuất trình bằng chứng/mâu thuẫn chí mạng.
""".strip()


class AppraisalEvaluator:
    def __init__(self, model: str | None = None) -> None:
        self.model = model or get_groq_settings().evaluator_model

    @staticmethod
    def _fallback_neutral() -> AppraisalEvent:
        return AppraisalEvent(
            event_type=AppraisalEventType.NEUTRAL,
            severity=0.1,
            directed_at_self=True,
            intentional=False,
        )

    def evaluate(
        self,
        *,
        npc_name: str,
        player_message: str,
        recent_context: Sequence[str] = (),
        presented_clue_title: str | None = None,
        presented_evidence_title: str | None = None,
    ) -> AppraisalEvent:
        context_block = (
            "\n".join(recent_context[-4:])
            if recent_context
            else "(Chưa có lịch sử hội thoại trước đó)"
        )

        action_note = ""
        if presented_evidence_title:
            action_note = f"\n[Hành động kèm theo]: Thám tử xuất trình vật chứng '{presented_evidence_title}'."
        elif presented_clue_title:
            action_note = f"\n[Hành động kèm theo]: Thám tử đưa ra manh mối '{presented_clue_title}' để đối chất."

        user_prompt = (
            f"Nghi phạm đang bị thẩm vấn: {npc_name}\n"
            f"Ngữ cảnh gần nhất:\n{context_block}\n"
            f"{action_note}\n"
            f"Lời nói hiện tại của thám tử: \"{player_message}\""
        )

        try:
            raw_json = call_groq_chat(
                messages=[
                    {"role": "system", "content": _EVALUATOR_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                model=self.model,
                temperature=0.1,
                max_tokens=160,
                json_mode=True,
            )
            return self._parse_event(
                raw_json,
                has_clue=bool(presented_clue_title),
                has_evidence=bool(presented_evidence_title),
            )
        except LLMUnavailableError:
            # Nếu LLM đang lỗi mạng/key thì ném tiếp để service trả HTTP 503
            raise
        except Exception as exc:
            logger.warning("AppraisalEvaluator fallback về neutral do lỗi: %s", exc)
            return self._fallback_neutral()

    def _parse_event(
        self,
        raw_json: str,
        *,
        has_clue: bool,
        has_evidence: bool,
    ) -> AppraisalEvent:
        try:
            data = json.loads(raw_json)
        except json.JSONDecodeError:
            logger.warning("AppraisalEvaluator nhận JSON lỗi: %s", raw_json)
            return self._fallback_neutral()

        raw_type = str(data.get("event_type", "neutral")).strip().lower()
        if raw_type not in _VALID_EVENT_TYPES:
            if has_evidence:
                raw_type = AppraisalEventType.EVIDENCE_CONFRONT.value
            elif has_clue:
                raw_type = AppraisalEventType.CLUE_CONFRONT.value
            else:
                raw_type = AppraisalEventType.NEUTRAL.value

        try:
            severity = float(data.get("severity", 0.2))
        except (TypeError, ValueError):
            severity = 0.2
        severity = max(0.0, min(1.0, round(severity, 3)))

        directed_at_self = bool(data.get("directed_at_self", True))
        intentional = bool(data.get("intentional", has_clue or has_evidence))

        return AppraisalEvent(
            event_type=AppraisalEventType(raw_type),
            severity=severity,
            directed_at_self=directed_at_self,
            intentional=intentional,
        )