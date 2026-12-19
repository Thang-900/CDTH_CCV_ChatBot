from __future__ import annotations

from typing import Literal, Sequence

from schemas.common import EmotionType
from schemas.emotion import AppraisalEvent, NpcPsychState
from .groq_client import call_groq_chat, get_groq_settings

_FIRST_PERSON_EMOTION_GUIDES: dict[EmotionType, str] = {
    EmotionType.CALM: "Bạn đang giữ được sự điềm tĩnh, trả lời mạch lạc, kiểm soát tốt biểu cảm.",
    EmotionType.TRUSTING: "Bạn cảm thấy thám tử đáng tin và biết lắng nghe, nên sẵn sàng cởi mở và chia sẻ thêm chi tiết hơn.",
    EmotionType.NERVOUS: "Bạn bắt đầu bồn chồn, thỉnh thoảng ngập ngừng hoặc giải thích hơi dài dòng để che giấu sự bất an.",
    EmotionType.STRESSED: "Đầu óc bạn căng như dây đàn, mất kiên nhẫn, câu trả lời ngắn gọn, gắt gỏng và dễ buột miệng sơ hở.",
    EmotionType.FEARFUL: "Bạn đang sợ hãi và lo cho an toàn/tương lai của mình, giọng điệu dè chừng, né tránh ánh nhìn hoặc do dự trước khi nói.",
    EmotionType.DEFENSIVE: "Bạn đang xù lông phòng vệ, phủ nhận quyết liệt, tìm cách đổ lỗi hoặc bắt bẻ ngược lại câu hỏi của thám tử.",
    EmotionType.CONFIDENT: "Bạn rất tự tin rằng mình nắm thế chủ động, trả lời dứt khoát, thậm chí hơi thách thức.",
    EmotionType.ANGRY: "Bạn đang tức giận vì cảm thấy bị xúc phạm hoặc dồn ép vô lý, lời nói sắc lạnh và thiếu hợp tác.",
    EmotionType.GUILTY: "Cảm giác tội lỗi đè nặng khiến bạn chùng xuống, giọng nói nặng nề và khó giữ vẻ ngoài cứng cỏi.",
    EmotionType.BREAKING: "Tâm lý của bạn gần như sụp đổ trước áp lực; bạn hoảng loạn, lúng túng tự mâu thuẫn hoặc sắp không thể che giấu thêm nữa.",
}


