#include "MergeQueueGate.hpp"

#include <algorithm>
#include <cctype>
#include <iterator>
#include <string_view>
#include <utility>

namespace sam::policy {
namespace {

[[nodiscard]] bool equals_ignore_case(std::string_view lhs, std::string_view rhs)
{
    if (lhs.size() != rhs.size()) {
        return false;
    }
    return std::equal(lhs.begin(), lhs.end(), rhs.begin(), [](char left, char right) {
        return std::tolower(static_cast<unsigned char>(left)) ==
               std::tolower(static_cast<unsigned char>(right));
    });
}

[[nodiscard]] bool contains_ignore_case(std::string_view value, std::string_view fragment)
{
    const auto value_size = value.size();
    const auto fragment_size = fragment.size();
    if (fragment_size > value_size) {
        return false;
    }
    for (std::size_t index = 0; index <= value_size - fragment_size; ++index) {
        if (equals_ignore_case(value.substr(index, fragment_size), fragment)) {
            return true;
        }
    }
    return false;
}

[[nodiscard]] bool starts_with_ignore_case(std::string_view value, std::string_view prefix)
{
    return value.size() >= prefix.size() &&
           equals_ignore_case(value.substr(0, prefix.size()), prefix);
}

[[nodiscard]] bool has_full_commit_sha(std::string_view value)
{
    if (value.size() != 40u && value.size() != 64u) {
        return false;
    }
    return std::all_of(value.begin(), value.end(), [](char character) {
        return (character >= '0' && character <= '9') ||
               (character >= 'a' && character <= 'f');
    });
}

[[nodiscard]] bool has_blocking_label(const std::vector<std::string>& labels)
{
    return std::any_of(labels.begin(), labels.end(), [](const std::string& label) {
        return equals_ignore_case(label, "do-not-merge") ||
               equals_ignore_case(label, "wip") ||
               equals_ignore_case(label, "hold") ||
               equals_ignore_case(label, "security-review-pending");
    });
}

[[nodiscard]] std::string eligible_reason(RiskTier tier)
{
    switch (tier) {
    case RiskTier::Tier0ZeroRisk: return "Eligible (Tier0ZeroRisk)";
    case RiskTier::Tier1LowRisk: return "Eligible (Tier1LowRisk)";
    case RiskTier::Tier2MediumRisk: return "Eligible (Tier2MediumRisk)";
    case RiskTier::Tier3HighRisk: return "Eligible (Tier3HighRisk)";
    }
    return "Eligible";
}

} // namespace

RiskTier classify_risk(const std::vector<std::string>& changed_paths)
{
    const bool high_risk = std::any_of(
        changed_paths.begin(), changed_paths.end(), [](const std::string& path) {
            return starts_with_ignore_case(path, ".github/workflows/") ||
                   equals_ignore_case(path, ".github/CODEOWNERS") ||
                   contains_ignore_case(path, "/auth/") ||
                   contains_ignore_case(path, "/billing/");
        });
    if (high_risk) {
        return RiskTier::Tier3HighRisk;
    }

    const bool medium_risk = std::any_of(
        changed_paths.begin(), changed_paths.end(), [](const std::string& path) {
            return starts_with_ignore_case(path, "packages/") ||
                   contains_ignore_case(path, "migrations/");
        });
    if (medium_risk) {
        return RiskTier::Tier2MediumRisk;
    }

    const bool zero_risk = !changed_paths.empty() &&
        std::all_of(changed_paths.begin(), changed_paths.end(), [](const std::string& path) {
            return starts_with_ignore_case(path, "docs/") ||
                   equals_ignore_case(path, ".github/renovate.json");
        });
    if (zero_risk) {
        return RiskTier::Tier0ZeroRisk;
    }

    return RiskTier::Tier1LowRisk;
}

GateDecision evaluate_can_queue(const PullRequestContext& pr)
{
    const RiskTier risk = classify_risk(pr.changed_paths);
    const auto denied = [risk](std::string reason) {
        return GateDecision{false, std::move(reason), risk};
    };

    if (pr.id.empty()) return denied("Missing pull request identity");
    if (!has_full_commit_sha(pr.head_sha)) return denied("Missing or invalid full pull request head SHA");
    if (pr.state != PrState::OpenReview) return denied("Invalid PR state");
    if (!pr.checks_present) return denied("Required checks are missing");
    if (!pr.ci_green) return denied("Required CI checks are not green");
    if (!pr.all_threads_resolved) return denied("Unresolved review threads remain");

    const int min_approvals = std::max(1, pr.required_approvals);
    if (pr.approvals < min_approvals) {
        return denied("Insufficient approvals: " + std::to_string(pr.approvals) +
                      "/" + std::to_string(min_approvals));
    }
    if (!pr.has_auto_merge_intent) return denied("Missing auto-merge intent");
    if (has_blocking_label(pr.labels)) return denied("Blocked by label");
    if (!has_conventional_title(pr.conventional_title)) {
        return denied("Title violates Conventional Commits");
    }

    return GateDecision{true, eligible_reason(risk), risk};
}

bool can_use_repository_permissions(
    const RepositoryPermissionPolicy& policy,
    const std::string& merge_method)
{
    return policy.auto_merge_enabled && !policy.force_push_enabled &&
        std::any_of(
            policy.allowed_merge_methods.begin(),
            policy.allowed_merge_methods.end(),
            [&](const std::string& method) {
                return equals_ignore_case(method, merge_method);
            });
}

bool has_conventional_title(const std::string& title)
{
    if (title.empty() ||
        std::isspace(static_cast<unsigned char>(title.front())) != 0 ||
        std::isspace(static_cast<unsigned char>(title.back())) != 0) {
        return false;
    }

    const auto colon = title.find(':');
    if (colon == std::string::npos || colon == 0 || colon == title.size() - 1) {
        return false;
    }

    std::string_view header(title.data(), colon);

    if (header.ends_with('!')) {
        header.remove_suffix(1);
    }

    const auto scope_start = header.find('(');
    if (scope_start != std::string_view::npos) {
        if (!header.ends_with(')') || scope_start == 0 ||
            scope_start == header.size() - 2) {
            return false;
        }
        header = header.substr(0, scope_start);
    }

    constexpr std::string_view prefixes[] = {
        "feat", "fix", "chore", "perf", "refactor", "test", "docs", "ci", "revert"
    };
    return std::any_of(std::begin(prefixes), std::end(prefixes), [&](std::string_view prefix) {
        return equals_ignore_case(header, prefix);
    });
}

} // namespace sam::policy
