using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

public class CaseFileUI : MonoBehaviour
{
    [System.Serializable]
    public class SuspectBrief
    {
        public string npcId;
        public string suspectName;
        public int age;
        public string role;
        [TextArea(2, 4)]
        public string initialNote;
    }

    [System.Serializable]
    public class EvidenceBrief
    {
        public string code;
        public string title;
        [TextArea(2, 4)]
        public string summary;
    }

    [Header("Panel & Buttons")]
    [SerializeField] private GameObject caseFilePanel;
    [SerializeField] private Button openButton;
    [SerializeField] private Button closeButton;

    [Header("Tab Buttons")]
    [SerializeField] private Button overviewTabButton;
    [SerializeField] private Button suspectsTabButton;
    [SerializeField] private Button evidenceTabButton;

    [Header("Content Display")]
    [SerializeField] private TextMeshProUGUI contentText;
    [SerializeField] private ScrollRect contentScrollRect;

    [Header("Case Data")]
    [SerializeField] private string caseTitle = "HỒ SƠ VỤ ÁN - TẦNG 10";
    [TextArea(4, 10)]
    [SerializeField]
    private string overviewAndTimeline =
        "<b>Nạn nhân:</b> Ông Hùng\n" +
        "<b>Địa điểm:</b> Văn phòng tầng 10\n\n" +
        "<b>Mốc thời gian chính:</b>\n" +
        "• 21:30: Lê Minh Khoa rời tòa nhà (camera ghi nhận).\n" +
        "• 21:45: Trần Thị Lan tới sảnh; rời đi lúc 22:00.\n" +
        "• 22:05: Tài khoản quản trị của Vũ Thanh Tùng ngắt camera tầng 10.\n" +
        "• 22:10 - 22:13: Nguyễn Thảo Vy lên tầng 10 lấy USB, nghe tranh cãi qua điện thoại lúc 22:12, rời đi bằng thang máy phụ lúc 22:13.\n" +
        "• 22:00 - 22:20: Phạm Quốc Bảo ngủ gật tại sảnh tầng 1.\n" +
        "• 22:28 / 22:32: Ngọc phát hiện thi thể lúc 22:28 và báo cảnh sát lúc 22:32.";

    [SerializeField] private List<SuspectBrief> suspects = new List<SuspectBrief>();
    [SerializeField] private List<EvidenceBrief> initialEvidences = new List<EvidenceBrief>();

    private void Awake()
    {
        if (caseFilePanel != null)
            caseFilePanel.SetActive(false);

        if (openButton != null)
            openButton.onClick.AddListener(OpenCaseFile);

        if (closeButton != null)
            closeButton.onClick.AddListener(CloseCaseFile);

        if (overviewTabButton != null)
            overviewTabButton.onClick.AddListener(ShowOverviewTab);

        if (suspectsTabButton != null)
            suspectsTabButton.onClick.AddListener(ShowSuspectsTab);

        if (evidenceTabButton != null)
            evidenceTabButton.onClick.AddListener(ShowEvidenceTab);
    }

    public void OpenCaseFile()
    {
        if (caseFilePanel != null)
            caseFilePanel.SetActive(true);

        ShowOverviewTab();
    }

    public void CloseCaseFile()
    {
        if (caseFilePanel != null)
            caseFilePanel.SetActive(false);
    }

    public void ShowOverviewTab()
    {
        SetContent($"<size=120%><b>{caseTitle}</b></size>\n\n{overviewAndTimeline}");
    }

    public void ShowSuspectsTab()
    {
        System.Text.StringBuilder sb = new System.Text.StringBuilder();
        sb.AppendLine("<size=120%><b>DANH SÁCH NGHI PHẠM (7 NPC)</b></size>\n");

        foreach (var s in suspects)
        {
            sb.AppendLine($"<b>• {s.suspectName}</b> ({s.age} tuổi) — <i>{s.npcId}</i>");
            sb.AppendLine($"  Vai trò: {s.role}");
            if (!string.IsNullOrWhiteSpace(s.initialNote))
                sb.AppendLine($"  Ghi chú: {s.initialNote}");
            sb.AppendLine();
        }

        SetContent(sb.ToString());
    }

    public void ShowEvidenceTab()
    {
        System.Text.StringBuilder sb = new System.Text.StringBuilder();
        sb.AppendLine("<size=120%><b>CHỨNG CỨ BAN ĐẦU</b></size>\n");

        foreach (var ev in initialEvidences)
        {
            sb.AppendLine($"<b>[{ev.code}] {ev.title}</b>");
            sb.AppendLine($"  {ev.summary}");
            sb.AppendLine();
        }

        SetContent(sb.ToString());
    }

    private void SetContent(string text)
    {
        if (contentText != null)
            contentText.text = text;

        if (contentScrollRect != null)
            contentScrollRect.verticalNormalizedPosition = 1f;
    }
}