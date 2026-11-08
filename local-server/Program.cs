using System.Net;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Http.Features;
using Microsoft.AspNetCore.Server.Kestrel.Core;

var homeCapture = args.Length == 2 && args[1] == "--home-capture";
if (!(args.Length == 1 || homeCapture) || !IPAddress.TryParse(args[0], out var address) ||
    address.AddressFamily != System.Net.Sockets.AddressFamily.InterNetwork || IPAddress.IsLoopback(address))
{
    Console.Error.WriteLine("Usage: dotnet run -- <private IPv4 address> [--home-capture]");
    return;
}

var bytes = address.GetAddressBytes();
if (!(bytes[0] == 10 || bytes[0] == 172 && bytes[1] >= 16 && bytes[1] <= 31 || bytes[0] == 192 && bytes[1] == 168))
{
    Console.Error.WriteLine("Only private LAN IPv4 addresses are supported.");
    return;
}

var root = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "..", "..", "..", ".."));
var dataDirectory = Path.Combine(root, "poomse");
var movieDirectory = Path.Combine(root, "movies");
const long maxMovieBytes = 500_000_000;
var configDirectory = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "KickItLocalServer");
Directory.CreateDirectory(configDirectory);
Directory.CreateDirectory(dataDirectory);
Directory.CreateDirectory(movieDirectory);
var certificatePath = Path.Combine(configDirectory, "kickit-root.cer");
var caPath = Path.Combine(configDirectory, "kickit-root.pfx");
var secretPath = Path.Combine(configDirectory, "certificate-password.txt");
if (!File.Exists(caPath) && !File.Exists(secretPath))
{
    using var caKey = RSA.Create(3072);
    var caRequest = new CertificateRequest("CN=KickIt local recording CA", caKey, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
    caRequest.CertificateExtensions.Add(new X509BasicConstraintsExtension(true, false, 0, true));
    caRequest.CertificateExtensions.Add(new X509KeyUsageExtension(X509KeyUsageFlags.KeyCertSign | X509KeyUsageFlags.CrlSign, true));
    caRequest.CertificateExtensions.Add(new X509SubjectKeyIdentifierExtension(caRequest.PublicKey, false));
    using var newCa = caRequest.CreateSelfSigned(DateTimeOffset.UtcNow.AddMinutes(-5), DateTimeOffset.UtcNow.AddYears(1));
    var password = Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
    File.WriteAllText(secretPath, password);
    File.WriteAllBytes(caPath, newCa.Export(X509ContentType.Pfx, password));
}
var caKeyStorage = X509KeyStorageFlags.Exportable |
    (OperatingSystem.IsMacOS() ? X509KeyStorageFlags.DefaultKeySet : X509KeyStorageFlags.EphemeralKeySet);
using var ca = new X509Certificate2(caPath, File.ReadAllText(secretPath), caKeyStorage);
if (ca.NotAfter.ToUniversalTime() <= DateTime.UtcNow.AddDays(2)) throw new InvalidOperationException("The local CA has expired or is about to expire.");
File.WriteAllBytes(certificatePath, ca.Export(X509ContentType.Cert));
using var serverKey = RSA.Create(2048);
var serverRequest = new CertificateRequest("CN=KickIt local server", serverKey, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
serverRequest.CertificateExtensions.Add(new X509BasicConstraintsExtension(false, false, 0, true));
serverRequest.CertificateExtensions.Add(new X509KeyUsageExtension(X509KeyUsageFlags.DigitalSignature, true));
serverRequest.CertificateExtensions.Add(new X509EnhancedKeyUsageExtension(new OidCollection { new("1.3.6.1.5.5.7.3.1") }, true));
var names = new SubjectAlternativeNameBuilder();
names.AddIpAddress(address);
serverRequest.CertificateExtensions.Add(names.Build());
using var signed = serverRequest.Create(ca, DateTimeOffset.UtcNow.AddMinutes(-4), DateTimeOffset.UtcNow.AddDays(1), RandomNumberGenerator.GetBytes(16));
using var signedWithKey = signed.CopyWithPrivateKey(serverKey);
var serverPassword = Convert.ToHexString(RandomNumberGenerator.GetBytes(16));
using var serverCertificate = new X509Certificate2(signedWithKey.Export(X509ContentType.Pfx, serverPassword), serverPassword);
var token = RandomNumberGenerator.GetInt32(0, 1_000_000).ToString("D6");
var tokenPath = Path.Combine(configDirectory, "access-code.txt");
File.WriteAllText(tokenPath, token);

var builder = WebApplication.CreateBuilder(args: Array.Empty<string>());
builder.Services.AddSingleton<ISyncCoordinator, SyncCoordinator>();
var uploadCatalog = new UploadCatalog(movieDirectory, dataDirectory, Path.Combine(configDirectory, "upload-metadata"));
var managementAccess = new ManagementAccess();
builder.Services.AddSingleton(uploadCatalog);
builder.Services.AddSingleton(managementAccess);
builder.WebHost.ConfigureKestrel(options =>
{
    options.Limits.MaxRequestBodySize = 50 * 1024 * 1024;
    options.Listen(address, 8443, listen => listen.UseHttps(serverCertificate));
});
var app = builder.Build();
app.Use(async (context, next) =>
{
    context.Response.Headers.CacheControl = "no-store";
    context.Response.Headers["X-Content-Type-Options"] = "nosniff";
    if (context.Request.Path.StartsWithSegments("/api/sync") || context.Request.Path.StartsWithSegments("/api/manage") ||
        context.Request.Method == "POST" && (context.Request.Path == "/api/recordings" || context.Request.Path == "/api/movies"))
    {
        var actual = Encoding.UTF8.GetBytes(context.Request.Headers["X-KickIt-Code"].ToString());
        var expected = Encoding.UTF8.GetBytes(token);
        var hasCode = actual.Length == expected.Length && CryptographicOperations.FixedTimeEquals(actual, expected);
        var hasSession = context.Request.Path.StartsWithSegments("/api/manage") &&
            context.Request.Path != "/api/manage/login" && managementAccess.ValidSession(context.Request.Cookies["KickItManagement"]);
        var publicCapture = homeCapture && !context.Request.Path.StartsWithSegments("/api/manage");
        if (!hasCode && !hasSession && !publicCapture)
        {
            await Results.Unauthorized().ExecuteAsync(context);
            return;
        }
    }
    if (context.Request.Method is "POST" or "DELETE")
    {
        var expectedOrigin = $"https://{address}:8443";
        if (context.Request.Headers.Origin != expectedOrigin)
        {
            context.Response.StatusCode = 403;
            return;
        }
        if (context.Request.Path.StartsWithSegments("/api/sync") || context.Request.Path.StartsWithSegments("/api/manage"))
        {
            var limit = context.Features.Get<IHttpMaxRequestBodySizeFeature>();
            if (limit is { IsReadOnly: false }) limit.MaxRequestBodySize = 4096;
        }
        if (context.Request.Method == "POST" && (context.Request.Path == "/api/recordings" || context.Request.Path == "/api/movies"))
        {
            var deviceText = context.Request.Headers["X-KickIt-Device"].ToString();
            if (deviceText.Length > 0 && (!Guid.TryParse(deviceText, out var deviceId) || deviceId == Guid.Empty))
            {
                await Results.BadRequest(new { error = "Invalid device ID." }).ExecuteAsync(context);
                return;
            }
            var deviceName = Uri.UnescapeDataString(context.Request.Headers["X-KickIt-Device-Name"].ToString());
            var originalName = Uri.UnescapeDataString(context.Request.Headers["X-KickIt-Filename"].ToString());
            if (deviceName.Length > 60 || originalName.Length > 255 || deviceName.Any(char.IsControl) || originalName.Any(char.IsControl))
            {
                await Results.BadRequest(new { error = "Invalid device or original file name." }).ExecuteAsync(context);
                return;
            }
            context.Items["UploadSource"] = new UploadSource(deviceText.Length > 0 ? Guid.Parse(deviceText) : null,
                deviceName.Length > 0 ? deviceName : null, originalName.Length > 0 ? originalName : null);
        }
        if (context.Request.Path == "/api/movies")
        {
            var limit = context.Features.Get<IHttpMaxRequestBodySizeFeature>();
            if (limit is { IsReadOnly: false }) limit.MaxRequestBodySize = maxMovieBytes;
        }
    }
    await next();
});

var files = new Dictionary<string, string>(StringComparer.Ordinal)
{
    ["/"] = "index.html", ["/index.html"] = "index.html", ["/pose.html"] = "pose.html",
    ["/game.html"] = "game.html", ["/poomsae.html"] = "poomsae.html",
    ["/motion-tracker.js"] = "motion-tracker.js", ["/multiview.js"] = "multiview.js", ["/poomsae.js"] = "poomsae.js",
    ["/rigged-playback.js"] = "rigged-playback.js",
    ["/avatar-demo.js"] = "avatar-demo.js",
    ["/trainer.html"] = "trainer.html", ["/trainer-core.js"] = "trainer-core.js",
    ["/trainer.js"] = "trainer.js", ["/trainer-reference.js"] = "trainer-reference.js",
    ["/upload.html"] = "local-server/upload.html", ["/camera-sync.js"] = "camera-sync.js",
    ["/camera-device.js"] = "camera-device.js", ["/manage.html"] = "local-server/manage.html"
};
app.MapSync();
app.MapManagement();
app.MapGet("/api/local-server", () => Results.Json(new { available = true, maxMovieBytes, captureRequiresCode = !homeCapture,
    sequenceMarkerSupported = true }));
app.MapGet("/{**path}", (HttpContext context) =>
{
    var path = context.Request.Path.Value ?? "/";
    if (!files.TryGetValue(path, out var file)) return Results.NotFound();
    var type = file.EndsWith(".js", StringComparison.Ordinal) ? "text/javascript; charset=utf-8" : "text/html; charset=utf-8";
    return Results.File(Path.Combine(root, file), type);
});
app.MapPost("/api/recordings", async (HttpContext context) =>
{
    if (!context.Request.HasJsonContentType()) return Results.BadRequest(new { error = "Expected JSON." });
    try
    {
        using var document = await JsonDocument.ParseAsync(context.Request.Body, new JsonDocumentOptions { MaxDepth = 16 }, context.RequestAborted);
        var data = document.RootElement;
        if (!ValidRecording(data)) return Results.BadRequest(new { error = "Invalid pose recording." });
        var name = $"pose-landmarks-{DateTime.UtcNow:yyyyMMdd-HHmmss}-{Guid.NewGuid():N}.json";
        var path = Path.Combine(dataDirectory, name);
        var temporaryPath = path + ".uploading";
        if (context.Items["UploadSource"] is not UploadSource source) throw new InvalidOperationException("Upload attribution was not validated.");
        var output = new FileStream(temporaryPath, FileMode.CreateNew, FileAccess.Write, FileShare.None, 65536, FileOptions.Asynchronous);
        try
        {
            await using (output)
            {
                await JsonSerializer.SerializeAsync(output, data, cancellationToken: context.RequestAborted);
                await output.FlushAsync(context.RequestAborted);
            }
            uploadCatalog.Complete(name, source);
        }
        catch
        {
            File.Delete(path);
            File.Delete(temporaryPath);
            File.Delete(Path.Combine(configDirectory, "upload-metadata", name + ".json"));
            throw;
        }
        return Results.Json(new { file = name });
    }
    catch (JsonException)
    {
        return Results.BadRequest(new { error = "Invalid JSON." });
    }
});

app.MapPost("/api/movies", async (HttpContext context) =>
{
    var length = context.Request.ContentLength;
    if (length is null or <= 0) return Results.BadRequest(new { error = "A non-empty file with Content-Length is required." });
    if (length > maxMovieBytes) return Results.Json(new { error = "Movies must be 500 MB or smaller." }, statusCode: 413);
    if (context.Request.ContentType != "application/octet-stream")
        return Results.BadRequest(new { error = "Expected a raw movie file." });
    var extension = context.Request.Headers["X-KickIt-Extension"].ToString().ToLowerInvariant();
    if (extension is not (".mov" or ".mp4" or ".m4v"))
        return Results.BadRequest(new { error = "Choose a MOV, MP4 or M4V movie." });
    var name = $"movie-{DateTime.UtcNow:yyyyMMdd-HHmmss}-{Guid.NewGuid():N}{extension}";
    var path = Path.Combine(movieDirectory, name);
    var temporaryPath = path + ".uploading";
    if (context.Items["UploadSource"] is not UploadSource source) throw new InvalidOperationException("Upload attribution was not validated.");
    var output = new FileStream(temporaryPath, FileMode.CreateNew, FileAccess.Write, FileShare.None, 65536, FileOptions.Asynchronous);
    try
    {
        await using (output)
        {
            await context.Request.Body.CopyToAsync(output, context.RequestAborted);
            if (output.Length != length) throw new IOException("The uploaded movie length did not match Content-Length.");
            await output.FlushAsync(context.RequestAborted);
        }
        uploadCatalog.Complete(name, source);
    }
    catch
    {
        File.Delete(path);
        File.Delete(temporaryPath);
        File.Delete(Path.Combine(configDirectory, "upload-metadata", name + ".json"));
        throw;
    }
    return Results.Json(new { file = name });
});

Console.WriteLine($"Local analyzer: https://{address}:8443/pose.html");
Console.WriteLine($"Movie uploads: https://{address}:8443/upload.html (500 MB per movie)");
Console.WriteLine($"Device and upload management: https://{address}:8443/manage.html");
Console.WriteLine($"Root certificate (install on each device): {certificatePath}");
Console.WriteLine($"Certificate SHA-256: {Convert.ToHexString(SHA256.HashData(ca.RawData))}");
Console.WriteLine($"Access code file: {tokenPath}");
if (homeCapture) Console.WriteLine("HOME CAPTURE: LAN recording, synchronization and uploads need no code. Management/deletion still require authentication.");
Console.WriteLine($"Recordings: {dataDirectory}");
Console.WriteLine($"Movies: {movieDirectory}");
await app.RunAsync();

static bool ValidRecording(JsonElement root)
{
    if (root.ValueKind != JsonValueKind.Object || !root.TryGetProperty("format", out var format) || format.ValueKind != JsonValueKind.String ||
        format.GetString() != "kickit-pose-landmarks" || !root.TryGetProperty("version", out var version) ||
        version.ValueKind != JsonValueKind.Number || !version.TryGetInt32(out var v) || v != 1 || !root.TryGetProperty("frames", out var frames) ||
        frames.ValueKind != JsonValueKind.Array || frames.GetArrayLength() is < 2 or > 3600) return false;
    double previous = -1;
    foreach (var frame in frames.EnumerateArray())
    {
        if (frame.ValueKind != JsonValueKind.Object || !frame.TryGetProperty("timeSeconds", out var time) ||
            time.ValueKind != JsonValueKind.Number || !time.TryGetDouble(out var t) || !double.IsFinite(t) ||
            t < 0 || t > 120 || t <= previous || !frame.TryGetProperty("landmarks", out var points) || !ValidPoints(points) ||
            !frame.TryGetProperty("worldLandmarks", out var world) || !ValidPoints(world)) return false;
        previous = t;
    }
    if (!ValidSequenceEvents(root)) return false;
    if (root.TryGetProperty("synchronization", out var sync) && sync.ValueKind == JsonValueKind.Object &&
        !ValidSequenceEvents(sync)) return false;
    return true;
}

static bool ValidSequenceEvents(JsonElement owner)
{
    if (!owner.TryGetProperty("sequenceEvents", out var events)) return true;
    if (events.ValueKind != JsonValueKind.Array || events.GetArrayLength() > 1) return false;
    foreach (var marker in events.EnumerateArray())
    {
        if (marker.ValueKind != JsonValueKind.Object ||
            !marker.TryGetProperty("type", out var type) || type.ValueKind != JsonValueKind.String || type.GetString() != "double-clap" ||
            !marker.TryGetProperty("sourceParticipantId", out var source) || source.ValueKind != JsonValueKind.String ||
            source.GetString() is not { Length: > 0 and <= 64 }) return false;
        var times = new double[3];
        var keys = new[] { "firstTimeSeconds", "timeSeconds", "uncertaintyMs" };
        for (var i = 0; i < keys.Length; i++)
            if (!marker.TryGetProperty(keys[i], out var value) || value.ValueKind != JsonValueKind.Number ||
                !value.TryGetDouble(out times[i]) || !double.IsFinite(times[i])) return false;
        if (times[0] < 0 || times[1] > 120 || times[1] - times[0] < .18 - 1e-6 ||
            times[1] - times[0] > 1.2 + 1e-6 || times[2] is < 0 or > 100) return false;
    }
    return true;
}

static bool ValidPoints(JsonElement points)
{
    if (points.ValueKind != JsonValueKind.Array || points.GetArrayLength() != 33) return false;
    foreach (var point in points.EnumerateArray())
    {
        if (point.ValueKind != JsonValueKind.Object) return false;
        foreach (var coordinate in new[] { "x", "y", "z" })
            if (!point.TryGetProperty(coordinate, out var value) || value.ValueKind != JsonValueKind.Number ||
                !value.TryGetDouble(out var number) || !double.IsFinite(number)) return false;
        if (point.TryGetProperty("visibility", out var visibility) &&
            (visibility.ValueKind != JsonValueKind.Number || !visibility.TryGetDouble(out var n) || !double.IsFinite(n) || n < 0 || n > 1)) return false;
    }
    return true;
}