class DialogueGenerator:
    def __init__(self, model: str | None = None) -> None:
        self.model = model or get_groq_settings().dialogue_model

    def build_system_prompt(
        self,
        *,
        npc_name: str,
        occupation: str | None,
        relation_to_victim: str | None,
        bio: str | None,
        base_system_prompt: str | None,
        is_culprit: bool,
        psych_state: NpcPsychState,
        appraisal_event: AppraisalEvent,
        language: Literal["vi", "en"] = "vi",
        presented_clue: tuple[str, str | None] | None = None,
        presented_evidence: tuple[str, str | None] | None = None,
    ) -> str:
        # 1. Lấy tối đa 2 trục cảm xúc mạnh nhất (> 35) để mô tả trải nghiệm ngôi thứ nhất
        sorted_dims = sorted(
            psych_state.dimensions,
            key=lambda d: d.intensity,
            reverse=True,
        )
        top_guides: list[str] = []
        for dim in sorted_dims[:2]:
            if dim.intensity >= 35:
                guide = _FIRST_PERSON_EMOTION_GUIDES.get(EmotionType(dim.name))
                if guide:
                    top_guides.append(f"- ({dim.name}: {dim.intensity}/100) {guide}")

        if not top_guides:
            top_guides.append(f"- {_FIRST_PERSON_EMOTION_GUIDES[EmotionType.CALM]}")

        # 2. Tổng hợp chỉ dẫn hành vi từ 5 trục tâm lý
        coop_instruction = (
            "Bạn đang tương đối hợp tác, có thể cung cấp thông tin hữu ích nếu được hỏi đúng trọng tâm."
            if psych_state.is_cooperating
            else "Bạn đang dè chừng hoặc kháng cự, không dễ dàng tiết lộ thông tin bất lợi cho bản thân."
        )

        culprit_rule = (
            "VAI TRÒ BÍ MẬT: Bạn CHÍNH LÀ HUNG THỦ. Tuyệt đối không nhận tội dễ dàng; chỉ lộ sơ hở hoặc dao động mạnh khi bị đối chất bằng bằng chứng/mâu thuẫn trực tiếp và tâm lý suy sụp (stress >= 85)."
            if is_culprit
            else "VAI TRÒ BÍ MẬT: Bạn KHÔNG PHẢI hung thủ, nhưng bạn có thể có bí mật riêng hoặc ác cảm cá nhân khiến bạn phòng thủ."
        )

        confrontation_block = ""
        if presented_evidence is not None:
            ev_title, ev_desc = presented_evidence
            confrontation_block = (
                f"\n[TÌNH HUỐNG ĐỐI CHẤT BẰNG CHỨNG]: Thám tử vừa đặt vật chứng '{ev_title}' "
                f"({ev_desc or 'không có mô tả thêm'}) trước mặt bạn. Hãy phản ứng trực tiếp với vật chứng này theo đúng trạng thái tâm lý hiện tại."
            )
        elif presented_clue is not None:
            clue_title, clue_desc = presented_clue
            confrontation_block = (
                f"\n[TÌNH HUỐNG ĐỐI CHẤT MANH MỐI]: Thám tử vừa nhắc tới manh mối '{clue_title}' "
                f"({clue_desc or 'không có mô tả thêm'}). Hãy phản ứng trực tiếp với thông tin này."
            )

        lang_rule = (
            "Trả lời hoàn toàn bằng tiếng Việt tự nhiên, đúng khẩu khí nhân vật, dài khoảng 2–4 câu (trừ khi bị dồn ép giải thích dài)."
            if language == "vi"
            else "Respond completely in natural English matching the character's voice, around 2–4 sentences."
        )

        return (
            f"Bạn đang nhập vai nhân vật '{npc_name}' trong một cuộc thẩm vấn trinh thám.\n"
            f"- Nghề nghiệp: {occupation or 'Không rõ'}\n"
            f"- Quan hệ với nạn nhân: {relation_to_victim or 'Không rõ'}\n"
            f"- Tiểu sử công khai: {bio or 'Không có'}\n"
            f"- Hồ sơ nội tâm & bí mật nhân vật:\n{base_system_prompt or 'Giữ đúng tính cách nghi phạm.'}\n"
            f"- {culprit_rule}\n\n"
            f"TRẠNG THÁI CẢM XÚC HIỆN TẠI:\n"
            f"Trust={psych_state.trust}/100, Stress={psych_state.stress}/100, "
            f"Fear={psych_state.fear}/100, Confidence={psych_state.confidence}/100, "
            f"Defensiveness={psych_state.defensiveness}/100.\n"
            f"Cảm xúc chủ đạo: {psych_state.dominant_emotion} ({psych_state.dominant_intensity}/100).\n"
            f"Trải nghiệm nội tâm lúc này:\n" + "\n".join(top_guides) + "\n"
            f"Thái độ hợp tác: {coop_instruction}\n"
            f"Tác động vừa nhận từ thám tử: sự kiện '{appraisal_event.event_type}' (mức độ {appraisal_event.severity:.2f})."
            f"{confrontation_block}\n\n"
            f"QUY TẮC NHẬP VAI:\n"
            f"1. Không bao giờ thoát vai, không nhắc tới điểm số tâm lý hay hệ thống AI.\n"
            f"2. Không viết hành động trong dấu ngoặc đơn/dấu sao quá dài; tập trung vào lời thoại trực tiếp.\n"
            f"3. {lang_rule}"
        )

    def generate_reply(
        self,
        *,
        system_prompt: str,
        history_messages: Sequence[dict[str, str]],
        player_message: str,
    ) -> str:
        messages: list[dict[str, str]] = [
            {"role": "system", "content": system_prompt},
            *history_messages[-12:],  # Giữ 12 tin nhắn gần nhất để tránh tràn context
            {"role": "user", "content": player_message},
        ]

        # Tăng nhẹ temperature khi stress cao để lời thoại có độ dao động tự nhiên
        return call_groq_chat(
            messages=messages,
            model=self.model,
            temperature=0.75,
            max_tokens=320,
            json_mode=False,
        )