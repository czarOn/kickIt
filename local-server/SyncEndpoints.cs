using System.Diagnostics;
using Microsoft.AspNetCore.Http.HttpResults;

public static class SyncEndpoints
{
    public static void MapSync(this WebApplication app)
    {
        var group = app.MapGroup("/api/sync");
        group.MapPost("/participants", Results<Created<SyncResponse>, ProblemHttpResult> (
            JoinSyncRequest request, ISyncCoordinator coordinator, CancellationToken cancellationToken) =>
        {
            cancellationToken.ThrowIfCancellationRequested();
            if (request.DeviceName is { Length: > 60 } || request.DeviceName?.Any(char.IsControl) is true || request.DeviceId == Guid.Empty)
                return TypedResults.Problem("Use a valid device ID and a name of at most 60 characters.", statusCode: 400);
            var result = coordinator.Join(request);
            return result is null
                ? TypedResults.Problem("A capture is active or eight cameras are already joined.", statusCode: 409)
                : TypedResults.Created($"/api/sync/participants/{result.ParticipantId}", result);
        }).WithSummary("Join the private LAN camera timing group.");
        group.MapGet("/participants/{participantId:guid}", Results<Ok<SyncResponse>, ProblemHttpResult> (
            Guid participantId, ISyncCoordinator coordinator, CancellationToken cancellationToken) =>
        {
            cancellationToken.ThrowIfCancellationRequested();
            var result = coordinator.Get(participantId);
            return result is null
                ? TypedResults.Problem("Camera membership expired. Join again.", statusCode: 404)
                : TypedResults.Ok(result);
        }).WithSummary("Inspect a joined camera's timing group without refreshing its readiness.");
        group.MapPost("/poll", Results<Ok<SyncResponse>, ProblemHttpResult> (
            PollSyncRequest request, ISyncCoordinator coordinator, CancellationToken cancellationToken) =>
        {
            cancellationToken.ThrowIfCancellationRequested();
            if (request.UncertaintyMs is not >= 0 or > 100)
                return TypedResults.Problem("Timing uncertainty must be between 0 and 100 ms.", statusCode: 400);
            var result = coordinator.Poll(request);
            return result is null
                ? TypedResults.Problem("Camera membership expired. Join again.", statusCode: 404)
                : TypedResults.Ok(result);
        }).WithSummary("Refresh camera readiness and receive a server clock signal and shared schedule.");
        group.MapPost("/start", Results<Ok<SyncResponse>, ProblemHttpResult> (
            SyncParticipantRequest request, ISyncCoordinator coordinator, CancellationToken cancellationToken) =>
        {
            cancellationToken.ThrowIfCancellationRequested();
            var result = coordinator.Start(request.ParticipantId);
            return result is null
                ? TypedResults.Problem("Join first and wait until every joined camera is ready with a fresh clock estimate.", statusCode: 409)
                : TypedResults.Ok(result);
        }).WithSummary("Schedule all ready cameras to start in three seconds; duplicate triggers share one schedule.");
        group.MapPost("/stop", Results<Ok<SyncResponse>, ProblemHttpResult> (
            SyncParticipantRequest request, ISyncCoordinator coordinator, CancellationToken cancellationToken) =>
        {
            cancellationToken.ThrowIfCancellationRequested();
            var result = coordinator.Stop(request.ParticipantId);
            return result is null
                ? TypedResults.Problem("There is no shared capture for this camera to stop.", statusCode: 409)
                : TypedResults.Ok(result);
        }).WithSummary("Schedule a shared stop in one second, or cancel a pending start.");
        group.MapPost("/sequence-clap", Results<Ok<SyncResponse>, ProblemHttpResult> (
            SequenceClapRequest request, ISyncCoordinator coordinator, CancellationToken cancellationToken) =>
        {
            cancellationToken.ThrowIfCancellationRequested();
            if (!double.IsFinite(request.FirstTimeMs) || !double.IsFinite(request.SecondTimeMs) ||
                request.SecondTimeMs - request.FirstTimeMs is < 180 or > 1200 ||
                !double.IsFinite(request.UncertaintyMs) || request.UncertaintyMs is < 0 or > 100)
                return TypedResults.Problem("Provide two clap times 180–1200 ms apart and uncertainty between 0 and 100 ms.", statusCode: 400);
            var result = coordinator.MarkClap(request);
            return result is null
                ? TypedResults.Problem("Mark only an active matching session, using recent capture times. A sequence marker already recorded by another trigger cannot be replaced.", statusCode: 409)
                : TypedResults.Ok(result);
        }).WithSummary("Share one double-clap sequence marker with every recording camera; no audio is stored.")
          .WithDescription("Start all cameras before arming one microphone. Times use the frozen capture clock, not request arrival. Exact retries are idempotent.");
        group.MapPost("/leave", (SyncParticipantRequest request, ISyncCoordinator coordinator, CancellationToken cancellationToken) =>
        {
            cancellationToken.ThrowIfCancellationRequested();
            coordinator.Leave(request.ParticipantId);
            return TypedResults.NoContent();
        }).WithSummary("Remove this camera from the timing group.");
    }
}

