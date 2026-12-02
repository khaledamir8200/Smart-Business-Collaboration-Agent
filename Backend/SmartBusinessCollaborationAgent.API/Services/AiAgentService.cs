using System.Net.Http.Json;
using System.Text.Json;
using SmartBusinessCollaborationAgent.API.DTOs;

namespace SmartBusinessCollaborationAgent.API.Services;

public class AiAgentService
{
    private readonly HttpClient _httpClient;
    private readonly ILogger<AiAgentService> _logger;

    public AiAgentService(
        HttpClient httpClient,
        ILogger<AiAgentService> logger)
    {
        _httpClient = httpClient;
        _logger = logger;
    }

    public async Task<JsonElement> ChatAsync(
        AiChatRequest request,
        CancellationToken cancellationToken = default)
    {
        try
        {
            using var response = await _httpClient.PostAsJsonAsync(
                "chat",
                request,
                cancellationToken
            );

            if (!response.IsSuccessStatusCode)
            {
                var errorBody = await response.Content.ReadAsStringAsync(
                    cancellationToken
                );

                _logger.LogError(
                    "AI service returned HTTP {StatusCode}. Response: {Response}",
                    (int)response.StatusCode,
                    errorBody
                );

                throw new HttpRequestException(
                    $"AI service returned HTTP {(int)response.StatusCode}."
                );
            }

            var result = await response.Content.ReadFromJsonAsync<JsonElement>(
                cancellationToken: cancellationToken
            );

            return result;
        }
        catch (OperationCanceledException)
            when (!cancellationToken.IsCancellationRequested)
        {
            _logger.LogError("AI service request timed out.");

            throw new TimeoutException(
                "The AI service took too long to respond."
            );
        }
        catch (HttpRequestException ex)
        {
            _logger.LogError(ex, "Could not communicate with the AI service.");

            throw;
        }
    }

    public async Task<JsonElement> GenerateBriefAsync(
    string sessionId,
    string partnerId,
    string language = "en",
    CancellationToken cancellationToken = default)
    {
        using var response = await _httpClient.PostAsJsonAsync(
            "brief",
            new
            {
                session_id = sessionId,
                partner_id = partnerId,
                language
            },
            cancellationToken
        );

        if (!response.IsSuccessStatusCode)
        {
            var errorBody = await response.Content.ReadAsStringAsync(
                cancellationToken
            );

            _logger.LogError(
                "AI brief service returned HTTP {StatusCode}. Response: {Response}",
                (int)response.StatusCode,
                errorBody
            );

            throw new HttpRequestException(
                $"AI brief service returned HTTP {(int)response.StatusCode}."
            );
        }

        var result = await response.Content.ReadFromJsonAsync<JsonElement>(
            cancellationToken: cancellationToken
        );

        return result;
    }
}