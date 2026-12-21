"""Thread-safe reference runtime for SAM's linear-resource safety contract.

This is a runtime guard for Python, not a claim of static linear typing.
"""
from __future__ import annotations

from contextlib import ExitStack
from dataclasses import dataclass, field
from enum import Enum
from itertools import count
from threading import RLock
from typing import Any, Callable, Mapping, Sequence


class SafetyError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class ResourceKind(str, Enum):
    FILE = "file"
    MEMORY = "memory"
    DEVICE = "device"
    DMA = "dma"
    LIBRARY = "library"
    PROCESS = "process"


class BorrowMode(str, Enum):
    SHARED = "shared"
    EXCLUSIVE = "exclusive"


class OwnershipMode(str, Enum):
    VALUE = "value"
    BORROW_SHARED = "borrow_shared"
    BORROW_EXCLUSIVE = "borrow_exclusive"
    MOVE = "move"


class EffectOperation(str, Enum):
    CONSOLE_READ = "console.read"
    CONSOLE_WRITE = "console.write"
    FILESYSTEM_READ = "filesystem.read"
    FILESYSTEM_WRITE = "filesystem.write"
    NETWORK_RECEIVE = "network.receive"
    NETWORK_SEND = "network.send"
    PROCESS_SPAWN = "process.spawn"
    NATIVE_INVOKE = "native.invoke"
    DEVICE_READ = "device.read"
    DEVICE_WRITE = "device.write"
    MEMORY_ALLOCATE = "memory.allocate"
    MEMORY_RELEASE = "memory.release"


_owner_ids = count(1)
_lease_ids = count(1)
_token_ids = count(1)


@dataclass
class _ResourceState:
    value: Any
    kind: ResourceKind
    rights: frozenset[str]
    generation: int
    owner_id: int
    active: bool = True
    leases: dict[int, BorrowMode] = field(default_factory=dict)
    lock: RLock = field(default_factory=RLock)


class ResourceOwner:
    __slots__ = ("_state", "_generation", "_owner_id", "_valid")

    def __init__(self, state: _ResourceState, generation: int, owner_id: int) -> None:
        self._state = state
        self._generation = generation
        self._owner_id = owner_id
        self._valid = True

    @classmethod
    def create(cls, value: Any, kind: ResourceKind, rights: Sequence[str]) -> "ResourceOwner":
        allowed = {"read", "write", "move", "release", "execute", "manage"}
        if not rights or set(rights) - allowed:
            raise SafetyError("invalid-rights", "resource rights are empty or unknown")
        owner_id = next(_owner_ids)
        state = _ResourceState(value, kind, frozenset(rights), 1, owner_id)
        return cls(state, 1, owner_id)

    def _validate(self, right: str | None = None) -> None:
        state = self._state
        if (not self._valid or not state.active or state.generation != self._generation
                or state.owner_id != self._owner_id):
            raise SafetyError("stale-owner", "owner was moved, released or invalidated")
        if right is not None and right not in state.rights:
            raise SafetyError("permission-denied", "resource right was not granted")

    @property
    def kind(self) -> ResourceKind:
        return self._state.kind

    @property
    def generation(self) -> int:
        return self._generation

    def read(self) -> Any:
        with self._state.lock:
            self._validate("read")
            if BorrowMode.EXCLUSIVE in self._state.leases.values():
                raise SafetyError("borrow-conflict", "exclusive borrow blocks owner reads")
            return self._state.value

    def write(self, value: Any) -> None:
        with self._state.lock:
            self._validate("write")
            if self._state.leases:
                raise SafetyError("borrow-conflict", "active borrow blocks owner writes")
            self._state.value = value

    def can_move(self) -> bool:
        with self._state.lock:
            try:
                self._validate("move")
            except SafetyError:
                return False
            return not self._state.leases

    def can_borrow(self, mode: BorrowMode) -> bool:
        with self._state.lock:
            try:
                self._validate("read" if mode is BorrowMode.SHARED else "write")
            except SafetyError:
                return False
            if mode is BorrowMode.EXCLUSIVE:
                return not self._state.leases
            return BorrowMode.EXCLUSIVE not in self._state.leases.values()

    def move(self) -> "ResourceOwner":
        with self._state.lock:
            self._validate("move")
            if self._state.leases:
                raise SafetyError("borrow-conflict", "cannot move while borrowed")
            owner_id = next(_owner_ids)
            self._state.owner_id = owner_id
            self._valid = False
            return ResourceOwner(self._state, self._generation, owner_id)

    def borrow(self, mode: BorrowMode) -> "BorrowLease":
        with self._state.lock:
            self._validate("read" if mode is BorrowMode.SHARED else "write")
            if mode is BorrowMode.EXCLUSIVE and self._state.leases:
                raise SafetyError("borrow-conflict", "exclusive borrow conflicts with active leases")
            if mode is BorrowMode.SHARED and BorrowMode.EXCLUSIVE in self._state.leases.values():
                raise SafetyError("borrow-conflict", "shared borrow conflicts with exclusive lease")
            lease_id = next(_lease_ids)
            self._state.leases[lease_id] = mode
            return BorrowLease(self._state, self._generation, lease_id, mode)

    def release(self) -> None:
        with self._state.lock:
            self._validate("release")
            if self._state.leases:
                raise SafetyError("borrow-conflict", "cannot release while borrowed")
            self._state.active = False
            self._state.owner_id = 0
            self._state.generation += 1
            self._valid = False


