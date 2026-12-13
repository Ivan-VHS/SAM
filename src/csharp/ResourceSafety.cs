using System;
using System.Collections.Generic;
using System.Linq;

namespace Sam.Policy;

[Flags]
public enum ResourceRights
{
    None = 0, Read = 1, Write = 2, Move = 4, Release = 8,
    Execute = 16, Manage = 32
}

public enum ResourceKind { File, Memory, Device, Dma, Library, Process }
public enum BorrowMode { Shared, Exclusive }
public enum DynamicOwnership { Value, BorrowShared, BorrowExclusive, Move }
public enum EffectOperation
{
    ConsoleRead, ConsoleWrite, FilesystemRead, FilesystemWrite,
    NetworkReceive, NetworkSend, ProcessSpawn, NativeInvoke,
    DeviceRead, DeviceWrite, MemoryAllocate, MemoryRelease
}

public sealed class ResourceSafetyException(string code, string message) : InvalidOperationException(message)
{
    public string Code { get; } = code;
}

public interface ILinearOwner
{
    bool CanMove();
    object MoveBoxed();
    IDisposable BorrowBoxed(BorrowMode mode);
}

public sealed class ResourceOwner<T> : ILinearOwner, IDisposable
{
    private sealed class State(T value, ResourceKind kind, ResourceRights rights)
    {
        public readonly object Gate = new();
        public T Value = value;
        public readonly ResourceKind Kind = kind;
        public readonly ResourceRights Rights = rights;
        public long Generation = 1;
        public long OwnerId = 1;
        public bool Active = true;
        public long NextLease = 1;
        public readonly Dictionary<long, BorrowMode> Leases = new();
    }

    private static long _nextOwner = 1;
    private readonly State _state;
    private readonly long _generation;
    private readonly long _ownerId;
    private bool _valid = true;

    private ResourceOwner(State state, long generation, long ownerId)
        => (_state, _generation, _ownerId) = (state, generation, ownerId);

    public static ResourceOwner<T> Create(T value, ResourceKind kind, ResourceRights rights)
    {
        if (rights == ResourceRights.None) throw new ResourceSafetyException("invalid-rights", "owner rights are empty");
        var ownerId = System.Threading.Interlocked.Increment(ref _nextOwner);
        if (ownerId <= 1) throw new ResourceSafetyException("identity-exhausted", "owner identity exhausted");
        var state = new State(value, kind, rights) { OwnerId = ownerId };
        return new ResourceOwner<T>(state, state.Generation, ownerId);
    }

    private void Validate(ResourceRights required)
    {
        if (!_valid || !_state.Active || _state.Generation != _generation || _state.OwnerId != _ownerId)
            throw new ResourceSafetyException("stale-owner", "owner was moved, released or invalidated");
        if ((_state.Rights & required) != required)
            throw new ResourceSafetyException("permission-denied", "resource right was not granted");
    }

    public ResourceKind Kind => _state.Kind;
    public long Generation => _generation;

    public T Read()
    {
        lock (_state.Gate)
        {
            Validate(ResourceRights.Read);
            if (_state.Leases.Values.Contains(BorrowMode.Exclusive))
                throw new ResourceSafetyException("borrow-conflict", "exclusive borrow blocks owner reads");
            return _state.Value;
        }
    }

    public void Write(T value)
    {
        lock (_state.Gate)
        {
            Validate(ResourceRights.Write);
            if (_state.Leases.Count != 0)
                throw new ResourceSafetyException("borrow-conflict", "active borrow blocks owner writes");
            _state.Value = value;
        }
    }

    public ResourceOwner<T> Move()
    {
        lock (_state.Gate)
        {
            Validate(ResourceRights.Move);
            if (_state.Leases.Count != 0)
                throw new ResourceSafetyException("borrow-conflict", "cannot move while a borrow is active");
            var ownerId = System.Threading.Interlocked.Increment(ref _nextOwner);
            if (ownerId <= 1) throw new ResourceSafetyException("identity-exhausted", "owner identity exhausted");
            _state.OwnerId = ownerId;
            _valid = false;
            return new ResourceOwner<T>(_state, _generation, ownerId);
        }
    }

    public bool CanMove()
    {
        lock (_state.Gate)
            return _valid && _state.Active && _state.Generation == _generation &&
                   _state.OwnerId == _ownerId && (_state.Rights & ResourceRights.Move) != 0 &&
                   _state.Leases.Count == 0;
    }

    object ILinearOwner.MoveBoxed() => Move();

    public BorrowLease<T> Borrow(BorrowMode mode)
    {
        lock (_state.Gate)
        {
            Validate(mode == BorrowMode.Shared ? ResourceRights.Read : ResourceRights.Write);
            if (mode == BorrowMode.Exclusive ? _state.Leases.Count != 0 :
                _state.Leases.Values.Contains(BorrowMode.Exclusive))
                throw new ResourceSafetyException("borrow-conflict", "borrow mode conflicts with active lease");
            var id = _state.NextLease++;
            if (id <= 0) throw new ResourceSafetyException("lease-exhausted", "lease identity exhausted");
            _state.Leases.Add(id, mode);
            return new BorrowLease<T>(_state, _generation, id, mode);
        }
    }

