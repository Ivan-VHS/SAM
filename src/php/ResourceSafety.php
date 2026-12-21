<?php
declare(strict_types=1);

namespace Sam\Safety;

use RuntimeException;
use Throwable;

final class ResourceSafetyException extends RuntimeException
{
    public function __construct(public readonly string $codeName, string $message)
    {
        parent::__construct($message);
    }
}

enum ResourceKind: string { case File = 'file'; case Memory = 'memory'; case Device = 'device'; case Dma = 'dma'; case Library = 'library'; case Process = 'process'; }
enum BorrowMode: string { case Shared = 'shared'; case Exclusive = 'exclusive'; }
enum OwnershipMode: string { case Value = 'value'; case BorrowShared = 'borrow_shared'; case BorrowExclusive = 'borrow_exclusive'; case Move = 'move'; }
enum EffectOperation: string {
    case ConsoleRead = 'console.read'; case ConsoleWrite = 'console.write';
    case FilesystemRead = 'filesystem.read'; case FilesystemWrite = 'filesystem.write';
    case NetworkReceive = 'network.receive'; case NetworkSend = 'network.send';
    case ProcessSpawn = 'process.spawn'; case NativeInvoke = 'native.invoke';
    case DeviceRead = 'device.read'; case DeviceWrite = 'device.write';
    case MemoryAllocate = 'memory.allocate'; case MemoryRelease = 'memory.release';
}

final class ResourceState
{
    public function __construct(
        public mixed $value,
        public readonly ResourceKind $kind,
        public readonly array $rights,
        public int $generation,
        public string $ownerId,
        public bool $active = true,
        public int $nextLease = 1,
        public array $leases = [],
    ) {}
}

interface LinearOwner
{
    public function canMove(): bool;
    public function canBorrow(BorrowMode $mode): bool;
    public function move(): self;
    public function borrow(BorrowMode $mode): ResourceLease;
}

final class ResourceOwner implements LinearOwner
{
    private bool $valid = true;

    private function __construct(
        private readonly ResourceState $state,
        private readonly int $generation,
        private readonly string $ownerId,
    ) {}

    public static function create(mixed $value, ResourceKind $kind, array $rights): self
    {
        $known = ['read', 'write', 'move', 'release', 'execute', 'manage'];
        if ($rights === [] || array_diff($rights, $known) !== []) {
            throw new ResourceSafetyException('invalid-rights', 'empty or unknown resource rights');
        }
        $ownerId = bin2hex(random_bytes(16));
        $state = new ResourceState($value, $kind, array_values(array_unique($rights)), 1, $ownerId);
        return new self($state, 1, $ownerId);
    }

    private function validate(?string $right = null): void
    {
        if (!$this->valid || !$this->state->active ||
            $this->state->generation !== $this->generation ||
            $this->state->ownerId !== $this->ownerId) {
            throw new ResourceSafetyException('stale-owner', 'owner was moved, released or invalidated');
        }
        if ($right !== null && !in_array($right, $this->state->rights, true)) {
            throw new ResourceSafetyException('permission-denied', 'resource right was not granted');
        }
    }

    public function kind(): ResourceKind { return $this->state->kind; }
    public function generation(): int { return $this->generation; }

    public function read(): mixed
    {
        $this->validate('read');
        if (in_array(BorrowMode::Exclusive->value, $this->state->leases, true)) {
            throw new ResourceSafetyException('borrow-conflict', 'exclusive borrow blocks owner reads');
        }
        return $this->state->value;
    }

    public function write(mixed $value): void
    {
        $this->validate('write');
        if ($this->state->leases !== []) throw new ResourceSafetyException('borrow-conflict', 'active borrow blocks owner write');
        $this->state->value = $value;
    }

    public function canMove(): bool
    {
        return $this->valid && $this->state->active &&
            $this->state->generation === $this->generation &&
            $this->state->ownerId === $this->ownerId &&
            in_array('move', $this->state->rights, true) &&
            $this->state->leases === [];
    }

    public function canBorrow(BorrowMode $mode): bool
    {
        if (!$this->valid || !$this->state->active ||
            $this->state->generation !== $this->generation ||
            $this->state->ownerId !== $this->ownerId) return false;
        $right = $mode === BorrowMode::Shared ? 'read' : 'write';
        if (!in_array($right, $this->state->rights, true)) return false;
        if ($mode === BorrowMode::Exclusive) return $this->state->leases === [];
        return !in_array(BorrowMode::Exclusive->value, $this->state->leases, true);
    }