/// <summary>Identifies a camera joined to the timing group.</summary>
public sealed record SyncParticipantRequest(Guid ParticipantId);
/// <summary>Optional stable browser device identity for joining and attributing uploads.</summary>
public sealed record JoinSyncRequest(Guid? DeviceId, string? DeviceName);
/// <summary>Refreshes camera readiness and its current clock-estimation uncertainty.</summary>
public sealed record PollSyncRequest(Guid ParticipantId, bool Ready, double UncertaintyMs);
/// <summary>A camera's readiness at the server.</summary>
public sealed record SyncCameraResponse(Guid ParticipantId, bool Ready, Guid? DeviceId, string? DeviceName);
/// <summary>Detected double-clap times mapped to the shared monotonic server clock.</summary>
public sealed record SequenceClapRequest(Guid ParticipantId, Guid SessionId, double FirstTimeMs, double SecondTimeMs, double UncertaintyMs);
/// <summary>The immutable sequence marker for one active recording session; contains no audio.</summary>
public sealed record SequenceClapResponse(Guid SourceParticipantId, double FirstTimeMs, double SecondTimeMs, double UncertaintyMs);
/// <summary>A monotonic server clock signal and the current shared capture schedule, in Unix milliseconds.</summary>
public sealed record SyncResponse(Guid ClockId, Guid ParticipantId, double ServerTimeMs, Guid? SessionId,
    double? StartTimeMs, double? StopTimeMs, long Revision, SyncCameraResponse[] Cameras, Guid[] Participants,
    SequenceClapResponse? SequenceClap);

public interface ISyncCoordinator
{
    SyncResponse? Join(JoinSyncRequest request);
    SyncCameraResponse[] Cameras();
    SyncResponse? Get(Guid participantId);
    SyncResponse? Poll(PollSyncRequest request);
    SyncResponse? Start(Guid participantId);
    SyncResponse? Stop(Guid participantId);
    SyncResponse? MarkClap(SequenceClapRequest request);
    void Leave(Guid participantId);
}

public sealed class SyncCoordinator : ISyncCoordinator
{
    private sealed record Camera(double LastSeen, bool Ready, Guid? DeviceId, string? DeviceName);
    private readonly object gate = new();
    private readonly Dictionary<Guid, Camera> cameras = new();
    private readonly Guid clockId = Guid.NewGuid();
    private readonly double epoch = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
    private readonly Stopwatch clock = Stopwatch.StartNew();
    private Guid? sessionId;
    private double? start;
    private double? stop;
    private long revision;
    private Guid[] participants = [];
    private SequenceClapResponse? sequenceClap;
    private double Now => epoch + clock.Elapsed.TotalMilliseconds;
    private bool Active(double now) => sessionId.HasValue && now < stop;

    private void Prune(double now)
    {
        // Membership lasts until explicit leave, manager disconnect, or server restart.
    }

    private void StopForDepartingCamera(Guid id, double now)
    {
        if (!Active(now) || !participants.Contains(id)) return;
        stop = Math.Min(stop!.Value, now < start ? now : now + 1_000);
        revision++;
    }

