using Sam.Policy;

static PullRequestContext Eligible() => new(
    "PR-1", PrState.OpenReview, "feat(queue): add safe gate",
    true, true, 1, 1, true, true, Array.Empty<string>(), new[] { "src/queue.cs" });

var accepted = MergeQueueGate.EvaluateCanQueue(Eligible());
if (!accepted.Allowed) throw new InvalidOperationException(accepted.Reason);

var blocked = MergeQueueGate.EvaluateCanQueue(Eligible() with { CiGreen = false });
if (blocked.Allowed) throw new InvalidOperationException("red CI must block queue admission");

var permissions = new RepositoryPermissionPolicy(true, true, new[] { "squash", "merge", "rebase" });
if (!permissions.ForcePushEnabled || !MergeQueueGate.CanUseRepositoryPermissions(permissions, "squash"))
    throw new InvalidOperationException("repository permissions do not match the SAM policy");

if (!ZigQueueGuard.TryReserve(128u, 32u, 16u, out uint queueRemaining) || queueRemaining != 80u)
    throw new InvalidOperationException("Zig queue reservation interop returned an invalid remaining capacity.");
if (ZigQueueGuard.TryReserve(8u, 9u, 0u, out _))
    throw new InvalidOperationException("Zig queue guard accepted corrupt queue state.");

Console.WriteLine("SAM_CSHARP_CONTRACT:PASS");


// Linear resource, borrow and host-authority conformance.
var memoryOwner = ResourceOwner<int>.Create(
    41, ResourceKind.Memory,
    ResourceRights.Read | ResourceRights.Write | ResourceRights.Move | ResourceRights.Release);
var sharedOne = memoryOwner.Borrow(BorrowMode.Shared);
var sharedTwo = memoryOwner.Borrow(BorrowMode.Shared);
if (sharedOne.Read() != 41) throw new InvalidOperationException("shared borrow lost value");
try
{
    memoryOwner.Move();
    throw new InvalidOperationException("move with active borrows must fail");
}
catch (ResourceSafetyException error) when (error.Code == "borrow-conflict") { }
sharedOne.Dispose();
sharedTwo.Dispose();
var exclusive = memoryOwner.Borrow(BorrowMode.Exclusive);
try
{
    memoryOwner.Read();
    throw new InvalidOperationException("exclusive borrow must block owner reads");
}
catch (ResourceSafetyException error) when (error.Code == "borrow-conflict") { }
exclusive.Write(42);
exclusive.Dispose();
if (memoryOwner.Read() != 42) throw new InvalidOperationException("exclusive borrow write was not retained");

var registry = new DynamicCallRegistry();
registry.Register("storage.read", new DynamicCallContract(
    "v1(move:Memory)->int",
    new[] { new DynamicParameter(typeof(ResourceOwner<int>), DynamicOwnership.Move) },
    new[] { EffectOperation.FilesystemRead },
    typeof(int),
    values => ((ResourceOwner<int>)values[0]!).Read()));
var authority = new HostCapabilityAuthority();
var capabilityRequest = new CapabilityRequest(
    "sam-host", "storage/log", "file-1", 3,
    EffectOperation.FilesystemRead, 0, 64);
var oldOwner = ResourceOwner<int>.Create(
    77, ResourceKind.Memory,
    ResourceRights.Read | ResourceRights.Move | ResourceRights.Release);
try
{
    registry.Dispatch("storage.read", "v1(move:Memory)->int", new object?[] { oldOwner },
        authority, new Dictionary<EffectOperation, CapabilityToken>(),
        "sam-host", "storage/log", "file-1", 3, 0, 64, 10);
    throw new InvalidOperationException("declared effects must not authorize a host call");
}
catch (ResourceSafetyException error) when (error.Code == "missing-grant") { }
if (oldOwner.Read() != 77) throw new InvalidOperationException("failed admission consumed the owner");

var grant = authority.Issue(capabilityRequest, expiresAt: 100, quota: 1);
var authorizedResult = registry.Dispatch(
    "storage.read", "v1(move:Memory)->int", new object?[] { oldOwner },
    authority, new Dictionary<EffectOperation, CapabilityToken>
    {
        [EffectOperation.FilesystemRead] = grant
    },
    "sam-host", "storage/log", "file-1", 3, 0, 64, 10);
if (!Equals(authorizedResult, 77)) throw new InvalidOperationException("authorized dispatch failed");
try
{
    oldOwner.Read();
    throw new InvalidOperationException("moved-from owner must be stale");
}
catch (ResourceSafetyException error) when (error.Code == "stale-owner") { }

Console.WriteLine("SAM_CSHARP_RESOURCE_SAFETY:PASS");


// Managed DLL artifact inspection is read-only; it does not load extensions into the policy process.
var policyAssemblyPath = typeof(MergeQueueGate).Assembly.Location;
var managedArtifact = ManagedAssemblyArtifacts.Inspect(policyAssemblyPath);
if (!managedArtifact.FullPath.EndsWith(".dll", StringComparison.OrdinalIgnoreCase)
    || managedArtifact.ClrHeaderRva == 0
    || managedArtifact.Sha256.Length != 64)
    throw new InvalidOperationException("SAM policy assembly must be a valid managed DLL artifact");

var pinnedArtifact = ManagedAssemblyArtifacts.Verify(policyAssemblyPath, managedArtifact.Sha256);
if (!string.Equals(pinnedArtifact.Sha256, managedArtifact.Sha256, StringComparison.Ordinal))
    throw new InvalidOperationException("SAM assembly digest verification was not stable");

try
{
    ManagedAssemblyArtifacts.Verify(policyAssemblyPath, new string('0', 64));
    throw new InvalidOperationException("a mismatched managed DLL digest must fail closed");
}
catch (InvalidDataException error) when (error.Message.Contains("SHA-256", StringComparison.Ordinal))
{
}

Console.WriteLine("SAM_MANAGED_DLL_ARTIFACTS:PASS");
