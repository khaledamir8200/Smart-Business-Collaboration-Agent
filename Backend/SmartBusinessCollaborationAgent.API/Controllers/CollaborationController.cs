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

            return Ok(new
            {
                sessionId,
                mode,                          // new | refined | answer | clarify
                status,                        // ok | fallback
                isFallback = status == "fallback",
                reply = Str(aiResponse, "reply"),
                recommendations                // null when the reply is a question/answer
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
}