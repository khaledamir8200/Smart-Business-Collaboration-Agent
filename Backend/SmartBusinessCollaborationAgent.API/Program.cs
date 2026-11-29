using Microsoft.EntityFrameworkCore;
using SmartBusinessCollaborationAgent.API.Data;
using SmartBusinessCollaborationAgent.API.Repositories;
using SmartBusinessCollaborationAgent.API.Services;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddScoped<BusinessRepository>();
builder.Services.AddHttpClient<GooglePlacesService>();

builder.Services.AddDbContext<ApplicationDbContext>(
    options => options.UseSqlServer(builder.Configuration.GetConnectionString("DefaultConnection"))
    );
// Add services to the container.

builder.Services.AddControllers();
// Learn more about configuring OpenAPI at https://aka.ms/aspnet/openapi
builder.Services.AddOpenApi();

var aiBaseUrl = builder.Configuration["AiAgent:BaseUrl"];

if (string.IsNullOrWhiteSpace(aiBaseUrl))
{
    throw new InvalidOperationException(
        "AiAgent:BaseUrl is missing from configuration."
    );
}

builder.Services.AddHttpClient<AiAgentService>(client =>
{
    client.BaseAddress = new Uri(aiBaseUrl);
    client.Timeout = TimeSpan.FromSeconds(180);
});


var app = builder.Build();

// Configure the HTTP request pipeline.
if (app.Environment.IsDevelopment())
{
    app.MapOpenApi();
}

app.UseHttpsRedirection();

app.UseAuthorization();

app.MapControllers();

app.Run();
