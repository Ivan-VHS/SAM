<?php
declare(strict_types=1);

namespace Sam\Policy;

final class WebhookArbiter
{
    private const BLOCKING_LABELS = [
        'do-not-merge', 'wip', 'hold', 'security-review-pending',
    ];

    public function shouldAutoMergeFleetPr(array $pr): bool
    {
        if (($pr['state'] ?? '') !== 'OPEN') return false;
        if (($pr['isDraft'] ?? true) !== false) return false;
        if (($pr['checksPresent'] ?? false) !== true) return false;
        if (($pr['checksGreen'] ?? false) !== true) return false;
        if (($pr['threadsResolved'] ?? false) !== true) return false;
        if (($pr['autoMergeIntent'] ?? false) !== true) return false;
        if ((int)($pr['approvals'] ?? 0) < max(1, (int)($pr['requiredApprovals'] ?? 1))) return false;

        $labels = array_map('strtolower', $pr['labels'] ?? []);
        if (array_intersect(self::BLOCKING_LABELS, $labels) !== []) return false;

        return self::isConventionalTitle((string)($pr['title'] ?? ''));
    }

    private static function isConventionalTitle(string $title): bool
    {
        return preg_match(
            '/^(feat|fix|chore|perf|refactor|test|docs|ci|revert)(\([^)]+\))?!?:\s+\S.+$/i',
            $title
        ) === 1;
    }
}
