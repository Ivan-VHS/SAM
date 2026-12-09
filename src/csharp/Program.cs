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

Console.WriteLine("SAM_CSHARP_CONTRACT:PASS");
