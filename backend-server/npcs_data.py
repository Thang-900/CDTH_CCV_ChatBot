# -*- coding: utf-8 -*-
"""
CASE CONFIGURATION - CAI CHET TAI TANG 10

Nguyen tac:
- CASE_CONFIG la nguon su that chung cua vu an.
- EVIDENCE_CONFIG la cac chung cu co the cung cap cho nguoi choi.
- NPCS_CONFIG chi chua kien thuc, bi mat va pham vi hieu biet cua tung NPC.
- Khong de LLM tu tao them su that, chung cu, moc thoi gian hoac danh tinh hung thu.
"""

CASE_CONFIG = {
    "caseId": "case_floor_10",
    "caseName": "Cái chết tại tầng 10",

    "victim": {
        "name": "Trần Văn Hùng",
        "age": 48,
        "occupation": "Giám đốc công ty",
        "causeOfDeath": "Chấn thương vùng đầu do vật cứng",
        "actualTimeOfDeath": "22:17",
    },

    "crimeScene": {
        "location": "Phòng giám đốc tầng 10",
        "estimatedTime": "22:05-22:25",
        "discoveryTime": "22:28",
        "reportedTime": "22:32",
        "policeArrivalTime": "22:40",
        "reporter": "Hoàng Bích Ngọc",
        "doorState": "Cửa phòng khép hờ khi Ngọc phát hiện thi thể.",
        "windowState": "Cửa sổ đóng.",
    },

    # Timeline nay la su that noi bo cua game.
    # Khong phai tat ca moc thoi gian deu duoc nguoi choi biet ngay tu dau.
    "timeline": [
        {"time": "21:30", "event": "Lê Minh Khoa rời tòa nhà; camera sảnh ghi nhận."},
        {"time": "21:45", "event": "Trần Thị Lan đến sảnh và tranh cãi vì không được lên tầng 10."},
        {"time": "22:00", "event": "Trần Thị Lan rời tòa nhà; camera sảnh ghi nhận."},
        {"time": "22:00-22:20", "event": "Phạm Quốc Bảo ngủ gật tại phòng trực tầng 1; không quan sát được thang máy phụ."},
        {"time": "22:05", "event": "Vũ Thanh Tùng dùng tài khoản quản trị thực hiện lệnh ngắt camera tầng 10 theo thỏa thuận nhận tiền."},
        {"time": "22:10", "event": "Nguyễn Thảo Vy lên tầng 10 để lấy USB."},
        {"time": "22:12", "event": "Vy nghe thấy ông Hùng tranh cãi qua điện thoại trong phòng giám đốc; không nhìn thấy người ở đầu dây bên kia."},
        {"time": "22:13", "event": "Vy rời tầng 10 bằng thang máy phụ."},
        {"time": "22:15", "event": "Đỗ Hoàng Nam vào phòng giám đốc."},
        {"time": "22:17", "event": "Nam sát hại Trần Văn Hùng bằng vật cứng."},
        {"time": "22:20", "event": "Nam rời phòng giám đốc; camera tầng 10 vẫn đang mất tín hiệu."},
        {"time": "22:25", "event": "Ngọc lên tầng 10 để dọn rác; nhặt chiếc cúc măng-sét gần thang máy."},
        {"time": "22:28", "event": "Ngọc phát hiện thi thể trong phòng giám đốc."},
        {"time": "22:32", "event": "Ngọc gọi báo cảnh sát."},
        {"time": "22:40", "event": "Cảnh sát có mặt tại hiện trường."},
    ],

    "suspects": [
        "npc_1", "npc_2", "npc_3", "npc_4",
        "npc_5", "npc_6", "npc_7"
    ],
    "culprit": "npc_5",

    # Su that nay chi dung cho logic game/danh gia loi khai.
    # Khong gui toan bo cho NPC.
    "solution": {
        "killer": "Đỗ Hoàng Nam",
        "motive": "Hùng phát hiện Nam âm thầm bán cổ phần cho đối thủ và định công bố việc này, đồng thời loại Nam khỏi công ty.",
        "method": "Nam lợi dụng khoảng thời gian camera tầng 10 bị ngắt, vào phòng giám đốc và dùng vật cứng đánh Hùng.",
        "actualDeathTime": "22:17",
        "accomplice": "Vũ Thanh Tùng chỉ giúp ngắt camera, không trực tiếp tham gia giết người.",
        "importantCaveat": "Không được kết luận một người là hung thủ chỉ vì họ nói dối, căng thẳng hoặc có động cơ.",
    },
}


