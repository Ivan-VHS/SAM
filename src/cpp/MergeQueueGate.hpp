#pragma once

#include <string>
#include <vector>

namespace sam::policy {

enum class PrState {
    Draft,
    OpenReview,
    QueuedLocked,
    Merged,
    Released,
    Closed
};

enum class RiskTier {
    Tier0ZeroRisk,
    Tier1LowRisk,
    Tier2MediumRisk,
    Tier3HighRisk
};

struct PullRequestContext {
    std::string id;
    PrState state{PrState::Draft};
    std::string conventional_title;
    bool checks_present{false};
    bool ci_green{false};
    int approvals{0};
    int required_approvals{1};
    bool all_threads_resolved{false};
    bool has_auto_merge_intent{false};
    std::vector<std::string> labels;
    std::vector<std::string> changed_paths;
    std::string head_sha;
};

struct RepositoryPermissionPolicy {
    bool auto_merge_enabled{false};
    bool force_push_enabled{false};
    std::vector<std::string> allowed_merge_methods;
};

struct GateDecision {
    bool allowed{false};
    std::string reason;
    RiskTier risk{RiskTier::Tier1LowRisk};
};

[[nodiscard]] RiskTier classify_risk(const std::vector<std::string>& changed_paths);
[[nodiscard]] GateDecision evaluate_can_queue(const PullRequestContext& pr);
[[nodiscard]] bool can_use_repository_permissions(
    const RepositoryPermissionPolicy& policy,
    const std::string& merge_method);
[[nodiscard]] bool has_conventional_title(const std::string& title);

} // namespace sam::policy