    IDisposable ILinearOwner.BorrowBoxed(BorrowMode mode) => Borrow(mode);

    public void Release()
    {
        lock (_state.Gate)
        {
            Validate(ResourceRights.Release);
            if (_state.Leases.Count != 0)
                throw new ResourceSafetyException("borrow-conflict", "cannot release while a borrow is active");
            _state.Active = false;
            _state.Generation = checked(_state.Generation + 1);
            _state.OwnerId = 0;
            _valid = false;
        }
    }

    public void Dispose()
    {
        lock (_state.Gate)
        {
            if (!_valid) return;
        }
        Release();
    }
}

public sealed class BorrowLease<T> : IDisposable
{
    private readonly object _gate;
    private readonly object _stateObject;
    private readonly long _generation;
    private readonly long _id;
    private readonly BorrowMode _mode;
    private bool _active = true;

    private dynamic State => _stateObject;

    internal BorrowLease(object state, long generation, long id, BorrowMode mode)
    {
        _stateObject = state;
        _gate = state.GetType().GetField("Gate")!.GetValue(state)!;
        _generation = generation;
        _id = id;
        _mode = mode;
    }

    private void Validate()
    {
        if (!_active || !State.Active || State.Generation != _generation ||
            !State.Leases.ContainsKey(_id) || State.Leases[_id] != _mode)
            throw new ResourceSafetyException("stale-lease", "borrow lease has expired");
    }

    public T Read()
    {
        lock (_gate)
        {
            Validate();
            return (T)State.Value;
        }
    }

    public void Write(T value)
    {
        lock (_gate)
        {
            Validate();
            if (_mode != BorrowMode.Exclusive)
                throw new ResourceSafetyException("permission-denied", "shared borrow is read-only");
            State.Value = value;
        }
    }

    public void Dispose()
    {
        lock (_gate)
        {
            Validate();
            State.Leases.Remove(_id);
            _active = false;
        }
    }
}

public sealed record CapabilityRequest(
    string Principal, string Resource, string ObjectId, long Generation,
    EffectOperation Operation, long RangeStart, long RangeEnd);

public sealed class CapabilityToken
{
    internal CapabilityToken(Guid id) => Id = id;
    internal Guid Id { get; }
}

public sealed class HostCapabilityAuthority
{
    private sealed record Grant(
        string Principal, string Resource, string ObjectId, long Generation,
        EffectOperation Operation, long RangeStart, long RangeEnd,
        long ExpiresAt, int InitialQuota)
    {
        public int Remaining = InitialQuota;
    }

    private readonly object _gate = new();
    private readonly Dictionary<Guid, Grant> _grants = new();

    public CapabilityToken Issue(
        CapabilityRequest request, long expiresAt, int quota)
    {
        if (string.IsNullOrWhiteSpace(request.Principal) || string.IsNullOrWhiteSpace(request.Resource) ||
            string.IsNullOrWhiteSpace(request.ObjectId) || request.Generation <= 0 ||
            request.RangeStart < 0 || request.RangeEnd <= request.RangeStart || expiresAt <= 0 || quota <= 0)
            throw new ResourceSafetyException("invalid-grant", "capability grant is malformed");
        var token = new CapabilityToken(Guid.NewGuid());
        lock (_gate)
            _grants.Add(token.Id, new Grant(request.Principal, request.Resource, request.ObjectId,
                request.Generation, request.Operation, request.RangeStart, request.RangeEnd, expiresAt, quota));
        return token;
    }

    public void AuthorizeBatch(
        IReadOnlyCollection<(CapabilityToken Token, CapabilityRequest Request)> requests,
        long now)
    {
        lock (_gate)
        {
            var selected = new List<Grant>(requests.Count);
            var ids = new HashSet<Guid>();
            foreach (var (token, request) in requests)
            {
                if (!ids.Add(token.Id)) throw new ResourceSafetyException("duplicate-grant", "one capability cannot authorize multiple operations in a single batch");
                if (!_grants.TryGetValue(token.Id, out var grant))
                    throw new ResourceSafetyException("missing-grant", "declared effect has no host grant");
                if (grant.ExpiresAt <= now) throw new ResourceSafetyException("expired-grant", "capability expired");
                if (grant.Principal != request.Principal || grant.Resource != request.Resource)
                    throw new ResourceSafetyException("wrong-principal", "host principal/resource mismatch");
                if (grant.ObjectId != request.ObjectId || grant.Generation != request.Generation)
                    throw new ResourceSafetyException("wrong-object", "capability object generation mismatch");
                if (grant.Operation != request.Operation) throw new ResourceSafetyException("wrong-operation", "operation not granted");
                if (request.RangeStart < grant.RangeStart || request.RangeEnd > grant.RangeEnd ||
                    request.RangeEnd <= request.RangeStart) throw new ResourceSafetyException("out-of-range", "requested range outside grant");
                if (grant.Remaining <= 0) throw new ResourceSafetyException("quota-exceeded", "operation quota exhausted");
                selected.Add(grant);
            }
            foreach (var grant in selected) grant.Remaining--;
        }
    }
}