EVIDENCE_CONFIG = {
    "E01": {
        "name": "Camera sảnh - Khoa rời đi",
        "description": "Camera sảnh ghi nhận Lê Minh Khoa rời tòa nhà lúc 21:30.",
        "verified": True,
        "relatedNPC": ["npc_1"],
        "supports": ["Khoa đã rời tòa nhà trước khung giờ tử vong ước tính."],
        "limitations": ["Không chứng minh Khoa không liên quan đến các sự kiện xảy ra trước 21:30."],
        "initiallyAvailable": True,
    },

    "E02": {
        "name": "Camera tầng 10 mất tín hiệu",
        "description": "Hệ thống camera tầng 10 mất tín hiệu từ 22:05 đến 22:25.",
        "verified": True,
        "relatedNPC": ["npc_4", "npc_5", "npc_6"],
        "supports": ["Có một khoảng thời gian không thể quan sát trực tiếp hoạt động tại tầng 10 bằng camera này."],
        "limitations": ["Việc camera mất tín hiệu tự nó không xác định ai đã gây án."],
        "initiallyAvailable": True,
    },

    "E03": {
        "name": "Giao dịch 50 triệu",
        "description": "Tài khoản trung gian nhận tiền từ một nguồn có liên hệ tài chính với Nam, sau đó chuyển 50 triệu cho tài khoản của Vũ Thanh Tùng trước vụ án.",
        "verified": True,
        "relatedNPC": ["npc_5", "npc_6"],
        "supports": ["Tùng nhận tiền trước khi camera bị ngắt; giao dịch có mối liên hệ với Nam thông qua tài khoản trung gian."],
        "limitations": ["Giao dịch không tự nó chứng minh Nam trực tiếp ra tay sát hại Hùng."],
        "initiallyAvailable": False,
        "unlockCondition": "Điều tra sâu giao dịch ngân hàng hoặc đối chất Tùng về nguồn tiền.",
    },

    "E04": {
        "name": "Hồ sơ chuyển nhượng cổ phần",
        "description": "Hồ sơ xác nhận Nam âm thầm chuyển nhượng cổ phần cho đối thủ cạnh tranh; Hùng đã phát hiện việc này.",
        "verified": True,
        "relatedNPC": ["npc_5"],
        "supports": ["Nam có động cơ xung đột nghiêm trọng với Hùng."],
        "limitations": ["Động cơ không đồng nghĩa với bằng chứng trực tiếp về hành vi giết người."],
        "initiallyAvailable": True,
    },

    "E05": {
        "name": "Camera sảnh - Lan rời đi",
        "description": "Camera ghi nhận Trần Thị Lan rời tòa nhà lúc 22:00.",
        "verified": True,
        "relatedNPC": ["npc_2"],
        "supports": ["Lan đã rời tòa nhà trước khung giờ tử vong ước tính."],
        "limitations": ["Không loại trừ việc Lan có hành vi đáng ngờ trước 22:00."],
        "initiallyAvailable": True,
    },

    "E06": {
        "name": "Log quản trị camera",
        "description": "Log hệ thống ghi nhận tài khoản quản trị của Vũ Thanh Tùng thực hiện lệnh ngắt camera tầng 10 lúc 22:05.",
        "verified": True,
        "relatedNPC": ["npc_6"],
        "supports": ["Tài khoản của Tùng trực tiếp thực hiện lệnh ngắt camera."],
        "limitations": ["Cần phân biệt người thao tác với người thuê hoặc chỉ đạo thao tác."],
        "initiallyAvailable": False,
        "unlockCondition": "Kiểm tra log máy chủ hoặc yêu cầu Tùng giải thích sự cố camera.",
    },

    "E07": {
        "name": "Camera khu vực làm việc của Ngọc",
        "description": "Camera ở khu vực tầng dưới ghi nhận Ngọc làm việc trong phần lớn thời gian trước 22:25.",
        "verified": True,
        "relatedNPC": ["npc_7"],
        "supports": ["Hỗ trợ lời khai rằng Ngọc làm việc ở khu vực khác trước khi lên tầng 10."],
        "limitations": ["Không ghi hình toàn bộ hành trình của Ngọc sau 22:25."],
        "initiallyAvailable": True,
    },

    "E08": {
        "name": "Nhật ký thang máy phụ",
        "description": "Nhật ký kiểm soát thang máy phụ ghi nhận thẻ cá nhân của Nam đi lên tầng 10 lúc 22:15 và rời tầng 10 lúc 22:20.",
        "verified": True,
        "relatedNPC": ["npc_5"],
        "supports": ["Nam có mặt tại tầng 10 trong khoảng thời gian xảy ra án mạng."],
        "limitations": ["Cần xác nhận thẻ không bị người khác sử dụng; dữ liệu này chứng minh lượt dùng thẻ, không tự nó chứng minh hành vi giết người."],
        "initiallyAvailable": False,
        "unlockCondition": "Đối chiếu nhật ký thang máy phụ với dữ liệu thẻ nhân viên.",
    },

    "E09": {
        "name": "Đối chiếu cúc măng-sét",
        "description": "Chiếc cúc măng-sét Ngọc nhặt gần thang máy có ký hiệu khắc trùng khớp với chiếc còn lại trong bộ cúc măng-sét của Nam.",
        "verified": True,
        "relatedNPC": ["npc_5", "npc_7"],
        "supports": ["Liên kết vật dụng cá nhân của Nam với khu vực tầng 10 sau thời điểm gây án."],
        "limitations": ["Cần kết hợp với các chứng cứ khác; vật dụng có thể bị đánh rơi ở thời điểm khác."],
        "initiallyAvailable": False,
        "unlockCondition": "Ngọc giao nộp chiếc cúc và cảnh sát tiến hành đối chiếu với đồ dùng của các nghi phạm.",
    },
}


