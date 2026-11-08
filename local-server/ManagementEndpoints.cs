using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.AspNetCore.Http.HttpResults;

public static class ManagementEndpoints
{
    public static void MapManagement(this WebApplication app)
    {
        var group = app.MapGroup("/api/manage");
        group.MapPost("/login", (HttpContext context, ManagementAccess access, CancellationToken cancellationToken) =>
        {
            cancellationToken.ThrowIfCancellationRequested();
            context.Response.Cookies.Append("KickItManagement", access.CreateSession(), new CookieOptions
            {
                HttpOnly = true, Secure = true, SameSite = SameSiteMode.Strict, Path = "/api/manage", MaxAge = TimeSpan.FromHours(1)
            });
            return TypedResults.NoContent();
        }).WithSummary("Authorize management previews and downloads for one hour using the current server code.");
        group.MapPost("/logout", (HttpContext context, CancellationToken cancellationToken) =>
        {
            cancellationToken.ThrowIfCancellationRequested();
            context.Response.Cookies.Delete("KickItManagement", new CookieOptions { Path = "/api/manage", Secure = true });
            return TypedResults.NoContent();
        }).WithSummary("Remove this browser's management cookie.");
        group.MapGet("/", (ISyncCoordinator sync, UploadCatalog catalog, CancellationToken cancellationToken) =>
        {
            cancellationToken.ThrowIfCancellationRequested();
            return TypedResults.Ok(new ManagementResponse(sync.Cameras(), catalog.List()));
        }).WithSummary("List joined cameras and completed local uploads, grouped by stable browser device identity.");
        group.MapPost("/disconnect/{participantId:guid}", (Guid participantId, ISyncCoordinator sync, CancellationToken cancellationToken) =>
        {
            cancellationToken.ThrowIfCancellationRequested();
            sync.Leave(participantId);
            return TypedResults.NoContent();
        }).WithSummary("Disconnect a camera; a pending shared start is cancelled or an active capture is stopped together.");
        group.MapGet("/files/{name}", Results<PhysicalFileHttpResult, ProblemHttpResult> (
            string name, bool? download, UploadCatalog catalog, CancellationToken cancellationToken) =>
        {
            cancellationToken.ThrowIfCancellationRequested();
            var file = catalog.Find(name);
            if (file is null) return TypedResults.Problem("Upload not found.", statusCode: 404);
            var type = name.EndsWith(".json", StringComparison.Ordinal) ? "application/json" :
                name.EndsWith(".mov", StringComparison.Ordinal) ? "video/quicktime" : "video/mp4";
            return TypedResults.PhysicalFile(file, type, download is true ? name : null, enableRangeProcessing: true);
        }).WithSummary("Preview or download a completed upload; movie range requests are supported.");
        group.MapDelete("/files/{name}", Results<NoContent, ProblemHttpResult> (
            string name, UploadCatalog catalog, CancellationToken cancellationToken) =>
        {
            cancellationToken.ThrowIfCancellationRequested();
            return catalog.Delete(name) ? TypedResults.NoContent() : TypedResults.Problem("Upload not found.", statusCode: 404);
        }).WithSummary("Permanently delete the named local upload and its attribution metadata.");
    }
}

/// <summary>Joined cameras and completed uploads for the local management panel.</summary>
public sealed record ManagementResponse(SyncCameraResponse[] Cameras, UploadResponse[] Uploads);
/// <summary>Persistent attribution and file details for a completed upload.</summary>
public sealed record UploadResponse(string File, long Bytes, DateTimeOffset UploadedAt, Guid? DeviceId, string? DeviceName, string? OriginalName);
/// <summary>Optional upload attribution sent explicitly by the browser.</summary>
public sealed record UploadSource(Guid? DeviceId, string? DeviceName, string? OriginalName);

public sealed class ManagementAccess
{
    private readonly byte[] key = RandomNumberGenerator.GetBytes(32);
    public string CreateSession()
    {
        var expiry = DateTimeOffset.UtcNow.AddHours(1).ToUnixTimeSeconds().ToString(System.Globalization.CultureInfo.InvariantCulture);
        return expiry + "." + Convert.ToHexString(HMACSHA256.HashData(key, Encoding.ASCII.GetBytes(expiry)));
    }
    public bool ValidSession(string? cookie)
    {
        if (cookie is null) return false;
        var parts = cookie.Split('.');
        if (parts.Length != 2 || parts[1].Length != 64 || !long.TryParse(parts[0], out var expiry)) return false;
        var now = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
        if (expiry <= now || expiry > now + 3600) return false;
        var expected = Convert.ToHexString(HMACSHA256.HashData(key, Encoding.ASCII.GetBytes(parts[0])));
        return CryptographicOperations.FixedTimeEquals(Encoding.ASCII.GetBytes(parts[1]), Encoding.ASCII.GetBytes(expected));
    }
}

public sealed class UploadCatalog(string movieDirectory, string recordingDirectory, string metadataDirectory)
{
    private static readonly Regex FileName = new(@"^(movie-\d{8}-\d{6}-[0-9a-f]{32}\.(mov|mp4|m4v)|pose-landmarks-\d{8}-\d{6}-[0-9a-f]{32}\.json)$",
        RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(100));
    private readonly object gate = new();
    private string? Resolve(string name) => name.Length <= 100 && FileName.IsMatch(name)
        ? Path.Combine(name.StartsWith("movie-", StringComparison.Ordinal) ? movieDirectory : recordingDirectory, name) : null;

    public void Complete(string name, UploadSource source)
    {
        lock (gate)
        {
            var path = Resolve(name) ?? throw new ArgumentException("Invalid upload filename.", nameof(name));
            System.IO.File.Move(path + ".uploading", path);
            var file = new FileInfo(path);
            var metadata = new UploadResponse(name, file.Length, DateTimeOffset.UtcNow, source.DeviceId, source.DeviceName, source.OriginalName);
            Directory.CreateDirectory(metadataDirectory);
            using var output = new FileStream(Path.Combine(metadataDirectory, name + ".json"), FileMode.CreateNew, FileAccess.Write);
            JsonSerializer.Serialize(output, metadata);
        }
    }

    public UploadResponse[] List()
    {
        lock (gate)
        {
            return Directory.EnumerateFiles(movieDirectory).Concat(Directory.EnumerateFiles(recordingDirectory))
                .Where(path => Resolve(Path.GetFileName(path)) is not null)
                .Select(path =>
                {
                    var file = new FileInfo(path);
                    var metadata = Path.Combine(metadataDirectory, file.Name + ".json");
                    if (!System.IO.File.Exists(metadata))
                        return new UploadResponse(file.Name, file.Length, file.CreationTimeUtc, null, null, null);
                    using var input = System.IO.File.OpenRead(metadata);
                    return JsonSerializer.Deserialize<UploadResponse>(input) ?? throw new InvalidDataException("Invalid upload metadata.");
                }).OrderByDescending(file => file.UploadedAt).ToArray();
        }
    }

    public string? Find(string name)
    {
        lock (gate)
        {
            var path = Resolve(name);
            return path is not null && System.IO.File.Exists(path) ? path : null;
        }
    }

    public bool Delete(string name)
    {
        lock (gate)
        {
            var path = Resolve(name);
            if (path is null || !System.IO.File.Exists(path)) return false;
            System.IO.File.Delete(path);
            System.IO.File.Delete(Path.Combine(metadataDirectory, name + ".json"));
            return true;
        }
    }
}