    public function move(): self
    {
        $this->validate('move');
        if ($this->state->leases !== []) throw new ResourceSafetyException('borrow-conflict', 'cannot move while borrowed');
        $newOwnerId = bin2hex(random_bytes(16));
        $this->state->ownerId = $newOwnerId;
        $this->valid = false;
        return new self($this->state, $this->generation, $newOwnerId);
    }

    public function borrow(BorrowMode $mode): ResourceLease
    {
        $this->validate($mode === BorrowMode::Shared ? 'read' : 'write');
        if ($mode === BorrowMode::Exclusive && $this->state->leases !== []) {
            throw new ResourceSafetyException('borrow-conflict', 'exclusive borrow conflicts with active lease');
        }
        if ($mode === BorrowMode::Shared && in_array(BorrowMode::Exclusive->value, $this->state->leases, true)) {
            throw new ResourceSafetyException('borrow-conflict', 'shared borrow conflicts with exclusive lease');
        }
        $id = $this->state->nextLease++;
        $this->state->leases[$id] = $mode->value;
        return new ResourceLease($this->state, $this->generation, $id, $mode);
    }

    public function release(): void
    {
        $this->validate('release');
        if ($this->state->leases !== []) throw new ResourceSafetyException('borrow-conflict', 'cannot release while borrowed');
        $this->state->active = false;
        $this->state->ownerId = '';
        $this->state->generation++;
        $this->valid = false;
    }
}

final class ResourceLease
{
    private bool $active = true;

    public function __construct(
        private readonly ResourceState $state,
        private readonly int $generation,
        private readonly int $id,
        public readonly BorrowMode $mode,
    ) {}

    private function validate(): void
    {
        if (!$this->active || !$this->state->active ||
            $this->state->generation !== $this->generation ||
            ($this->state->leases[$this->id] ?? null) !== $this->mode->value) {
            throw new ResourceSafetyException('stale-lease', 'borrow lease expired');
        }
    }

    public function read(): mixed
    {
        $this->validate();
        return $this->state->value;
    }

    public function write(mixed $value): void
    {
        $this->validate();
        if ($this->mode !== BorrowMode::Exclusive) {
            throw new ResourceSafetyException('permission-denied', 'shared borrow is read-only');
        }
        $this->state->value = $value;
    }

    public function close(): void
    {
        $this->validate();
        unset($this->state->leases[$this->id]);
        $this->active = false;
    }
}

final class CapabilityRequest
{
    public function __construct(
        public readonly string $principal,
        public readonly string $resource,
        public readonly string $objectId,
        public readonly int $generation,
        public readonly EffectOperation $operation,
        public readonly int $rangeStart,
        public readonly int $rangeEnd,
    ) {}
}

final class CapabilityToken
{
    private function __construct(public readonly string $id) {}
    public static function issueToken(): self { return new self(bin2hex(random_bytes(24))); }
}

final class HostCapabilityAuthority
{
    private array $grants = [];

    public function issue(CapabilityRequest $request, int $expiresAt, int $quota): CapabilityToken
    {
        if ($request->principal === '' || $request->resource === '' || $request->objectId === '' ||
            $request->generation <= 0 || $request->rangeStart < 0 ||
            $request->rangeEnd <= $request->rangeStart || $expiresAt <= 0 || $quota <= 0) {
            throw new ResourceSafetyException('invalid-grant', 'capability grant malformed');
        }
        $token = CapabilityToken::issueToken();
        $this->grants[$token->id] = ['request' => $request, 'expires' => $expiresAt, 'remaining' => $quota];
        return $token;
    }

    public function authorizeBatch(array $requests, int $now): void
    {
        $selected = [];
        $seen = [];
        foreach ($requests as [$token, $request]) {
            if (!$token instanceof CapabilityToken || !$request instanceof CapabilityRequest) {
                throw new ResourceSafetyException('missing-grant', 'invalid capability request');
            }
            if (isset($seen[$token->id])) throw new ResourceSafetyException('duplicate-grant', 'grant reused in batch');
            $seen[$token->id] = true;
            $grant = $this->grants[$token->id] ?? null;
            if ($grant === null) throw new ResourceSafetyException('missing-grant', 'effect has no host grant');
            /** @var CapabilityRequest $actual */
            $actual = $grant['request'];
            if ($grant['expires'] <= $now) throw new ResourceSafetyException('expired-grant', 'capability expired');
            if ($actual->principal !== $request->principal || $actual->resource !== $request->resource) {
                throw new ResourceSafetyException('wrong-principal', 'principal/resource mismatch');
            }
            if ($actual->objectId !== $request->objectId || $actual->generation !== $request->generation) {
                throw new ResourceSafetyException('wrong-object', 'object generation mismatch');
            }
            if ($actual->operation !== $request->operation) throw new ResourceSafetyException('wrong-operation', 'operation not granted');
            if ($request->rangeStart < $actual->rangeStart || $request->rangeEnd > $actual->rangeEnd ||
                $request->rangeEnd <= $request->rangeStart) throw new ResourceSafetyException('out-of-range', 'range outside grant');
            if ($grant['remaining'] <= 0) throw new ResourceSafetyException('quota-exceeded', 'operation quota exhausted');
            $selected[] = $token->id;
        }
        foreach ($selected as $id) $this->grants[$id]['remaining']--;
    }
}

