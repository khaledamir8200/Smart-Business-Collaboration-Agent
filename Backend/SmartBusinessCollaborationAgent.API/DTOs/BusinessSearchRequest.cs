namespace SmartBusinessCollaborationAgent.API.DTOs;

public class BusinessSearchRequest
{
    public string Industry { get; set; } = string.Empty;

    public string City { get; set; } = string.Empty;

    public string Country { get; set; } = "Egypt";

    public string? CollaborationGoals { get; set; }

    public string? TargetAudience { get; set; }
}