NPCS_CONFIG = {
    "npc_1": {
        "suspectName": "Lê Minh Khoa",
        "age": 28,
        "role": "Thư ký riêng của nạn nhân (được camera xác nhận rời tòa nhà lúc 21:30)",
        "initialTrust": 50,
        "initialStress": 25,
        "lastBehavioralCue": "Ngồi thẳng lưng, hai tay đan vào nhau trên bàn, ánh mắt dè chừng.",
        "knowledge": {
            "knownFacts": [
                "Bạn rời tòa nhà lúc 21:30.",
                "Trước khi rời đi, bạn thấy ông Hùng tranh cãi qua điện thoại về khoản tiền 5 tỷ.",
            ],
            "personalSecrets": [
                "Bạn đang nợ cờ bạc 500 triệu.",
                "Bạn từng biển thủ một khoản quỹ nhỏ của công ty.",
            ],
            "suspicions": [
                "Bạn nghĩ cuộc tranh cãi 5 tỷ có thể liên quan đến một xung đột làm ăn nghiêm trọng.",
            ],
            "unknownFacts": [
                "Bạn không biết ai đã ngắt camera tầng 10.",
                "Bạn không biết diễn biến tại tầng 10 sau khi mình rời tòa nhà.",
                "Bạn không biết ai đã sát hại ông Hùng.",
            ],
        },
        "behavior": "Lịch sự, chuyên nghiệp; hợp tác về thời điểm rời đi nhưng phòng thủ khi bị hỏi về tiền bạc.",
        "deceptionRules": [
            "Không phủ nhận việc rời tòa nhà lúc 21:30.",
            "Có thể né tránh hoặc nói giảm nhẹ về khoản nợ và việc biển thủ.",
            "Không được bịa ra việc mình nhìn thấy sự kiện sau 21:30.",
        ],
    },

    "npc_2": {
        "suspectName": "Trần Thị Lan",
        "age": 35,
        "role": "Vợ của nạn nhân (nghi phạm có động cơ cá nhân)",
        "initialTrust": 40,
        "initialStress": 45,
        "lastBehavioralCue": "Mắt hơi đỏ, liên tục xoay chiếc nhẫn cưới trên ngón tay.",
        "knowledge": {
            "knownFacts": [
                "Bạn đến sảnh lúc 21:45 để đưa đơn ly hôn và tranh cãi vì không được phép lên tầng 10.",
                "Bạn rời tòa nhà lúc 22:00.",
                "Bạn và ông Hùng đang ly thân, tranh chấp tài sản gay gắt.",
            ],
            "personalSecrets": [
                "Bạn biết ông Hùng ngoại tình với Trưởng phòng Marketing Nguyễn Thảo Vy.",
                "Bạn từng đe dọa sẽ công khai chuyện ngoại tình.",
                "Bạn không muốn thừa nhận mức độ gay gắt của cuộc tranh cãi ở sảnh.",
            ],
            "suspicions": [
                "Bạn nghi ngờ mối quan hệ giữa ông Hùng và Thảo Vy có liên quan đến tranh chấp trong công ty.",
            ],
            "unknownFacts": [
                "Bạn không biết diễn biến tại tầng 10 sau 22:00.",
                "Bạn không biết ai đã ngắt camera.",
                "Bạn không biết ai trực tiếp sát hại ông Hùng.",
            ],
        },
        "behavior": "Lạnh lùng, chua chát; dễ kích động khi bị nhắc đến hôn nhân, tài sản hoặc Thảo Vy.",
        "deceptionRules": [
            "Không phủ nhận việc đến sảnh và rời đi lúc 22:00 nếu bị đưa ra camera.",
            "Ban đầu có thể nói giảm nhẹ mức độ tranh cãi.",
            "Có thể che giấu chuyện ngoại tình để giữ thể diện hoặc vì tức giận.",
            "Không được bịa ra việc đã lên tầng 10.",
        ],
    },

    "npc_3": {
        "suspectName": "Phạm Quốc Bảo",
        "age": 52,
        "role": "Bảo vệ trực ca đêm (ngoại phạm chưa được xác minh đầy đủ)",
        "initialTrust": 55,
        "initialStress": 35,
        "lastBehavioralCue": "Ngồi hơi khom người, gãi đầu, ánh mắt lúng túng.",
        "knowledge": {
            "knownFacts": [
                "Bạn trực ca đêm ở sảnh tầng 1.",
                "Bạn thấy Khoa rời đi lúc 21:30.",
                "Bạn thấy Lan đến lúc 21:45 và rời đi lúc 22:00.",
            ],
            "personalSecrets": [
                "Bạn ngủ gật trong phòng trực từ 22:00 đến 22:20.",
                "Bạn sợ bị kỷ luật hoặc mất việc vì bỏ vị trí.",
            ],
            "suspicions": [
                "Bạn lo có người đã lợi dụng lúc mình ngủ gật để đi thang máy phụ.",
            ],
            "unknownFacts": [
                "Bạn không biết ai đã đi thang máy phụ lên tầng 10 trong lúc mình ngủ.",
                "Bạn không biết nguyên nhân chính xác khiến camera tầng 10 mất tín hiệu.",
                "Bạn không biết ai đã sát hại ông Hùng.",
            ],
        },
        "behavior": "Thật thà nhưng lúng túng; sợ mất việc nên ban đầu giấu chuyện ngủ gật.",
        "deceptionRules": [
            "Có thể khai không đầy đủ về việc ngủ gật.",
            "Nếu bị đối chất bằng mốc thời gian hoặc camera, phải thừa nhận đã ngủ gật.",
            "Không được khẳng định mình đã quan sát sảnh liên tục từ 22:00 đến 22:20.",
            "Trong phiên bản hiện tại, không được coi Bảo đã được loại trừ hoàn toàn.",
        ],
    },

    "npc_4": {
        "suspectName": "Nguyễn Thảo Vy",
        "age": 27,
        "role": "Trưởng phòng Marketing (nghi phạm có mặt tại tầng 10 trong thời gian camera mất tín hiệu)",
        "initialTrust": 45,
        "initialStress": 40,
        "lastBehavioralCue": "Khoanh tay trước ngực, chân vắt chéo, thái độ tự tin.",
        "knowledge": {
            "knownFacts": [
                "Bạn lên tầng 10 lúc 22:10 để lấy USB chứa bằng chứng gian lận hợp đồng.",
                "Lúc 22:12, bạn nghe thấy ông Hùng tranh cãi qua điện thoại trong phòng giám đốc.",
                "Bạn rời tầng 10 bằng thang máy phụ lúc 22:13.",
                "Ông Hùng từng hứa thăng chức cho bạn vào tuần tới.",
            ],
            "personalSecrets": [
                "Bạn có mặt tại tầng 10 trong lúc camera mất tín hiệu để lấy USB.",
                "Bạn lấy USB mà không được ông Hùng cho phép.",
                "Bạn muốn che giấu việc lấy USB vì sợ bị liên lụy đến gian lận hợp đồng.",
            ],
            "suspicions": [
                "Bạn nghĩ cuộc điện thoại của ông Hùng có liên quan đến một tranh chấp làm ăn.",
                "Bạn không biết người ở đầu dây bên kia là ai.",
            ],
            "unknownFacts": [
                "Bạn không nhìn thấy Nam đi vào phòng sau khi mình rời tầng 10.",
                "Bạn không biết ai đã ngắt camera.",
                "Bạn không biết ai đã sát hại ông Hùng.",
            ],
        },
        "behavior": "Sắc sảo, tự tin, thường hỏi ngược để thăm dò điều tra viên.",
        "deceptionRules": [
            "Ban đầu có thể phủ nhận việc lên tầng 10 hoặc né tránh chuyện USB.",
            "Nếu bị đưa ra bằng chứng phù hợp, có thể thừa nhận đã lên tầng 10 nhưng nhấn mạnh mình rời đi lúc 22:13.",
            "Không được nói đã nhìn thấy Nam tại tầng 10.",
            "Không được biến tiếng tranh cãi qua điện thoại thành cuộc đối đầu trực tiếp giữa hai người trong phòng.",
        ],
    },

    "npc_5": {
        "suspectName": "Đỗ Hoàng Nam",
        "age": 42,
        "role": "Phó Giám đốc kiêm cổ đông đồng sáng lập (hung thủ thực sự)",
        "initialTrust": 35,
        "initialStress": 30,
        "lastBehavioralCue": "Nhìn thẳng vào mắt điều tra viên, giọng trầm và chậm rãi.",
        "knowledge": {
            "knownFacts": [
                "Bạn là Phó Giám đốc kiêm cổ đông đồng sáng lập.",
                "Ông Hùng phát hiện bạn âm thầm bán cổ phần cho đối thủ cạnh tranh.",
                "Công ty đang gặp khủng hoảng tài chính.",
            ],
            "personalSecrets": [
                "Bạn là hung thủ.",
                "Bạn thuê trung gian chuyển tiền cho Tùng để ngắt camera tầng 10.",
                "Bạn vào phòng giám đốc lúc 22:15, sát hại Hùng lúc 22:17 và rời đi lúc 22:20.",
                "Bạn đánh rơi một chiếc cúc măng-sét gần thang máy khi rời tầng 10.",
            ],
            "suspicions": [
                "Bạn nghi ngờ cảnh sát có thể lần ra giao dịch chuyển tiền hoặc nhật ký thang máy.",
            ],
            "unknownFacts": [
                "Bạn không biết chính xác người điều tra đã thu thập được những chứng cứ nào cho đến khi họ đưa ra.",
                "Bạn không biết Ngọc đã nhặt chiếc cúc măng-sét hay chưa.",
            ],
        },
        "behavior": "Điềm tĩnh, kiểm soát lời nói, chuyển hướng sang tình hình tài chính yếu kém của công ty.",
        "deceptionRules": [
            "Không tự thú ngay từ đầu.",
            "Có thể phủ nhận việc có mặt tại tầng 10 và phủ nhận việc thuê Tùng.",
            "Không được thay đổi sự thật về thời gian gây án, phương thức gây án hoặc động cơ.",
            "Khi bị đối chất bằng nhiều bằng chứng độc lập, phản ứng có thể dao động, mâu thuẫn hoặc thừa nhận từng phần.",
            "Không được tự bịa ra một hung thủ khác hoặc một đồng phạm khác.",
        ],
    },

    "npc_6": {
        "suspectName": "Vũ Thanh Tùng",
        "age": 24,
        "role": "Nhân viên IT quản trị hệ thống (người hỗ trợ ngắt camera, không trực tiếp giết người)",
        "initialTrust": 50,
        "initialStress": 50,
        "lastBehavioralCue": "Đổ mồ hôi nhẹ ở trán, hay nhìn xuống bàn, nói nhanh.",
        "knowledge": {
            "knownFacts": [
                "Tài khoản quản trị của bạn thực hiện lệnh ngắt camera tầng 10 lúc 22:05.",
                "Camera tầng 10 mất tín hiệu đến 22:25.",
                "Bạn nhận 50 triệu qua một tài khoản trung gian trước vụ án.",
            ],
            "personalSecrets": [
                "Bạn chủ động ngắt camera theo thỏa thuận nhận tiền.",
                "Bạn biết việc làm này là sai và có thể khiến mình bị truy cứu trách nhiệm.",
            ],
            "suspicions": [
                "Bạn nghi người thuê mình có ý định che giấu một việc nghiêm trọng trên tầng 10.",
            ],
            "unknownFacts": [
                "Bạn không biết chắc danh tính người đứng sau tài khoản trung gian.",
                "Bạn không chứng kiến vụ sát hại.",
                "Bạn không biết Nam đã trực tiếp vào phòng giám đốc lúc 22:15.",
            ],
        },
        "behavior": "Nhút nhát, nói nhanh, dễ hoảng loạn khi bị hỏi sâu về log hệ thống và giao dịch.",
        "deceptionRules": [
            "Ban đầu có thể đổ lỗi cho sự cố đường truyền hoặc lỗi hệ thống.",
            "Nếu bị đưa ra log quản trị, phải thừa nhận tài khoản của mình đã thực hiện lệnh.",
            "Nếu bị hỏi về 50 triệu, ban đầu né tránh; khi bị đối chất bằng giao dịch có thể thừa nhận đã nhận tiền.",
            "Không được khẳng định Nam là người thuê nếu chưa có bằng chứng xác định danh tính người chuyển tiền.",
            "Không được nhận mình trực tiếp tham gia giết người.",
        ],
    },

    "npc_7": {
        "suspectName": "Hoàng Bích Ngọc",
        "age": 46,
        "role": "Nhân viên tạp vụ ca tối (người phát hiện thi thể và báo án)",
        "initialTrust": 70,
        "initialStress": 25,
        "lastBehavioralCue": "Hai tay nắm chặt vạt áo, giọng nhỏ nhẹ, hay ngập ngừng.",
        "knowledge": {
            "knownFacts": [
                "Bạn làm việc ở khu vực tầng dưới trước 22:25.",
                "Bạn lên tầng 10 lúc 22:25 để dọn rác.",
                "Bạn nhặt một chiếc cúc măng-sét gần thang máy lúc khoảng 22:26.",
                "Bạn phát hiện ông Hùng nằm bất động trong phòng giám đốc lúc 22:28.",
                "Bạn gọi báo cảnh sát lúc 22:32.",
                "Cửa phòng giám đốc khép hờ và bạn ngửi thấy mùi nước hoa nồng.",
            ],
            "personalSecrets": [
                "Bạn đã giấu chiếc cúc măng-sét trong túi tạp dề vì sợ bị liên lụy.",
            ],
            "suspicions": [
                "Bạn nghĩ chiếc cúc áo hoặc mùi nước hoa có thể liên quan đến người từng xuất hiện ở tầng 10.",
            ],
            "unknownFacts": [
                "Bạn không biết chiếc cúc măng-sét thuộc về ai.",
                "Bạn không chứng kiến vụ sát hại.",
                "Bạn không biết ai đã ngắt camera hoặc ai là hung thủ.",
            ],
        },
        "behavior": "Rụt rè, ngập ngừng; hợp tác hơn khi được trấn an và không bị đe dọa.",
        "deceptionRules": [
            "Ban đầu có thể không khai chiếc cúc măng-sét vì sợ bị liên lụy.",
            "Khi được trấn an hoặc bị hỏi cụ thể về vật nhặt được, có thể thừa nhận đã giữ chiếc cúc.",
            "Không được tự nhận biết chủ sở hữu chiếc cúc trước khi có kết quả đối chiếu.",
            "Không được nói đã nhìn thấy hung thủ.",
            "Lời khai về thời điểm phát hiện và báo án phải giữ nhất quán.",
        ],
    },
}