final class DynamicCallRegistry
{
    private array $entries = [];

    public function register(
        string $name,
        string $signature,
        array $parameters,
        array $effects,
        callable $validateResult,
        callable $implementation,
    ): void {
        if ($name === '' || $signature === '' || isset($this->entries[$name]) ||
            count(array_unique(array_map(fn($e) => $e->value, $effects)) ) !== count($effects)) {
            throw new ResourceSafetyException('invalid-registration', 'dynamic registration invalid or duplicate');
        }
        $this->entries[$name] = compact('signature', 'parameters', 'effects', 'validateResult', 'implementation');
    }

    public function dispatch(
        string $name,
        string $signature,
        array $arguments,
        HostCapabilityAuthority $authority,
        array $grants,
        string $principal,
        string $resource,
        string $objectId,
        int $generation,
        int $rangeStart,
        int $rangeEnd,
        int $now,
    ): mixed {
        $contract = $this->entries[$name] ?? null;
        if ($contract === null) throw new ResourceSafetyException('unknown-symbol', 'dynamic symbol not registered');
        if ($contract['signature'] !== $signature || count($arguments) !== count($contract['parameters'])) {
            throw new ResourceSafetyException('signature-mismatch', 'dynamic signature or arity mismatch');
        }
        $linearCount = 0;
        foreach ($contract['parameters'] as $index => $parameter) {
            $value = $arguments[$index] ?? null;
            if (!($parameter['validate'])($value)) throw new ResourceSafetyException('type-mismatch', 'dynamic argument failed validation');
            $mode = $parameter['ownership'];
            if ($mode === OwnershipMode::Value) continue;
            if (!$value instanceof LinearOwner) throw new ResourceSafetyException('ownership-mismatch', 'linear argument is not an owner');
            $linearCount++;
            if ($linearCount > 1) throw new ResourceSafetyException('linear-arity', 'v1 admits one linear argument per call');
            $admissible = match ($mode) {
                OwnershipMode::Move => $value->canMove(),
                OwnershipMode::BorrowShared => $value->canBorrow(BorrowMode::Shared),
                OwnershipMode::BorrowExclusive => $value->canBorrow(BorrowMode::Exclusive),
                OwnershipMode::Value => true,
            };
            if (!$admissible) throw new ResourceSafetyException('ownership-unavailable', 'linear argument is not admissible');
        }

        $requests = [];
        foreach ($contract['effects'] as $effect) {
            $token = $grants[$effect->value] ?? null;
            if (!$token instanceof CapabilityToken) throw new ResourceSafetyException('missing-grant', 'declared effect has no host grant');
            $requests[] = [$token, new CapabilityRequest(
                $principal, $resource, $objectId, $generation, $effect, $rangeStart, $rangeEnd
            )];
        }
        $authority->authorizeBatch($requests, $now);

        $prepared = $arguments;
        $leases = [];
        try {
            foreach ($contract['parameters'] as $index => $parameter) {
                $mode = $parameter['ownership'];
                if ($mode === OwnershipMode::BorrowShared || $mode === OwnershipMode::BorrowExclusive) {
                    $borrowMode = $mode === OwnershipMode::BorrowShared ? BorrowMode::Shared : BorrowMode::Exclusive;
                    $lease = $arguments[$index]->borrow($borrowMode);
                    $leases[] = $lease;
                    $prepared[$index] = $lease;
                }
            }
            foreach ($contract['parameters'] as $index => $parameter) {
                if ($parameter['ownership'] === OwnershipMode::Move) $prepared[$index] = $arguments[$index]->move();
            }
            $result = ($contract['implementation'])($prepared);
            if (!($contract['validateResult'])($result)) throw new ResourceSafetyException('result-mismatch', 'dynamic result failed validation');
            return $result;
        } finally {
            foreach (array_reverse($leases) as $lease) $lease->close();
        }
    }
}
