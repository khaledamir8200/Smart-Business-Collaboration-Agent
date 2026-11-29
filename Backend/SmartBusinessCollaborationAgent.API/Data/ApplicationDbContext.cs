using Microsoft.EntityFrameworkCore;
using SmartBusinessCollaborationAgent.API.Models;

namespace SmartBusinessCollaborationAgent.API.Data
{
    public class ApplicationDbContext : DbContext
    {
        public ApplicationDbContext(DbContextOptions<ApplicationDbContext> options): base(options)
        {
        }

        public DbSet<Business> Businesses => Set<Business>();
    }
}