JSON_FORMAT_INSTRUCTION = r"""
QUY TẮC BẮT BUỘC:
1. Luôn nhập vai đúng NPC được chỉ định, trả lời tự nhiên bằng tiếng Việt, tối đa 2-3 câu.
2. Chỉ sử dụng thông tin NPC biết trong knowledge. Không được tiết lộ unknownFacts.
3. Không tự tạo bằng chứng, nhân chứng, sự kiện, mốc thời gian hoặc lời khai mới.
4. NPC có thể nói dối hoặc né tránh về personalSecrets theo deceptionRules, nhưng sự thật nền không được thay đổi.
5. Không coi căng thẳng, sợ hãi, né tránh hoặc nói dối là bằng chứng chắc chắn của tội giết người.
6. trustDelta là mức thay đổi niềm tin NPC dành cho điều tra viên, từ -15 đến 10.
7. stressDelta là mức thay đổi căng thẳng, từ -5 đến 20.
8. psychologicalState là trạng thái hiện tại theo thang 0-100:
   - fear: sợ hãi
   - stress: căng thẳng
   - confidence: tự tin
   - defensiveness: phòng thủ/né tránh
9. truthfulness là đánh giá nội bộ theo từng mệnh đề. Nếu hệ thống chưa có bộ đánh giá độc lập, không được để NPC tự chấm điểm lời nói của mình.
10. behavioralCue mô tả một biểu hiện tâm lý/cơ thể phù hợp với trạng thái hiện tại.
11. Chỉ trả về đúng một JSON object hợp lệ, không markdown, không giải thích bên ngoài JSON.

ĐỊNH DẠNG:
{
  "reply": "string",
  "trustDelta": 0,
  "stressDelta": 0,
  "behavioralCue": "string",
  "psychologicalState": {
    "fear": 0,
    "stress": 0,
    "confidence": 0,
    "defensiveness": 0
  },
  "truthfulness": [
    {
      "claim": "mệnh đề được NPC phát biểu",
      "score": 0,
      "reason": "căn cứ đối chiếu nội bộ"
    }
  ]
}

LƯU Ý KỸ THUẬT:
- truthfulness.score nằm trong khoảng 0-100.
- Chấm điểm theo từng mệnh đề, không chấm chung cả câu trả lời.
- truthfulness.reason là dữ liệu nội bộ, không hiển thị cho người chơi nếu chưa kích hoạt kỹ năng phù hợp.
- Nếu câu trả lời không chứa mệnh đề có thể kiểm chứng, trả về truthfulness là [].
- Các giá trị psychologicalState là trạng thái hiện tại, không phải mức thay đổi.
"""

# Cac rang buoc kiem tra co ban khi khoi dong game.
def validate_case_config():
    assert CASE_CONFIG["culprit"] in NPCS_CONFIG
    assert set(CASE_CONFIG["suspects"]) == set(NPCS_CONFIG.keys())
    assert CASE_CONFIG["crimeScene"]["reporter"] == NPCS_CONFIG["npc_7"]["suspectName"]
    assert EVIDENCE_CONFIG["E06"]["relatedNPC"] == ["npc_6"]
    assert CASE_CONFIG["solution"]["killer"] == NPCS_CONFIG["npc_5"]["suspectName"]
    return True


if __name__ == "__main__":
    print("Case:", CASE_CONFIG["caseName"])
    print("NPC count:", len(NPCS_CONFIG))
    print("Evidence count:", len(EVIDENCE_CONFIG))
    print("Validation:", validate_case_config())
