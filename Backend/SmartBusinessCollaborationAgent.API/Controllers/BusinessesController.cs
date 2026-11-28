using Microsoft.AspNetCore.Mvc;
using SmartBusinessCollaborationAgent.API.Models;

namespace SmartBusinessCollaborationAgent.API.Controllers;

[ApiController]
[Route("api/[controller]")]
public class BusinessesController : ControllerBase
{
    private static readonly List<Business> Businesses =
    [
        new Business
        {
            Id = 1,
            Name = "Nile Beauty",
            Description = "A local beauty and skincare brand.",
            Industry = "Beauty",
            Country = "Egypt"
        },
        new Business
        {
            Id = 2,
            Name = "Cairo Digital",
            Description = "A digital marketing services company.",
            Industry = "Marketing",
            Country = "Egypt"
        }
    ];

    [HttpGet]
    public ActionResult<IEnumerable<Business>> GetAll()
    {
        return Ok(Businesses);
    }

    [HttpGet("{id:int}")]
    public ActionResult<Business> GetById(int id)
    {
        var business = Businesses.FirstOrDefault(b => b.Id == id);

        if (business is null)
        {
            return NotFound();
        }

        return Ok(business);
    }
}