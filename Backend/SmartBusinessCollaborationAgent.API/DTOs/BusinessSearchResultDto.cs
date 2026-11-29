namespace SmartBusinessCollaborationAgent.API.DTOs;

public class BusinessSearchResultDto
{
    public string Name { get; set; } = string.Empty;

    public string Address { get; set; } = string.Empty;

    public string? Phone { get; set; }

    public string? Website { get; set; }

    public string? GooglePlaceId { get; set; }

    public string DataSource { get; set; } = string.Empty;
}