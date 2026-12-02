using System.Collections.Concurrent;
using System.Text.Json;
using Microsoft.AspNetCore.Mvc;
using SmartBusinessCollaborationAgent.API.DTOs;
using SmartBusinessCollaborationAgent.API.Services;
using Microsoft.AspNetCore.RateLimiting;

namespace SmartBusinessCollaborationAgent.API.Controllers;

[ApiController]
[Route("api/[controller]")]
public class CollaborationController : ControllerBase
{
    private static readonly ConcurrentDictionary<string, SemaphoreSlim> Locks = new();

    private readonly AiAgentService _aiAgentService;
    private readonly ILogger<CollaborationController> _logger;

    public CollaborationController(
        AiAgentService aiAgentService,
        ILogger<CollaborationController> logger)
    {
        _aiAgentService = aiAgentService;
        _logger = logger;
    }

    private static string? Str(JsonElement e, string name) =>
        e.TryGetProperty(name, out var v) && v.ValueKind == JsonValueKind.String
            ? v.GetString()
            : null;

    [EnableRateLimiting("ai")]
    [HttpPost("search")]
    public async Task<IActionResult> Search(
        [FromBody] CollaborationSearchRequest request,
        CancellationToken cancellationToken)
    {
        var sessionId = string.IsNullOrWhiteSpace(request.SessionId)
            ? Guid.NewGuid().ToString()
            : request.SessionId.Trim();

        var aiRequest = new AiChatRequest
        {
            SessionId = sessionId,
            Message = request.Message.Trim()
        };

        var gate = Locks.GetOrAdd(sessionId, _ => new SemaphoreSlim(1, 1));
        if (!await gate.WaitAsync(0, cancellationToken))
        {
            return Conflict(new
            {
                sessionId,
                message = "A request for this session is already running."
            });
        }

        try
        {
            var aiResponse = await _aiAgentService.ChatAsync(
                aiRequest,
                cancellationToken
            );

            var mode = Str(aiResponse, "mode");
            var status = Str(aiResponse, "status");

            // Python may return HTTP 200 even when the agent reports an error.
            // We log the details but do not send them to the client.
            if (mode == "error")
            {
                _logger.LogWarning(
                    "AI agent error for session {SessionId}: {Reply}",
                    sessionId,
                    Str(aiResponse, "reply")
                );

                return StatusCode(
                    StatusCodes.Status502BadGateway,
                    new
                    {
                        sessionId,
                        message = "The AI agent could not process the request. Please try again later."
                    }
                );
            }

            JsonElement? recommendations = null;
            if (aiResponse.TryGetProperty("result", out var result) &&
                result.ValueKind == JsonValueKind.Object &&
                result.TryGetProperty("recommendations", out var recs))
            {
                recommendations = recs;
            }

            _logger.LogInformation(
                "AI response for session {SessionId}: mode={Mode}, status={Status}",
                sessionId, mode, status
            );

            JsonElement? searchFilters = null;

            if (aiResponse.TryGetProperty("search_filters", out var filters))
            {
                searchFilters = filters;
            }

            return Ok(new
            {
                sessionId,
                mode,
                status,
                isFallback = status == "fallback",
                reply = Str(aiResponse, "reply"),
                recommendations,
                searchFilters
            });
        }
        catch (TimeoutException)
        {
            return StatusCode(
                StatusCodes.Status504GatewayTimeout,
                new
                {
                    sessionId,
                    message = "The AI agent took too long to respond."
                }
            );
        }
        catch (HttpRequestException)
        {
            return StatusCode(
                StatusCodes.Status502BadGateway,
                new
                {
                    sessionId,
                    message = "Could not communicate with the AI agent."
                }
            );
        }
        finally
        {
            gate.Release();
        }
    }

    [EnableRateLimiting("ai")]
    [HttpPost("brief")]
    public async Task<IActionResult> GenerateBrief(
    [FromBody] CollaborationBriefRequest request,
    CancellationToken cancellationToken)
    {
        if (string.IsNullOrWhiteSpace(request.SessionId))
        {
            return BadRequest(new
            {
                message = "SessionId is required."
            });
        }

        if (string.IsNullOrWhiteSpace(request.PartnerId))
        {
            return BadRequest(new
            {
                message = "PartnerId is required."
            });
        }

        try
        {
            var result = await _aiAgentService.GenerateBriefAsync(
                request.SessionId.Trim(),
                request.PartnerId.Trim(),
                request.Language,
                cancellationToken
            );

            return Ok(result);
        }
        catch (HttpRequestException ex)
        {
            _logger.LogError(ex, "Failed to generate collaboration brief.");

            return StatusCode(
                StatusCodes.Status502BadGateway,
                new
                {
                    message = "Could not generate the collaboration brief."
                }
            );
        }
        catch (TimeoutException ex)
        {
            _logger.LogError(ex, "Collaboration brief generation timed out.");

            return StatusCode(
                StatusCodes.Status504GatewayTimeout,
                new
                {
                    message = "Brief generation timed out."
                }
            );
        }
    }
}