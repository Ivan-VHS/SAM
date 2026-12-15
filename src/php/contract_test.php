<?php
declare(strict_types=1);

require_once __DIR__ . '/WebhookArbiter.php';
require_once __DIR__ . '/ResourceSafety.php';

use Sam\Policy\WebhookArbiter;
use Sam\Safety\BorrowMode;
use Sam\Safety\CapabilityRequest;
use Sam\Safety\DynamicCallRegistry;
use Sam\Safety\DynamicParameter;
use Sam\Safety\EffectOperation;
use Sam\Safety\HostCapabilityAuthority;
use Sam\Safety\OwnershipMode;
use Sam\Safety\ResourceKind;
use Sam\Safety\ResourceOwner;
use Sam\Safety\ResourceSafetyException;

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


// Linear ownership and scoped borrow conformance.
$owner = ResourceOwner::create(41, ResourceKind::Memory, ['read', 'write', 'move', 'release']);
$sharedA = $owner->borrow(BorrowMode::Shared);
$sharedB = $owner->borrow(BorrowMode::Shared);
if ($sharedA->read() !== 41) throw new RuntimeException('shared borrow failed');
try {
    $owner->move();
    throw new RuntimeException('move while borrowed was accepted');
} catch (ResourceSafetyException $error) {
    if ($error->codeName !== 'borrow-conflict') throw $error;
}
$sharedA->close();
$sharedB->close();
$exclusive = $owner->borrow(BorrowMode::Exclusive);
try {
    $owner->read();
    throw new RuntimeException('owner read during exclusive borrow was accepted');
} catch (ResourceSafetyException $error) {
    if ($error->codeName !== 'borrow-conflict') throw $error;
}
$exclusive->write(42);
$exclusive->close();
if ($owner->read() !== 42) throw new RuntimeException('exclusive borrow write was lost');

$dynamic = new DynamicCallRegistry();
$dynamic->register(
    'storage.consume',
    'v1(move:Memory)->int',
    [[
        'ownership' => OwnershipMode::Move,
        'validate' => static fn(mixed $value): bool => $value instanceof ResourceOwner,
    ]],
    [EffectOperation::FilesystemRead],
    static fn(mixed $value): bool => is_int($value),
    static fn(array $values): int => $values[0]->read(),
);
$target = ResourceOwner::create(77, ResourceKind::Memory, ['read', 'move', 'release']);
$authority = new HostCapabilityAuthority();
try {
    $dynamic->dispatch(
        'storage.consume', 'v1(move:Memory)->int', [$target], $authority, [],
        'sam-host', 'storage/log', 'file-1', 3, 0, 64, 10
    );
    throw new RuntimeException('declared effect granted a call without host authority');
} catch (ResourceSafetyException $error) {
    if ($error->codeName !== 'missing-grant') throw $error;
}
if ($target->read() !== 77) throw new RuntimeException('failed capability admission consumed owner');
$request = new CapabilityRequest(
    'sam-host', 'storage/log', 'file-1', 3,
    EffectOperation::FilesystemRead, 0, 64
);
$token = $authority->issue($request, 100, 1);
$result = $dynamic->dispatch(
    'storage.consume', 'v1(move:Memory)->int', [$target], $authority,
    [EffectOperation::FilesystemRead->value => $token],
    'sam-host', 'storage/log', 'file-1', 3, 0, 64, 10
);
if ($result !== 77) throw new RuntimeException('authorized dynamic call failed');
try {
    $target->read();
    throw new RuntimeException('moved-from owner remained valid');
} catch (ResourceSafetyException $error) {
    if ($error->codeName !== 'stale-owner') throw $error;
}

echo "SAM_PHP_RESOURCE_SAFETY:PASS\\n";