class BorrowLease:
    __slots__ = ("_state", "_generation", "_lease_id", "mode", "_active")

    def __init__(self, state: _ResourceState, generation: int, lease_id: int, mode: BorrowMode) -> None:
        self._state = state
        self._generation = generation
        self._lease_id = lease_id
        self.mode = mode
        self._active = True

    def _validate(self) -> None:
        if (not self._active or not self._state.active or
                self._state.generation != self._generation or
                self._state.leases.get(self._lease_id) is not self.mode):
            raise SafetyError("stale-lease", "borrow lease has expired")

    def read(self) -> Any:
        with self._state.lock:
            self._validate()
            return self._state.value

    def write(self, value: Any) -> None:
        with self._state.lock:
            self._validate()
            if self.mode is not BorrowMode.EXCLUSIVE:
                raise SafetyError("permission-denied", "shared borrow is read-only")
            self._state.value = value

    def close(self) -> None:
        with self._state.lock:
            self._validate()
            self._state.leases.pop(self._lease_id)
            self._active = False

    def __enter__(self) -> "BorrowLease":
        self._validate()
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        self.close()
        return False


@dataclass(frozen=True)
class CapabilityRequest:
    principal: str
    resource: str
    object_id: str
    generation: int
    operation: EffectOperation
    range_start: int
    range_end: int


@dataclass(frozen=True)
class CapabilityToken:
    token_id: int


@dataclass
class _Grant:
    request: CapabilityRequest
    expires_at: int
    remaining: int


class HostCapabilityAuthority:
    def __init__(self) -> None:
        self._lock = RLock()
        self._grants: dict[int, _Grant] = {}

    def issue(self, request: CapabilityRequest, *, expires_at: int, quota: int) -> CapabilityToken:
        if (not request.principal or not request.resource or not request.object_id
                or request.generation <= 0 or request.range_start < 0
                or request.range_end <= request.range_start or expires_at <= 0 or quota <= 0):
            raise SafetyError("invalid-grant", "capability grant is malformed")
        token = CapabilityToken(next(_token_ids))
        with self._lock:
            self._grants[token.token_id] = _Grant(request, expires_at, quota)
        return token

    def authorize_batch(
        self,
        requests: Sequence[tuple[CapabilityToken, CapabilityRequest]],
        *,
        now: int,
    ) -> None:
        with self._lock:
            seen: set[int] = set()
            selected: list[_Grant] = []
            for token, request in requests:
                if token.token_id in seen:
                    raise SafetyError("duplicate-grant", "one capability cannot be reused in a batch")
                seen.add(token.token_id)
                grant = self._grants.get(token.token_id)
                if grant is None:
                    raise SafetyError("missing-grant", "declared effect has no host grant")
                actual = grant.request
                if grant.expires_at <= now:
                    raise SafetyError("expired-grant", "host capability expired")
                if (actual.principal, actual.resource) != (request.principal, request.resource):
                    raise SafetyError("wrong-principal", "principal or resource scope mismatch")
                if (actual.object_id, actual.generation) != (request.object_id, request.generation):
                    raise SafetyError("wrong-object", "object generation mismatch")
                if actual.operation is not request.operation:
                    raise SafetyError("wrong-operation", "operation is not granted")
                if (request.range_start < actual.range_start or request.range_end > actual.range_end
                        or request.range_end <= request.range_start):
                    raise SafetyError("out-of-range", "requested range is outside grant")
                if grant.remaining <= 0:
                    raise SafetyError("quota-exceeded", "host capability quota exhausted")
                selected.append(grant)
            for grant in selected:
                grant.remaining -= 1


