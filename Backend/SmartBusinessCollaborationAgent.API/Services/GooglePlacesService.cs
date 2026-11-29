using System.Net.Http.Json;
using System.Text.Json;
using System.Text.Json.Serialization;
using SmartBusinessCollaborationAgent.API.DTOs;

namespace SmartBusinessCollaborationAgent.API.Services;

public class GooglePlacesService
{
    private readonly HttpClient _httpClient;
    private readonly IConfiguration _configuration;

    private const string GooglePlacesUrl =
        "https://places.googleapis.com/v1/places:searchText";

    public GooglePlacesService(
        HttpClient httpClient,
        IConfiguration configuration)
    {
        _httpClient = httpClient;
        _configuration = configuration;
    }

    public async Task<List<BusinessSearchResultDto>> SearchAsync(
        BusinessSearchRequest request,
        CancellationToken cancellationToken = default)
    {
        var apiKey = _configuration["GooglePlaces:ApiKey"];

        if (string.IsNullOrWhiteSpace(apiKey))
        {
            throw new InvalidOperationException(
                "Google Places API Key is not configured.");
        }

        if (string.IsNullOrWhiteSpace(request.Industry))
        {
            throw new ArgumentException(
                "Industry is required.");
        }

        if (string.IsNullOrWhiteSpace(request.City))
        {
            throw new ArgumentException(
                "City is required.");
        }

        var textQuery =
            $"{request.Industry} companies in {request.City}, {request.Country}";

        using var httpRequest = new HttpRequestMessage(
            HttpMethod.Post,
            GooglePlacesUrl);

        httpRequest.Headers.Add("X-Goog-Api-Key", apiKey);

        httpRequest.Headers.Add(
            "X-Goog-FieldMask",
            "places.id," +
            "places.displayName," +
            "places.formattedAddress," +
            "places.nationalPhoneNumber," +
            "places.websiteUri");

        httpRequest.Content = JsonContent.Create(new
        {
            textQuery = textQuery,
            languageCode = "en"
        });

        using var response = await _httpClient.SendAsync(
            httpRequest,
            cancellationToken);

        var responseBody = await response.Content.ReadAsStringAsync(
            cancellationToken);

        if (!response.IsSuccessStatusCode)
        {
            throw new HttpRequestException(
                $"Google Places API returned {(int)response.StatusCode}: " +
                responseBody);
        }

        var googleResponse =
            JsonSerializer.Deserialize<GooglePlacesResponse>(
                responseBody,
                new JsonSerializerOptions
                {
                    PropertyNameCaseInsensitive = true
                });

        if (googleResponse?.Places is null)
        {
            return new List<BusinessSearchResultDto>();
        }

        return googleResponse.Places
            .Select(place => new BusinessSearchResultDto
            {
                Name = place.DisplayName?.Text ?? "Unknown",

                Address = place.FormattedAddress ?? string.Empty,

                Phone = place.NationalPhoneNumber,

                Website = place.WebsiteUri,

                GooglePlaceId = place.Id,

                DataSource = "Google Places"
            })
            .ToList();
    }

    private sealed class GooglePlacesResponse
    {
        [JsonPropertyName("places")]
        public List<GooglePlace> Places { get; set; } = new();
    }

    private sealed class GooglePlace
    {
        [JsonPropertyName("id")]
        public string? Id { get; set; }

        [JsonPropertyName("displayName")]
        public GoogleDisplayName? DisplayName { get; set; }

        [JsonPropertyName("formattedAddress")]
        public string? FormattedAddress { get; set; }

        [JsonPropertyName("nationalPhoneNumber")]
        public string? NationalPhoneNumber { get; set; }

        [JsonPropertyName("websiteUri")]
        public string? WebsiteUri { get; set; }
    }

    private sealed class GoogleDisplayName
    {
        [JsonPropertyName("text")]
        public string? Text { get; set; }
    }
}