    private SyncResponse Snapshot(Guid id, double now) => new(clockId, id, now, sessionId, start, stop, revision,
        cameras.Select(pair => new SyncCameraResponse(pair.Key, pair.Value.Ready && now - pair.Value.LastSeen <= 2_000,
            pair.Value.DeviceId, pair.Value.DeviceName)).ToArray(),
        participants.ToArray(), sequenceClap);

    public SyncResponse? Join(JoinSyncRequest request)
    {
        lock (gate)
        {
            var now = Now;
            Prune(now);
            if (Active(now)) return null;
            if (request.DeviceId is not null)
            {
                var existing = cameras.FirstOrDefault(pair => pair.Value.DeviceId == request.DeviceId);
                if (existing.Key != Guid.Empty)
                {
                    cameras[existing.Key] = new Camera(now, false, request.DeviceId, request.DeviceName?.Trim());
                    return Snapshot(existing.Key, now);
                }
            }
            if (cameras.Count >= 8) return null;
            var id = Guid.NewGuid();
            cameras.Add(id, new Camera(now, false, request.DeviceId, request.DeviceName?.Trim()));
            return Snapshot(id, now);
        }
    }

    public SyncResponse? Poll(PollSyncRequest request)
    {
        lock (gate)
        {
            var now = Now;
            Prune(now);
            if (!cameras.ContainsKey(request.ParticipantId)) return null;
            cameras[request.ParticipantId] = cameras[request.ParticipantId] with { LastSeen = now, Ready = request.Ready };
            return Snapshot(request.ParticipantId, now);
        }
    }

    public SyncResponse? Get(Guid participantId)
    {
        lock (gate)
        {
            var now = Now;
            Prune(now);
            return cameras.ContainsKey(participantId) ? Snapshot(participantId, now) : null;
        }
    }

    public SyncCameraResponse[] Cameras()
    {
        lock (gate)
        {
            var now = Now;
            Prune(now);
            return Snapshot(Guid.Empty, now).Cameras;
        }
    }

    public SyncResponse? Start(Guid participantId)
    {
        lock (gate)
        {
            var now = Now;
            Prune(now);
            if (!cameras.ContainsKey(participantId)) return null;
            if (Active(now))
                return participants.Contains(participantId) ? Snapshot(participantId, now) : null;
            if (cameras.Values.Any(camera => !camera.Ready || now - camera.LastSeen > 2_000)) return null;
            sessionId = Guid.NewGuid();
            start = now + 3_000;
            stop = start + 120_000;
            participants = cameras.Keys.ToArray();
            sequenceClap = null;
            revision++;
            return Snapshot(participantId, now);
        }
    }

    public SyncResponse? Stop(Guid participantId)
    {
        lock (gate)
        {
            var now = Now;
            Prune(now);
            if (!cameras.ContainsKey(participantId) || !Active(now) || !participants.Contains(participantId)) return null;
            // A stop before the shared start cancels the countdown instead of creating a short capture.
            stop = Math.Min(stop!.Value, now < start ? now : now + 1_000);
            revision++;
            return Snapshot(participantId, now);
        }
    }

    public SyncResponse? MarkClap(SequenceClapRequest request)
    {
        lock (gate)
        {
            var now = Now;
            if (!cameras.ContainsKey(request.ParticipantId) || !participants.Contains(request.ParticipantId) ||
                request.SessionId != sessionId) return null;
            var marker = new SequenceClapResponse(request.ParticipantId, request.FirstTimeMs, request.SecondTimeMs, request.UncertaintyMs);
            if (sequenceClap is not null) return sequenceClap == marker ? Snapshot(request.ParticipantId, now) : null;
            if (!Active(now) || now < start || request.FirstTimeMs < start ||
                request.SecondTimeMs > now + request.UncertaintyMs || now - request.SecondTimeMs > 5000 ||
                request.SecondTimeMs >= stop) return null;
            sequenceClap = marker;
            revision++;
            return Snapshot(request.ParticipantId, now);
        }
    }

    public void Leave(Guid participantId)
    {
        lock (gate)
        {
            if (cameras.Remove(participantId)) StopForDepartingCamera(participantId, Now);
        }
    }
}
