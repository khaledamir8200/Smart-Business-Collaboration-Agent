using Microsoft.AspNetCore.Mvc;
using SmartBusinessCollaborationAgent.API.DTOs;
using SmartBusinessCollaborationAgent.API.Services;

namespace SmartBusinessCollaborationAgent.API.Controllers;

[ApiController]
[Route("api/[controller]")]
public class CollaborationController : ControllerBase
{
    private readonly AiAgentService _aiAgentService;
    private readonly ILogger<CollaborationController> _logger;

    public CollaborationController(
        AiAgentService aiAgentService,
        ILogger<CollaborationController> logger)
    {
        _aiAgentService = aiAgentService;
        _logger = logger;
    }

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

        try
        {
            var aiResponse = await _aiAgentService.ChatAsync(
                aiRequest,
                cancellationToken
            );

            // Python may return HTTP 200 even when the agent reports an error.
            if (
                aiResponse.TryGetProperty("mode", out var mode) &&
                mode.ValueKind == System.Text.Json.JsonValueKind.String &&
                mode.GetString() == "error"
            )
            {
                _logger.LogWarning(
                    "AI agent reported an error for session {SessionId}.",
                    sessionId
                );

                return StatusCode(
                    StatusCodes.Status502BadGateway,
                    new
                    {
                        sessionId,
                        message = "The AI agent could not process the request.",
                        aiResponse
                    }
                );
            }

            return Ok(new
            {
                sessionId,
                aiResponse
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
    }
}