using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen();
builder.Services.AddHealthChecks();

var app = builder.Build();

if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI();
}

app.UseRouting();
app.UseHttpsRedirection();

// Health endpoint for Azure App Service and load balancer probes
app.MapGet("/health", () =>
{
    return Results.Ok(new
    {
        status = "healthy",
        timestamp = DateTime.UtcNow,
        version = "1.0.0",
        service = "opus-banbury-api"
    });
})
.WithName("HealthCheck")
.WithOpenApi();

// Root endpoint
app.MapGet("/", () =>
{
    return Results.Ok(new
    {
        message = "Opus Banbury Azure DevOps POC API",
        endpoints = new[] { "/health", "/api/info", "/api/pipeline-status" }
    });
})
.WithName("Root");

// API info endpoint
app.MapGet("/api/info", () =>
{
    return Results.Ok(new
    {
        name = "Opus Banbury CI/CD POC",
        description = "Demonstrates Azure DevOps pipelines with .NET 8 and React",
        technologies = new[]
        {
            "Azure DevOps Pipelines",
            "GitHub Actions",
            "Azure Container Registry",
            "Azure App Service",
            "Azure Key Vault",
            "Terraform",
            "Docker",
            ".NET 8",
            "React"
        }
    });
})
.WithName("ApiInfo");

// Pipeline status endpoint
app.MapGet("/api/pipeline-status", () =>
{
    return Results.Ok(new
    {
        pipeline = "opus-banbury-azure-cicd-poc",
        stages = new[] { "Build", "Test", "Docker", "Deploy-Dev", "Deploy-Prod" },
        status = "operational",
        lastRun = DateTime.UtcNow.AddHours(-1)
    });
})
.WithName("PipelineStatus");

app.Run();
