export type ResourceKind = "file" | "memory" | "device" | "dma" | "library" | "process";
export type BorrowMode = "shared" | "exclusive";
export type EffectOperation =
  | "console.read" | "console.write" | "filesystem.read" | "filesystem.write"
  | "network.receive" | "network.send" | "process.spawn" | "native.invoke"
  | "device.read" | "device.write" | "memory.allocate" | "memory.release";

export class ResourceSafetyError extends Error {
  constructor(readonly code: string, message: string) {
    super(message);
    this.name = "ResourceSafetyError";
  }
}

interface ResourceState<T> {
  generation: number;
  ownerId: number;
  kind: ResourceKind;
  rights: ReadonlySet<string>;
  active: boolean;
  value: T;
  leases: Map<symbol, BorrowMode>;
}

let nextOwnerId = 1;
const tokenBrand: unique symbol = Symbol("sam.capability-token");
export type CapabilityToken = { readonly [tokenBrand]: true };

interface Grant {
  readonly principal: string;
  readonly resource: string;
  readonly objectId: string;
  readonly generation: number;
  readonly operation: EffectOperation;
  readonly rangeStart: number;
  readonly rangeEnd: number;
  readonly expiresAt: number;
  remaining: number;
}

export class HostCapabilityAuthority {
  private readonly grants = new Map<CapabilityToken, Grant>();

  issue(input: Omit<Grant, "remaining"> & { readonly quota: number }): CapabilityToken {
    if (!input.principal || !input.resource || !input.objectId || input.generation <= 0 ||
        input.rangeStart < 0 || input.rangeEnd <= input.rangeStart ||
        input.expiresAt <= 0 || !Number.isSafeInteger(input.quota) || input.quota <= 0) {
      throw new ResourceSafetyError("invalid-grant", "capability grant is malformed");
    }
    const token = Object.freeze({ [tokenBrand]: true }) as CapabilityToken;
    this.grants.set(token, {
      principal: input.principal, resource: input.resource, objectId: input.objectId,
      generation: input.generation, operation: input.operation,
      rangeStart: input.rangeStart, rangeEnd: input.rangeEnd,
      expiresAt: input.expiresAt, remaining: input.quota,
    });
    return token;
  }

  authorize(
    token: CapabilityToken | undefined,
    request: {
      principal: string; resource: string; objectId: string; generation: number;
      operation: EffectOperation; rangeStart: number; rangeEnd: number; now: number;
    },
  ): void {
    const grant = token === undefined ? undefined : this.grants.get(token);
    if (!grant) throw new ResourceSafetyError("missing-grant", "declared effect has no host capability");
    if (grant.expiresAt <= request.now) throw new ResourceSafetyError("expired-grant", "host capability expired");
    if (grant.principal !== request.principal) throw new ResourceSafetyError("wrong-principal", "host principal mismatch");
    if (grant.resource !== request.resource || grant.objectId !== request.objectId ||
        grant.generation !== request.generation) {
      throw new ResourceSafetyError("wrong-object", "capability object or generation mismatch");
    }
    if (grant.operation !== request.operation) throw new ResourceSafetyError("wrong-operation", "operation is not granted");
    if (request.rangeStart < grant.rangeStart || request.rangeEnd > grant.rangeEnd ||
        request.rangeStart >= request.rangeEnd) {
      throw new ResourceSafetyError("out-of-range", "requested range is outside the grant");
    }
    if (grant.remaining <= 0) throw new ResourceSafetyError("quota-exceeded", "operation quota exhausted");
    grant.remaining -= 1;
  }
}

export class ResourceOwner<T> {
  private valid = true;
  private constructor(
    private readonly state: ResourceState<T>,
    private readonly generation: number,
    private readonly ownerId: number,
  ) {}

