using Microsoft.AspNetCore.Mvc;
using SmartBusinessCollaborationAgent.API.Models;
using SmartBusinessCollaborationAgent.API.Repositories;
using SmartBusinessCollaborationAgent.API.DTOs;
using SmartBusinessCollaborationAgent.API.Services;

namespace SmartBusinessCollaborationAgent.API.Controllers;

[ApiController]
[Route("api/[controller]")]
public class BusinessesController : ControllerBase
{
    private readonly BusinessRepository _businessRepository;

    public BusinessesController(BusinessRepository businessRepository)
    {
        _businessRepository = businessRepository;
    }

    [HttpGet]
    public async Task<ActionResult<IEnumerable<Business>>> GetAll()
    {
        var businesses = await _businessRepository.GetAllAsync();

        return Ok(businesses);
    }

    [HttpGet("{id:int}")]
    public async Task<ActionResult<Business>> GetById(int id)
    {
        var business = await _businessRepository.GetByIdAsync(id);

        if (business is null)
        {
            return NotFound();
        }

        return Ok(business);
    }

    [HttpPost]
    public async Task<ActionResult<Business>> Create(Business business)
    {
        var createdBusiness = await _businessRepository.AddAsync(business);

        return CreatedAtAction(
            nameof(GetById),
            new { id = createdBusiness.Id },
            createdBusiness
        );
    }

    [HttpPut("{id}")]
    public async Task<IActionResult> Update(int id, Business business)
    {
        var updated = await _businessRepository.UpdateAsync(id, business);

        if (!updated)
        {
            return NotFound();
        }

        return NoContent();
    }

    [HttpDelete("{id}")]
    public async Task<IActionResult> Delete(int id)
    {
        var deleted = await _businessRepository.DeleteAsync(id);

        if (!deleted)
        {
            return NotFound();
        }

        return NoContent();
    }

    [HttpPost("search")]
    public async Task<IActionResult> SearchBusinesses(
    [FromBody] BusinessSearchRequest request,
    CancellationToken cancellationToken)
    {
        if (string.IsNullOrWhiteSpace(request.Industry) &&
            string.IsNullOrWhiteSpace(request.City) &&
            string.IsNullOrWhiteSpace(request.Country))
        {
            return BadRequest(new
            {
                message = "At least one search criterion is required."
            });
        }

        var results = await _businessRepository.SearchAsync(
            request.Industry,
            request.City,
            request.Country,
            cancellationToken);

        return Ok(results);
    }
}