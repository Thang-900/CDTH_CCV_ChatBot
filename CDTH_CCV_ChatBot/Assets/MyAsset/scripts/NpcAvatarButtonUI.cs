using System;
using UnityEngine;
using UnityEngine.UI;
using TMPro;

public class NpcAvatarButtonUI : MonoBehaviour
{
    [SerializeField] private Image avatarImage;
    [SerializeField] private TMP_Text nameText;
    [SerializeField] private GameObject selectedFrame;
    [SerializeField] private Button button;

    private string npcId;
    private Action<string> onSelectCallback;

    public string NpcId => npcId;

    public void Setup(string id, string displayName, Sprite avatar, Action<string> onClick)
    {
        npcId = id;
        onSelectCallback = onClick;

        if (nameText != null) nameText.text = displayName;
        if (avatarImage != null && avatar != null) avatarImage.sprite = avatar;

        if (button == null) button = GetComponent<Button>();
        button.onClick.RemoveAllListeners();
        button.onClick.AddListener(() => onSelectCallback?.Invoke(npcId));
    }

    public void SetSelected(bool isSelected)
    {
        if (selectedFrame != null)
            selectedFrame.SetActive(isSelected);
    }
}