@dataclass(frozen=True)
class DynamicParameter:
    expected_type: type | tuple[type, ...]
    ownership: OwnershipMode


@dataclass(frozen=True)
class DynamicContext:
    principal: str
    resource: str
    object_id: str
    generation: int
    range_start: int
    range_end: int
    now: int


@dataclass(frozen=True)
class DynamicContract:
    signature: str
    parameters: tuple[DynamicParameter, ...]
    effects: tuple[EffectOperation, ...]
    result_type: type | tuple[type, ...]
    implementation: Callable[[list[Any]], Any]


class DynamicCallRegistry:
    def __init__(self) -> None:
        self._lock = RLock()
        self._entries: dict[str, DynamicContract] = {}

    def register(self, symbol: str, contract: DynamicContract) -> None:
        if not symbol or not contract.signature or len(set(contract.effects)) != len(contract.effects):
            raise SafetyError("invalid-registration", "dynamic contract is invalid")
        with self._lock:
            if symbol in self._entries:
                raise SafetyError("duplicate-symbol", "dynamic symbol already registered")
            self._entries[symbol] = contract

    def dispatch(
        self,
        symbol: str,
        signature: str,
        arguments: Sequence[Any],
        *,
        authority: HostCapabilityAuthority,
        grants: Mapping[EffectOperation, CapabilityToken],
        context: DynamicContext,
    ) -> Any:
        with self._lock:
            contract = self._entries.get(symbol)
        if contract is None:
            raise SafetyError("unknown-symbol", "dynamic symbol is not registered")
        if contract.signature != signature or len(arguments) != len(contract.parameters):
            raise SafetyError("signature-mismatch", "dynamic signature or arity mismatch")
        linear_count = 0
        for value, parameter in zip(arguments, contract.parameters):
            if not isinstance(value, parameter.expected_type):
                raise SafetyError("type-mismatch", "dynamic argument failed runtime type check")
            if parameter.ownership is OwnershipMode.VALUE:
                continue
            if not isinstance(value, ResourceOwner):
                raise SafetyError("ownership-mismatch", "linear parameter is not a resource owner")
            linear_count += 1
            if linear_count > 1:
                raise SafetyError("linear-arity", "v1 dynamic registry accepts one linear argument")
            allowed = (
                value.can_move() if parameter.ownership is OwnershipMode.MOVE else
                value.can_borrow(BorrowMode.SHARED) if parameter.ownership is OwnershipMode.BORROW_SHARED else
                value.can_borrow(BorrowMode.EXCLUSIVE)
            )
            if not allowed:
                raise SafetyError("ownership-unavailable", "linear argument is not admissible")

        requests = []
        for effect in contract.effects:
            token = grants.get(effect)
            if token is None:
                raise SafetyError("missing-grant", "declared effect has no host grant")
            requests.append((token, CapabilityRequest(
                context.principal, context.resource, context.object_id,
                context.generation, effect, context.range_start, context.range_end,
            )))
        authority.authorize_batch(requests, now=context.now)

        prepared = list(arguments)
        with ExitStack() as leases:
            for index, parameter in enumerate(contract.parameters):
                if parameter.ownership in {OwnershipMode.BORROW_SHARED, OwnershipMode.BORROW_EXCLUSIVE}:
                    mode = BorrowMode.SHARED if parameter.ownership is OwnershipMode.BORROW_SHARED else BorrowMode.EXCLUSIVE
                    prepared[index] = leases.enter_context(arguments[index].borrow(mode))
            for index, parameter in enumerate(contract.parameters):
                if parameter.ownership is OwnershipMode.MOVE:
                    prepared[index] = arguments[index].move()
            result = contract.implementation(prepared)
            if not isinstance(result, contract.result_type):
                raise SafetyError("result-mismatch", "dynamic result failed its contract")
            return result
