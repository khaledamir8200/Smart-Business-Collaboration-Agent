using System.Text.Json.Serialization;

namespace SmartBusinessCollaborationAgent.API.DTOs;

public class AiChatRequest
{
    [JsonPropertyName("session_id")]
    public string SessionId { get; set; } = string.Empty;

    [JsonPropertyName("message")]
    public string Message { get; set; } = string.Empty;
}