  static create<T>(value: T, kind: ResourceKind, rights: readonly string[]): ResourceOwner<T> {
    const known = new Set(["read", "write", "move", "release", "execute", "manage"]);
    if (rights.length === 0 || rights.some((right) => !known.has(right))) {
      throw new ResourceSafetyError("invalid-rights", "resource rights are empty or unknown");
    }
    const ownerId = nextOwnerId++;
    if (!Number.isSafeInteger(ownerId)) throw new ResourceSafetyError("id-exhausted", "owner identity exhausted");
    const state: ResourceState<T> = {
      generation: 1, ownerId, kind, rights: new Set(rights),
      active: true, value, leases: new Map(),
    };
    return new ResourceOwner(state, 1, ownerId);
  }

  private assertLive(requiredRight?: string): void {
    if (!this.valid || !this.state.active || this.state.generation !== this.generation ||
        this.state.ownerId !== this.ownerId) {
      throw new ResourceSafetyError("stale-owner", "owner was moved, released or invalidated");
    }
    if (requiredRight && !this.state.rights.has(requiredRight)) {
      throw new ResourceSafetyError("permission-denied", "resource operation is not granted");
    }
  }

  get resourceKind(): ResourceKind { this.assertLive(); return this.state.kind; }
  get currentGeneration(): number { this.assertLive(); return this.generation; }

  read(): T {
    this.assertLive("read");
    if ([...this.state.leases.values()].includes("exclusive")) {
      throw new ResourceSafetyError("borrow-conflict", "exclusive borrow blocks owner reads");
    }
    return this.state.value;
  }

  write(value: T): void {
    this.assertLive("write");
    if (this.state.leases.size !== 0) {
      throw new ResourceSafetyError("borrow-conflict", "active borrow blocks owner writes");
    }
    this.state.value = value;
  }

  borrow(mode: BorrowMode): BorrowLease<T> {
    this.assertLive(mode === "shared" ? "read" : "write");
    const values = [...this.state.leases.values()];
    if (mode === "exclusive" ? values.length !== 0 : values.includes("exclusive")) {
      throw new ResourceSafetyError("borrow-conflict", "borrow mode conflicts with an active lease");
    }
    const id = Symbol("borrow-lease");
    this.state.leases.set(id, mode);
    return new BorrowLease(this.state, this.generation, id, mode);
  }

  canMove(): boolean {
    try {
      this.assertLive("move");
      return this.state.leases.size === 0;
    } catch {
      return false;
    }
  }

  move(): ResourceOwner<T> {
    this.assertLive("move");
    if (this.state.leases.size !== 0) {
      throw new ResourceSafetyError("borrow-conflict", "cannot move while a borrow is active");
    }
    const ownerId = nextOwnerId++;
    if (!Number.isSafeInteger(ownerId)) throw new ResourceSafetyError("id-exhausted", "owner identity exhausted");
    this.state.ownerId = ownerId;
    this.valid = false;
    return new ResourceOwner(this.state, this.generation, ownerId);
  }

  release(): void {
    this.assertLive("release");
    if (this.state.leases.size !== 0) {
      throw new ResourceSafetyError("borrow-conflict", "cannot release while a borrow is active");
    }
    this.valid = false;
    this.state.active = false;
    this.state.generation += 1;
    this.state.ownerId = 0;
  }
}

export class BorrowLease<T> {
  private active = true;
  constructor(
    private readonly state: ResourceState<T>,
    private readonly generation: number,
    private readonly id: symbol,
    readonly mode: BorrowMode,
  ) {}

  private assertActive(): void {
    if (!this.active || !this.state.active || this.state.generation !== this.generation ||
        !this.state.leases.has(this.id)) {
      throw new ResourceSafetyError("stale-lease", "borrow lease has expired");
    }
  }

  read(): T { this.assertActive(); return this.state.value; }

  write(value: T): void {
    this.assertActive();
    if (this.mode !== "exclusive") throw new ResourceSafetyError("permission-denied", "shared borrow is read-only");
    this.state.value = value;
  }

  close(): void {
    this.assertActive();
    this.state.leases.delete(this.id);
    this.active = false;
  }
}


export type DynamicOwnership = "value" | "borrow_shared" | "borrow_exclusive" | "move";

