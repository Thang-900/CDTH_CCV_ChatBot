using System;
using System.Collections;
using System.Collections.Generic;
using System.Text;
using UnityEngine;
using UnityEngine.Networking;
using UnityEngine.UI;
using TMPro;

public class InterrogationApiClient : MonoBehaviour
{
    [Serializable]
    public class NpcProfileEntry
    {
        public string npcId;          // Ví dụ: npc_1, npc_2 ... npc_7
        public string displayName;    // Ví dụ: Lê Minh Khoa
        public Sprite avatarSprite;   // Kéo ảnh chân dung NPC vào đây
    }

    [Header("Server Configuration")]
    [SerializeField] private string baseUrl = "http://localhost:8000";

    [Header("7 NPCs Configuration")]
    [SerializeField] private List<NpcProfileEntry> npcProfiles = new List<NpcProfileEntry>();
    [SerializeField] private Transform avatarListContent;        // Kéo Content của TopNpcScrollView vào đây
    [SerializeField] private NpcAvatarButtonUI avatarButtonPrefab; // Kéo Prefab NpcAvatarButton vào đây

    [Header("UI Input & Buttons (TextMeshPro)")]
    [SerializeField] private TMP_InputField questionInputField;
    [SerializeField] private Button sendButton;
    [SerializeField] private Button psychScanButton;

    [Header("UI Output Display (TextMeshPro)")]
    [SerializeField] private TMP_Text chatLogText;
    [SerializeField] private ScrollRect chatScrollRect;
    [SerializeField] private TMP_Text statusText;
    [SerializeField] private TMP_Text psychScanResultText;

    [Header("Score Bars (Optional)")]
    [SerializeField] private Slider trustSlider;
    [SerializeField] private Slider stressSlider;

    private string currentNpcId = "npc_1";
    private string currentNpcName = "Lê Minh Khoa";
    private bool isRequestInFlight = false;
    private readonly List<NpcAvatarButtonUI> spawnedButtons = new List<NpcAvatarButtonUI>();

    #region DTO Models
    [Serializable]
    private class SendMessageRequest
    {
        public string content;
    }

    [Serializable]
    private class MessageItem
    {
        public string senderType;
        public string content;
    }

    [Serializable]
    private class ConversationStateResponse
    {
        public string conversationId;
        public string suspectName;
        public string role;
        public int trustScore;
        public int stressScore;
        public List<MessageItem> messages;
    }

    [Serializable]
    private class SendMessageResponse
    {
        public string conversationId;
        public MessageItem userMessage;
        public MessageItem npcMessage;
        public int trustScore;
        public int stressScore;
    }

    [Serializable]
    private class PsychScanResponse
    {
        public string conversationId;
        public string suspectName;
        public int trustScore;
        public int stressScore;
        public string tensionLevel;
        public string behavioralCue;
    }
    #endregion

    private void Start()
    {
        if (sendButton != null)
            sendButton.onClick.AddListener(OnClickSendMessage);

        if (psychScanButton != null)
            psychScanButton.onClick.AddListener(OnClickPsychScan);

        if (trustSlider != null) { trustSlider.minValue = 0; trustSlider.maxValue = 100; }
        if (stressSlider != null) { stressSlider.minValue = 0; stressSlider.maxValue = 100; }

        BuildTopAvatarBar();

        if (npcProfiles.Count > 0)
            SelectNpc(npcProfiles[0].npcId);
    }

    private void BuildTopAvatarBar()
    {
        if (avatarListContent == null || avatarButtonPrefab == null) return;

        foreach (Transform child in avatarListContent)
            Destroy(child.gameObject);
        spawnedButtons.Clear();

        foreach (var profile in npcProfiles)
        {
            NpcAvatarButtonUI btn = Instantiate(avatarButtonPrefab, avatarListContent);
            btn.Setup(profile.npcId, profile.displayName, profile.avatarSprite, SelectNpc);
            spawnedButtons.Add(btn);
        }
    }

    public void SelectNpc(string npcId)
    {
        if (isRequestInFlight) return;

        currentNpcId = npcId;
        var found = npcProfiles.Find(x => x.npcId == npcId);
        currentNpcName = found != null ? found.displayName : npcId;

        foreach (var btn in spawnedButtons)
            btn.SetSelected(btn.NpcId == npcId);

        if (psychScanResultText != null)
            psychScanResultText.text = $"<b>Đối tượng:</b> {currentNpcName}\n<i>Nhấn Soi tâm lý để quét biểu hiện...</i>";

        StartCoroutine(LoadConversationHistoryCoroutine(npcId));
    }

    private IEnumerator LoadConversationHistoryCoroutine(string npcId)
    {
        SetBusy(true, $"Đang tải hồ sơ {currentNpcName}...");
        string url = $"{baseUrl.TrimEnd('/')}/interrogations/{npcId}";

        using (UnityWebRequest request = UnityWebRequest.Get(url))
        {
            request.timeout = 15;
            yield return request.SendWebRequest();

            if (request.result == UnityWebRequest.Result.Success)
            {
                ConversationStateResponse res = JsonUtility.FromJson<ConversationStateResponse>(request.downloadHandler.text);
                currentNpcName = res.suspectName;
                UpdateScores(res.trustScore, res.stressScore);

                if (chatLogText != null)
                {
                    StringBuilder sb = new StringBuilder();
                    sb.AppendLine($"<color=#555555><i>--- Đang thẩm vấn: {res.suspectName} ({res.role}) ---</i></color>\n");

                    if (res.messages != null)
                    {
                        foreach (var msg in res.messages)
                        {
                            if (msg.senderType == "USER")
                                sb.AppendLine($"<b>[Điều tra viên]:</b> {msg.content}");
                            else
                                sb.AppendLine($"<b>[{res.suspectName}]:</b> {msg.content}\n");
                        }
                    }

                    chatLogText.text = sb.ToString();
                    StartCoroutine(ScrollToBottomCoroutine());
                }

                SetStatus($"Sẵn sàng thẩm vấn {res.suspectName}.");
            }
            else
            {
                Debug.LogError($"[LoadHistory Error] {request.responseCode}: {request.error}");
                SetStatus($"Lỗi tải dữ liệu NPC ({request.responseCode})");
            }
        }

        SetBusy(false);
    }

