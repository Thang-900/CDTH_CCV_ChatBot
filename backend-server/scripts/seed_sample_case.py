from __future__ import annotations

import os
import sys
from pathlib import Path

# 1. Đưa thư mục gốc backend-server vào sys.path và nạp file .env
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from dotenv import load_dotenv

load_dotenv(ROOT_DIR / ".env")

from database.session import SessionLocal
from models.game_models import Case, Clue, Evidence, Npc, User


def seed_sample_case() -> None:
    db = SessionLocal()
    try:
        # ========================================================
        # 1. USER MẪU
        # ========================================================
        demo_user = User(
            id="user_detective_01",
            display_name="Thám tử Tập sự",
            username="detective01",
            email="detective01@example.com",
        )
        db.merge(demo_user)

        # ========================================================
        # 2. VỤ ÁN MẪU: CÁI CHẾT TẠI TẦNG 10
        # ========================================================
        sample_case = Case(
            id="case_floor10_01",
            title="Hồ sơ vụ án: Cái chết tại tầng 10",
            summary=(
                "Lúc 22h15 đêm mưa, ông Trần Minh Khôi — Giám đốc công nghệ của công ty "
                "Aetheria — được phát hiện tử vong trong phòng làm việc riêng ở tầng 10. "
                "Cửa phòng khóa trong bằng thẻ từ, hệ thống camera hành lang bị nhiễu "
                "đúng 10 phút từ 22h00 đến 22h10. Ba người cuối cùng có mặt ở tầng 10 "
                "đều có động cơ và lời khai chưa khớp nhau."
            ),
            difficulty="medium",
            status="published",
        )
        db.merge(sample_case)
        db.flush()

        # ========================================================
        # 3. BA NGHI PHẠM (CHỈ 1 HUNG THỦ: is_culprit=True)
        # ========================================================
        npcs = [
            Npc(
                id="npc_le_hoang_nam",
                case_id=sample_case.id,
                name="Lê Hoàng Nam",
                age=34,
                occupation="Trưởng nhóm Kỹ thuật Backend",
                relation_to_victim="Cấp dưới trực tiếp, đồng sáng lập đời đầu",
                bio=(
                    "Người xây dựng kiến trúc lõi cho sản phẩm của công ty nhưng gần đây "
                    "bị ông Khôi gạt tên khỏi danh sách cổ đông trước vòng gọi vốn."
                ),
                system_prompt=(
                    "BÍ MẬT NỘI TÂM: Bạn đã lẻn vào phòng ông Khôi lúc 22h02 để sao chép "
                    "bản backup mã nguồn trên ổ cứng riêng, nhưng khi vào thì ông Khôi đã "
                    "bất tỉnh bên bàn làm việc. Vì sợ bị vu oan giết người, bạn rút thẻ từ "
                    "và lén đi thang bộ xuống tầng 8. "
                    "LỜI KHAI BAN ĐẦU: Khẳng định đã rời công ty từ 21h30 và không quay lại tầng 10. "
                    "PHẢN ỨNG: Khi bị đối chất log cửa thoát hiểm tầng 8 lúc 22h06, bạn hoảng sợ "
                    "nhưng ban đầu phủ nhận; chỉ khi bị ép mạnh mới thú nhận việc trộm mã nguồn "
                    "nhưng một mực khẳng định không hạ độc ông Khôi."
                ),
                is_culprit=False,
            ),
            Npc(
                id="npc_vu_thu_ha",
                case_id=sample_case.id,
                name="Vũ Thu Hà",
                age=29,
                occupation="Thư ký điều hành",
                relation_to_victim="Trợ lý riêng của nạn nhân suốt 4 năm",
                bio=(
                    "Nắm giữ toàn bộ lịch trình, mật khẩu két sắt tạm và các giao dịch "
                    "tài chính ngầm của ông Khôi. Luôn giữ vẻ ngoài điềm tĩnh, chuyên nghiệp."
                ),
                system_prompt=(
                    "BÍ MẬT NỘI TÂM (HUNG THỦ THỰC SỰ): Ông Khôi phát hiện bạn biển thủ 2 tỷ đồng "
                    "quỹ dự án và hẹn 22h00 tại phòng riêng để buộc bạn ký đơn nhận tội trước khi "
                    "báo công an. Lúc 22h00, bạn nhỏ thuốc độc không màu vào ly cà phê espresso "
                    "quen thuộc của ông Khôi, dùng quyền quản trị từ máy trạm thư ký ngắt camera "
                    "hành lang 10 phút, rồi khóa cửa bằng thẻ dự phòng. "
                    "LỜI KHAI BAN ĐẦU: Nói dối rằng đã mang cà phê vào lúc 21h45 rồi xuống sảnh "
                    "tầng 1 đợi đối tác, không quay lại tầng 10. "
                    "PHẢN ỨNG: Ban đầu tự tin, lịch sự, tìm cách lái nghi ngờ sang Lê Hoàng Nam. "
                    "Khi bị đưa ra lọ thuốc nhỏ mắt rỗng hoặc log ngắt camera từ máy trạm thư ký, "
                    "bạn phòng thủ gắt gao và dễ tự mâu thuẫn về mốc thời gian."
                ),
                is_culprit=True,
            ),
            Npc(
                id="npc_pham_quoc_bao",
                case_id=sample_case.id,
                name="Phạm Quốc Bảo",
                age=45,
                occupation="Nhân viên Bảo vệ trực đêm",
                relation_to_victim="Bảo vệ tòa nhà, từng bị nạn nhân kỷ luật trừ lương",
                bio=(
                    "Cựu nhân viên kỹ thuật điện, tính tình nóng nảy nhưng thẳng thắn. "
                    "Trực ca đêm tại phòng điều khiển an ninh tầng 1."
                ),
                system_prompt=(
                    "BÍ MẬT NỘI TÂM: Từ 21h55 đến 22h12, bạn bỏ vị trí trực camera ra ban công "
                    "tầng 1 hút thuốc và gọi điện cãi nhau với vợ nên không thấy camera tầng 10 bị nhiễu. "
                    "Bạn sợ bị đuổi việc nên nói dối rằng ngồi giám sát màn hình liên tục. "
                    "LỜI KHAI BAN ĐẦU: Khẳng định màn hình camera tự mất tín hiệu do sấm sét "
                    "và không ai lên tầng 10 sau 21h50. "
                    "PHẢN ỨNG: Nếu được thám tử thấu hiểu và trấn an (trust tăng), bạn sẽ thú nhận "
                    "việc bỏ trực đi hút thuốc và nhớ ra đã thoáng thấy thư ký Vũ Thu Hà đi về phía "
                    "phòng kỹ thuật mạng lúc 21h58."
                ),
                is_culprit=False,
            ),
        ]
        for npc in npcs:
            db.merge(npc)
        db.flush()

        # ========================================================
        # 4. MANH MỐI (CLUES)
        # ========================================================
        clues = [
            Clue(
                id="clue_autopsy_time",
                case_id=sample_case.id,
                title="Biên bản khám nghiệm sơ bộ",
                description=(
                    "Nạn nhân tử vong khoảng 22h00–22h10 do ngộ độc cấp tính qua đường tiêu hóa, "
                    "không có dấu hiệu giằng co vật lý."
                ),
                is_initial=True,
            ),
            Clue(
                id="clue_camera_glitch",
                case_id=sample_case.id,
                title="Nhật ký nhiễu camera hành lang",
                description=(
                    "Camera hành lang tầng 10 mất tín hiệu từ 22h00 đến 22h10. "
                    "Đây là lệnh ngắt luồng nội bộ chứ không phải sự cố mất điện."
                ),
                is_initial=True,
            ),
            Clue(
                id="clue_stairwell_log",
                case_id=sample_case.id,
                title="Nhật ký cửa thoát hiểm tầng 8",
                description=(
                    "Cảm biến cửa thoát hiểm tầng 8 ghi nhận có người mở từ phía cầu thang bộ "
                    "vào lúc 22h06 — ngay giữa khoảng thời gian camera tầng 10 bị ngắt."
                ),
                is_initial=False,
            ),
            Clue(
                id="clue_embezzlement_draft",
                case_id=sample_case.id,
                title="Bản nháp đơn tố cáo biển thủ",
                description=(
                    "Tìm thấy trong thùng rác máy tính của ông Khôi: biên bản đối soát "
                    "khoản thâm hụt 2 tỷ đồng đứng tên người duyệt chi là Vũ Thu Hà."
                ),
                is_initial=False,
            ),
        ]
        for clue in clues:
            db.merge(clue)

        # ========================================================
        # 5. VẬT CHỨNG (EVIDENCES)
        # ========================================================
        evidences = [
            Evidence(
                id="ev_espresso_cup",
                case_id=sample_case.id,
                title="Ly cà phê espresso trên bàn nạn nhân",
                description=(
                    "Xét nghiệm nhanh phát hiện dư lượng chất độc không màu hòa tan trong cà phê. "
                    "Trên quai ly chỉ có vân tay của nạn nhân và Vũ Thu Hà."
                ),
                evidence_type="forensic",
                image_url="/assets/evidences/espresso_cup.png",
            ),
            Evidence(
                id="ev_eyedrop_bottle",
                case_id=sample_case.id,
                title="Lọ dung dịch nhỏ mắt rỗng trong sọt rác pantry",
                description=(
                    "Lọ nhựa nhỏ không nhãn mác tìm thấy ở pantry tầng 10, còn sót "
                    "vài giọt dung dịch trùng khớp với chất độc trong ly cà phê."
                ),
                evidence_type="physical",
                image_url="/assets/evidences/eyedrop_bottle.png",
            ),
            Evidence(
                id="ev_admin_terminal_log",
                case_id=sample_case.id,
                title="Bản trích xuất lệnh ngắt camera từ máy trạm thư ký",
                description=(
                    "Địa chỉ MAC của máy tính tại bàn làm việc của Vũ Thu Hà đã gửi lệnh "
                    "tạm dừng dịch vụ ghi hình tầng 10 lúc 21h59:42."
                ),
                evidence_type="digital",
                image_url="/assets/evidences/terminal_log.png",
            ),
        ]
        for ev in evidences:
            db.merge(ev)

        db.commit()
        print("✅ Seed dữ liệu mẫu thành công!")
        print(f"   - User ID  : {demo_user.id}")
        print(f"   - Case ID  : {sample_case.id}")
        print(f"   - NPCs     : {[n.id for n in npcs]}")
        print(f"   - Clues    : {[c.id for c in clues]}")
        print(f"   - Evidences: {[e.id for e in evidences]}")

    except Exception as exc:
        db.rollback()
        print("❌ Lỗi khi seed dữ liệu:", exc)
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_sample_case()