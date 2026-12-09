<?php
declare(strict_types=1);

require_once __DIR__ . '/WebhookArbiter.php';

use Sam\Policy\WebhookArbiter;

$gate = new WebhookArbiter();
$eligible = [
    'state' => 'OPEN', 'isDraft' => false, 'checksPresent' => true,
    'checksGreen' => true, 'approvals' => 1, 'requiredApprovals' => 1,
    'threadsResolved' => true, 'autoMergeIntent' => true,
    'labels' => [], 'title' => 'feat(queue): safe auto merge',
];
if (!$gate->shouldAutoMergeFleetPr($eligible)) {
    throw new RuntimeException('eligible PR was rejected');
}
$eligible['checksGreen'] = false;
if ($gate->shouldAutoMergeFleetPr($eligible)) {
    throw new RuntimeException('red checks must reject the PR');
}
echo "SAM_PHP_CONTRACT:PASS\n";