public sealed record DynamicParameter(
    Type RuntimeType, DynamicOwnership Ownership);

public sealed record DynamicCallContract(
    string Signature, IReadOnlyList<DynamicParameter> Parameters,
    IReadOnlyList<EffectOperation> Effects, Type ResultType,
    Func<IReadOnlyList<object?>, object?> Implementation);

public sealed class DynamicCallRegistry
{
    private readonly Dictionary<string, DynamicCallContract> _entries = new(StringComparer.Ordinal);

    public void Register(string name, DynamicCallContract contract)
    {
        if (string.IsNullOrWhiteSpace(name) || string.IsNullOrWhiteSpace(contract.Signature) ||
            contract.Implementation is null || _entries.ContainsKey(name) ||
            contract.Effects.Distinct().Count() != contract.Effects.Count)
            throw new ResourceSafetyException("invalid-registration", "dynamic call contract is invalid or duplicated");
        _entries.Add(name, contract);
    }

    public object? Dispatch(
        string name, string signature, IReadOnlyList<object?> args,
        HostCapabilityAuthority authority,
        IReadOnlyDictionary<EffectOperation, CapabilityToken> grants,
        string principal, string resource, string objectId, long generation,
        long rangeStart, long rangeEnd, long now)
    {
        if (!_entries.TryGetValue(name, out var contract))
            throw new ResourceSafetyException("unknown-symbol", "dynamic symbol is not registered");
        if (contract.Signature != signature || args.Count != contract.Parameters.Count)
            throw new ResourceSafetyException("signature-mismatch", "dynamic signature/arity mismatch");

        var linearOwners = new List<ILinearOwner>();
        for (var i = 0; i < args.Count; i++)
        {
            var value = args[i];
            var parameter = contract.Parameters[i];
            if (value is null || !parameter.RuntimeType.IsInstanceOfType(value))
                throw new ResourceSafetyException("type-mismatch", $"argument {i} failed runtime type validation");
            if (parameter.Ownership != DynamicOwnership.Value)
            {
                if (value is not ILinearOwner owner || linearOwners.Contains(owner))
                    throw new ResourceSafetyException("ownership-mismatch", "linear argument is invalid or aliased");
                if (parameter.Ownership == DynamicOwnership.Move && !owner.CanMove())
                    throw new ResourceSafetyException("move-unavailable", "owner cannot be moved");
                if (parameter.Ownership is DynamicOwnership.BorrowShared or DynamicOwnership.BorrowExclusive)
                {
                    var mode = parameter.Ownership == DynamicOwnership.BorrowShared ? BorrowMode.Shared : BorrowMode.Exclusive;
                    // Reserve a borrow lease only after host authorization below.
                    _ = mode;
                }
                linearOwners.Add(owner);
            }
        }
        if (linearOwners.Count > 1)
            throw new ResourceSafetyException("linear-arity", "this v1 dispatcher accepts one linear argument per call");

        var requests = new List<(CapabilityToken, CapabilityRequest)>();
        foreach (var effect in contract.Effects)
        {
            if (!grants.TryGetValue(effect, out var token))
                throw new ResourceSafetyException("missing-grant", "declared effect has no host grant");
            requests.Add((token, new CapabilityRequest(principal, resource, objectId, generation,
                effect, rangeStart, rangeEnd)));
        }
        authority.AuthorizeBatch(requests, now);

        var prepared = args.ToArray();
        var leases = new List<IDisposable>();
        try
        {
            for (var i = 0; i < args.Count; i++)
            {
                var parameter = contract.Parameters[i];
                if (parameter.Ownership is DynamicOwnership.BorrowShared or DynamicOwnership.BorrowExclusive)
                {
                    var owner = (ILinearOwner)args[i]!;
                    var mode = parameter.Ownership == DynamicOwnership.BorrowShared ? BorrowMode.Shared : BorrowMode.Exclusive;
                    var lease = owner.BorrowBoxed(mode);
                    leases.Add(lease);
                    prepared[i] = lease;
                }
            }
            for (var i = 0; i < args.Count; i++)
                if (contract.Parameters[i].Ownership == DynamicOwnership.Move)
                    prepared[i] = ((ILinearOwner)args[i]!).MoveBoxed();

            var result = contract.Implementation(prepared);
            if (result is null || !contract.ResultType.IsInstanceOfType(result))
                throw new ResourceSafetyException("result-mismatch", "dynamic result failed its runtime contract");
            return result;
        }
        finally
        {
            for (var i = leases.Count - 1; i >= 0; i--) leases[i].Dispose();
        }
    }
}
