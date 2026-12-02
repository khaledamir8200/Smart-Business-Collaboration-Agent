using System.ComponentModel.DataAnnotations;

namespace SmartBusinessCollaborationAgent.API.DTOs;

public class CollaborationBriefRequest
{
    [Required]
    public string SessionId { get; set; } = string.Empty;

    [Required]
    public string PartnerId { get; set; } = string.Empty;

    public string Language { get; set; } = "en";
}
