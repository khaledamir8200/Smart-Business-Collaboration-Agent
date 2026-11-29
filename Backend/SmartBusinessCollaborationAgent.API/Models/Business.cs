namespace SmartBusinessCollaborationAgent.API.Models;

public class Business
{
    public int Id { get; set; }

    // Basic Information
    public string Name { get; set; } = string.Empty;

    public string Industry { get; set; } = string.Empty;

    public string City { get; set; } = string.Empty;

    public string Country { get; set; } = "Egypt";

    public string Phone { get; set; } = string.Empty;

    public string Description { get; set; } = string.Empty;

    public string? Website { get; set; }

    // Collaboration Information
    public string? TargetAudience { get; set; }

    public string? CollaborationGoals { get; set; }

    // External Source Information
    public string? GooglePlaceId { get; set; }

    public string DataSource { get; set; } = "Manual";

    // Record Information
    public DateTime CreatedAt { get; set; } = DateTime.UtcNow;
}