export interface DynamicParameter<T = unknown> {
  readonly validate: (value: unknown) => value is T;
  readonly ownership: DynamicOwnership;
}

export interface DynamicCapabilityRequest {
  readonly principal: string;
  readonly resource: string;
  readonly objectId: string;
  readonly generation: number;
  readonly rangeStart: number;
  readonly rangeEnd: number;
  readonly now: number;
}

interface DynamicEntry {
  readonly signature: string;
  readonly parameters: readonly DynamicParameter[];
  readonly effects: readonly EffectOperation[];
  readonly resultValidate: (value: unknown) => boolean;
  readonly implementation: (...args: unknown[]) => unknown;
}

export class DynamicCallRegistry {
  private readonly entries = new Map<string, DynamicEntry>();

  register(
    name: string,
    signature: string,
    parameters: readonly DynamicParameter[],
    effects: readonly EffectOperation[],
    resultValidate: (value: unknown) => boolean,
    implementation: (...args: unknown[]) => unknown,
  ): void {
    if (!name || !signature || this.entries.has(name) ||
        typeof implementation !== "function" || typeof resultValidate !== "function") {
      throw new ResourceSafetyError("invalid-registration", "dynamic call registration is invalid or duplicated");
    }
    if (new Set(effects).size !== effects.length) {
      throw new ResourceSafetyError("invalid-registration", "dynamic effect list has duplicates");
    }
    this.entries.set(name, { signature, parameters: [...parameters], effects: [...effects], resultValidate, implementation });
  }

  dispatch(
    name: string,
    signature: string,
    args: readonly unknown[],
    authority: HostCapabilityAuthority,
    grants: ReadonlyMap<EffectOperation, CapabilityToken>,
    context: DynamicCapabilityRequest,
  ): unknown {
    const entry = this.entries.get(name);
    if (!entry) throw new ResourceSafetyError("unknown-dynamic-symbol", "dynamic symbol is not registered");
    if (entry.signature !== signature) throw new ResourceSafetyError("signature-mismatch", "dynamic signature identity mismatch");
    if (args.length !== entry.parameters.length) throw new ResourceSafetyError("arity-mismatch", "dynamic argument count mismatch");

    const linearObjects = new Set<unknown>();
    entry.parameters.forEach((parameter, index) => {
      const value = args[index];
      if (!parameter.validate(value)) throw new ResourceSafetyError("type-mismatch", `argument ${index} failed runtime type validation`);
      if (parameter.ownership !== "value") {
        if (linearObjects.has(value)) throw new ResourceSafetyError("aliasing", "resource appears in multiple linear parameters");
        linearObjects.add(value);
      }
      if (parameter.ownership === "move" &&
          (!(value instanceof ResourceOwner) || !value.canMove())) {
        throw new ResourceSafetyError("move-unavailable", "move parameter is not a movable live owner");
      }
    });

    // Authorization is completed before any transfer or borrow side effect.
    for (const operation of entry.effects) {
      authority.authorize(grants.get(operation), { ...context, operation });
    }

    const leases: BorrowLease<unknown>[] = [];
    try {
      const prepared = entry.parameters.map((parameter, index) => {
        const value = args[index];
        if (parameter.ownership === "move") {
          return (value as ResourceOwner<unknown>).move();
        }
        if (parameter.ownership === "borrow_shared" || parameter.ownership === "borrow_exclusive") {
          if (!(value instanceof ResourceOwner)) {
            throw new ResourceSafetyError("borrow-unavailable", "borrow parameter is not a managed owner");
          }
          const lease = value.borrow(parameter.ownership === "borrow_shared" ? "shared" : "exclusive");
          leases.push(lease as BorrowLease<unknown>);
          return lease;
        }
        return value;
      });
      const result = entry.implementation(...prepared);
      if (!entry.resultValidate(result)) {
        throw new ResourceSafetyError("result-mismatch", "dynamic call result failed its registered type contract");
      }
      return result;
    } finally {
      for (const lease of leases.reverse()) lease.close();
    }
  }
}
