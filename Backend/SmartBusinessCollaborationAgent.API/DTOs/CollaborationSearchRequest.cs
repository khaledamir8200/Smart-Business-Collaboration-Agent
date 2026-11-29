using System.ComponentModel.DataAnnotations;

namespace SmartBusinessCollaborationAgent.API.DTOs;

public class CollaborationSearchRequest
{
    public string? SessionId { get; set; }

    [Required]
    [MinLength(3)]
    public string Message { get; set; } = string.Empty;
}