using System.ComponentModel.DataAnnotations;

namespace SmartBusinessCollaborationAgent.API.DTOs;

public class CollaborationSearchRequest
{
    public string? SessionId { get; set; }

    [Required, StringLength(10000, MinimumLength = 3)]
    public string Message { get; set; } = string.Empty;
    public string? Goal { get; set; }
    public string? Budget { get; set; }
    public string? City { get; set; }
}   
