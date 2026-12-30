#include "MergeQueueGate.hpp"

#include <cstdlib>
#include <iostream>
#include <string>

namespace {

int failures = 0;

void check(bool condition, const std::string& description)
{
    if (!condition) {
        std::cerr << "FAIL: " << description << '\n';
        ++failures;
    }
}

sam::policy::PullRequestContext eligible()
{
    using sam::policy::PrState;
    return {
        "PR-1",
        PrState::OpenReview,
        "feat(queue): add safe gate",
        true,
        true,
        1,
        1,
        true,
        true,
        {},
        {"src/queue.cpp"},
        "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    };
}

} // namespace

int main()
{
    using namespace sam::policy;

    const auto accepted = evaluate_can_queue(eligible());
    check(accepted.allowed, "eligible pull request is admitted");
    check(accepted.risk == RiskTier::Tier1LowRisk, "source change is low risk");

    auto pr = eligible();
    pr.id.clear();
    check(!evaluate_can_queue(pr).allowed, "missing pull request identity fails closed");

    pr = eligible();
    pr.head_sha = "main";
    check(!evaluate_can_queue(pr).allowed, "branch names are not acceptable head identities");

    pr = eligible();
    pr.head_sha = std::string(64, 'b');
    check(evaluate_can_queue(pr).allowed, "full SHA-256 head identity is accepted");

    pr = eligible();
    pr.head_sha = std::string(40, 'G');
    check(!evaluate_can_queue(pr).allowed, "non-hexadecimal head identities fail closed");

    pr = eligible();
    pr.state = PrState::Draft;
    check(!evaluate_can_queue(pr).allowed, "draft pull requests are rejected");
    pr = eligible();
    pr.checks_present = false;
    check(!evaluate_can_queue(pr).allowed, "missing checks reject queue admission");
    pr = eligible();
    pr.required_approvals = 0;
    pr.approvals = 0;
    check(!evaluate_can_queue(pr).allowed, "approval floor remains at least one");

    pr = eligible();
    pr.ci_green = false;
    check(!evaluate_can_queue(pr).allowed, "red CI rejects queue admission");

    pr = eligible();
    pr.approvals = 0;
    check(!evaluate_can_queue(pr).allowed, "missing approval rejects queue admission");

    pr = eligible();
    pr.all_threads_resolved = false;
    check(!evaluate_can_queue(pr).allowed, "unresolved review threads reject admission");

    pr = eligible();
    pr.has_auto_merge_intent = false;
    check(!evaluate_can_queue(pr).allowed, "missing auto-merge intent rejects admission");

    pr = eligible();
    pr.labels = {"SeCuRiTy-ReViEw-PeNdInG"};
    check(!evaluate_can_queue(pr).allowed, "blocking labels are case-insensitive");

    pr = eligible();
    pr.conventional_title = "feature(queue): wrong prefix";
    check(!evaluate_can_queue(pr).allowed, "invalid Conventional Commit prefix is rejected");

    pr = eligible();
    pr.changed_paths = {".github/workflows/ci.yml"};
    check(classify_risk(pr.changed_paths) == RiskTier::Tier3HighRisk, "workflow changes are high risk");

    check(classify_risk({"packages/runtime/file.cpp"}) == RiskTier::Tier2MediumRisk,
          "package changes are medium risk");
    check(classify_risk({"docs/guide.md", ".github/renovate.json"}) == RiskTier::Tier0ZeroRisk,
          "documentation-only changes are zero risk");

    check(has_conventional_title("feat(queue)!: change gate"), "scoped breaking title is valid");
    check(!has_conventional_title(" feat: leading whitespace"), "title whitespace is rejected");
    check(!has_conventional_title("feat: "), "empty title summary is rejected");

    const RepositoryPermissionPolicy permissions{
        true, false, {"squash", "merge", "rebase"}
    };
    check(can_use_repository_permissions(permissions, "SQUASH"),
          "merge-method lookup is case-insensitive");
    check(!can_use_repository_permissions(
              RepositoryPermissionPolicy{false, true, {"squash"}}, "squash"),
          "disabled auto-merge rejects repository-method use");
    check(!can_use_repository_permissions(
              RepositoryPermissionPolicy{true, true, {"squash"}}, "squash"),
          "force-push enabled policy is rejected for safe auto-merge");

    if (failures != 0) {
        std::cerr << failures << " C++ policy test(s) failed\n";
        return EXIT_FAILURE;
    }

    std::cout << "SAM_CPP_POLICY_CONTRACT:PASS\n";
    return EXIT_SUCCESS;
}