    public void OnClickSendMessage()
    {
        if (isRequestInFlight) return;

        string question = questionInputField != null ? questionInputField.text.Trim() : "";
        if (string.IsNullOrEmpty(question))
        {
            SetStatus("Vui lòng nhập câu hỏi trước khi gửi.");
            return;
        }

        if (questionInputField != null)
            questionInputField.text = "";

        AppendChat($"<b>[Điều tra viên]:</b> {question}");
        StartCoroutine(PostMessageCoroutine(question));
    }

    public void OnClickPsychScan()
    {
        if (isRequestInFlight) return;
        StartCoroutine(PostPsychScanCoroutine());
    }

    private IEnumerator PostMessageCoroutine(string content)
    {
        SetBusy(true, $"{currentNpcName} đang suy nghĩ...");
        string url = $"{baseUrl.TrimEnd('/')}/interrogations/{currentNpcId}/messages";
        string jsonBody = JsonUtility.ToJson(new SendMessageRequest { content = content });

        using (UnityWebRequest request = CreateJsonPostRequest(url, jsonBody))
        {
            yield return request.SendWebRequest();

            if (request.result == UnityWebRequest.Result.Success)
            {
                SendMessageResponse res = JsonUtility.FromJson<SendMessageResponse>(request.downloadHandler.text);
                AppendChat($"<b>[{currentNpcName}]:</b> {res.npcMessage.content}\n");
                UpdateScores(res.trustScore, res.stressScore);
                SetStatus($"Đã phản hồi (Trust: {res.trustScore} | Stress: {res.stressScore})");
            }
            else
            {
                Debug.LogError($"[SendMessage Error] {request.responseCode}: {request.error}");
                SetStatus($"Lỗi kết nối ({request.responseCode}): {request.error}");
            }
        }

        SetBusy(false);
    }

    private IEnumerator PostPsychScanCoroutine()
    {
        SetBusy(true, "Đang quét biểu hiện tâm lý...");
        string url = $"{baseUrl.TrimEnd('/')}/interrogations/{currentNpcId}/psych-scan";

        using (UnityWebRequest request = CreateJsonPostRequest(url, "{}"))
        {
            yield return request.SendWebRequest();

            if (request.result == UnityWebRequest.Result.Success)
            {
                PsychScanResponse res = JsonUtility.FromJson<PsychScanResponse>(request.downloadHandler.text);
                UpdateScores(res.trustScore, res.stressScore);

                if (psychScanResultText != null)
                {
                    psychScanResultText.text =
                        $"<b>Đối tượng:</b> {res.suspectName}\n" +
                        $"<b>Niềm tin:</b> {res.trustScore}/100  |  <b>Căng thẳng:</b> {res.stressScore}/100\n" +
                        $"<b>Trạng thái:</b> {res.tensionLevel}\n" +
                        $"<b>Biểu hiện:</b> <i>{res.behavioralCue}</i>";
                }

                SetStatus("Hoàn tất soi tâm lý.");
            }
            else
            {
                Debug.LogError($"[PsychScan Error] {request.responseCode}: {request.error}");
                SetStatus($"Lỗi soi tâm lý ({request.responseCode})");
            }
        }

        SetBusy(false);
    }

    private UnityWebRequest CreateJsonPostRequest(string url, string jsonBody)
    {
        byte[] bodyRaw = Encoding.UTF8.GetBytes(jsonBody);
        UnityWebRequest request = new UnityWebRequest(url, UnityWebRequest.kHttpVerbPOST);
        request.uploadHandler = new UploadHandlerRaw(bodyRaw);
        request.downloadHandler = new DownloadHandlerBuffer();
        request.SetRequestHeader("Content-Type", "application/json");
        request.timeout = 45;
        return request;
    }

    private void UpdateScores(int trust, int stress)
    {
        if (trustSlider != null) trustSlider.value = trust;
        if (stressSlider != null) stressSlider.value = stress;
    }

    private void AppendChat(string line)
    {
        if (chatLogText != null)
        {
            chatLogText.text += line + "\n";
            StartCoroutine(ScrollToBottomCoroutine());
        }
    }

    private IEnumerator ScrollToBottomCoroutine()
    {
        yield return new WaitForEndOfFrame();
        Canvas.ForceUpdateCanvases();
        if (chatScrollRect != null)
            chatScrollRect.verticalNormalizedPosition = 0f;
    }

    private void SetStatus(string msg)
    {
        if (statusText != null)
            statusText.text = msg;
    }

    private void SetBusy(bool busy, string statusMsg = null)
    {
        isRequestInFlight = busy;
        if (sendButton != null) sendButton.interactable = !busy;
        if (psychScanButton != null) psychScanButton.interactable = !busy;
        if (!string.IsNullOrEmpty(statusMsg)) SetStatus(statusMsg);
    }
}