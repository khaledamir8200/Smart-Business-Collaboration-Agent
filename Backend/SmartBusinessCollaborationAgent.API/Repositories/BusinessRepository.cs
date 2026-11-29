using Microsoft.EntityFrameworkCore;
using SmartBusinessCollaborationAgent.API.Data;
using SmartBusinessCollaborationAgent.API.Models;
namespace SmartBusinessCollaborationAgent.API.Repositories;

public class BusinessRepository
{
    private readonly ApplicationDbContext _context;

    public BusinessRepository(ApplicationDbContext context)
    {
        _context = context;
    }

    public async Task<IEnumerable<Business>> GetAllAsync()
    {
        return await _context.Set<Business>()
            .AsNoTracking()
            .ToListAsync();
    }

    public async Task<Business?> GetByIdAsync(int id)
    {
        return await _context.Set<Business>()
            .AsNoTracking()
            .FirstOrDefaultAsync(b => b.Id == id);
    }
    public async Task<Business> AddAsync(Business business)
    {
        await _context.Set<Business>().AddAsync(business);

        await _context.SaveChangesAsync();

        return business;
    }

    public async Task<bool> UpdateAsync(int id, Business business)
    {
        var existingBusiness = await _context.Businesses.FindAsync(id);

        if (existingBusiness == null)
        {
            return false;
        }

        existingBusiness.Name = business.Name;
        existingBusiness.Industry = business.Industry;
        existingBusiness.City = business.City;
        existingBusiness.Country = business.Country;
        existingBusiness.Phone = business.Phone;
        existingBusiness.Description = business.Description;
        existingBusiness.Website = business.Website;
        existingBusiness.TargetAudience = business.TargetAudience;
        existingBusiness.CollaborationGoals = business.CollaborationGoals;

        await _context.SaveChangesAsync();

        return true;
    }

    public async Task<bool> DeleteAsync(int id)
    {
        var business = await _context.Businesses.FindAsync(id);

        if (business == null)
        {
            return false;
        }

        _context.Businesses.Remove(business);

        await _context.SaveChangesAsync();

        return true;
    }

    public async Task<IEnumerable<Business>> SearchAsync(
    string industry,
    string city,
    string country,
    CancellationToken cancellationToken = default)
    {
        var query = _context.Businesses
            .AsNoTracking()
            .AsQueryable();

        if (!string.IsNullOrWhiteSpace(industry))
        {
            query = query.Where(b => b.Industry.Contains(industry));
        }

        if (!string.IsNullOrWhiteSpace(city))
        {
            query = query.Where(b => b.City.Contains(city));
        }

        if (!string.IsNullOrWhiteSpace(country))
        {
            query = query.Where(b => b.Country.Contains(country));
        }

        return await query
            .OrderBy(b => b.Name)
            .ToListAsync(cancellationToken);
    }
    public async Task<IEnumerable<Business>> GetCandidatesAsync(
    string country,
    string city,
    CancellationToken cancellationToken = default)
    {
        var query = _context.Businesses
            .AsNoTracking()
            .AsQueryable();

        // Restrict candidates to the requested country, if provided.
        if (!string.IsNullOrWhiteSpace(country))
        {
            query = query.Where(b => b.Country == country);
        }

        // Restrict candidates to the requested city, if provided.
        if (!string.IsNullOrWhiteSpace(city))
        {
            query = query.Where(b => b.City == city);
        }

        return await query
            .OrderBy(b => b.Name)
            .ToListAsync(cancellationToken);
    }
}
