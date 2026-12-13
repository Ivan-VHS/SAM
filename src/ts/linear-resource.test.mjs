import test from "node:test";
import assert from "node:assert/strict";
import {
  DynamicCallRegistry,
  HostCapabilityAuthority,
  ResourceOwner,
  ResourceSafetyError,
} from "./dist/linear-resource.js";

const owner = (value = 7) =>
  ResourceOwner.create(value, "memory", ["read", "write", "move", "release"]);

test("move consumes old owner identity and preserves generation", () => {
  const original = owner();
  const generation = original.currentGeneration;
  const moved = original.move();
  assert.equal(moved.currentGeneration, generation);
  assert.equal(moved.read(), 7);
  assert.throws(() => original.read(), (error) => error.code === "stale-owner");
});

test("shared borrows coexist and exclusive borrow blocks all aliases", () => {
  const value = owner(3);
  const first = value.borrow("shared");
  const second = value.borrow("shared");
  assert.equal(first.read(), 3);
  assert.throws(() => value.write(4), (error) => error.code === "borrow-conflict");
  assert.throws(() => value.borrow("exclusive"), (error) => error.code === "borrow-conflict");
  first.close();
  second.close();
  const exclusive = value.borrow("exclusive");
  assert.throws(() => value.read(), (error) => error.code === "borrow-conflict");
  exclusive.write(5);
  exclusive.close();
  assert.equal(value.read(), 5);
});

test("release is one-shot and generation-qualified", () => {
  const value = owner();
  value.release();
  assert.throws(() => value.read(), (error) => error.code === "stale-owner");
  assert.throws(() => value.release(), (error) => error.code === "stale-owner");
});

test("unknown dynamic symbol and signature mismatch fail closed", () => {
  const registry = new DynamicCallRegistry();
  registry.register("memory.read", "v1(read:Owner)->number",
    [{ validate: (value) => value instanceof ResourceOwner, ownership: "value" }],
    [], (result) => typeof result === "number",
    (value) => value.read());
  const value = owner();
  const authority = new HostCapabilityAuthority();
  assert.throws(
    () => registry.dispatch("unknown", "v1", [], authority, new Map(), {
      principal: "sam", resource: "memory", objectId: "1",
      generation: 1, rangeStart: 0, rangeEnd: 1, now: 1,
    }),
    (error) => error.code === "unknown-dynamic-symbol",
  );
  assert.throws(
    () => registry.dispatch("memory.read", "wrong", [value], authority, new Map(), {
      principal: "sam", resource: "memory", objectId: "1",
      generation: 1, rangeStart: 0, rangeEnd: 1, now: 1,
    }),
    (error) => error.code === "signature-mismatch",
  );
});

test("missing host grant cannot consume a move argument", () => {
  const registry = new DynamicCallRegistry();
  registry.register("storage.consume", "v1(move:Memory)->number",
    [{ validate: (value) => value instanceof ResourceOwner, ownership: "move" }],
    ["filesystem.read"], (result) => typeof result === "number",
    (value) => value.read());
  const value = owner(99);
  const authority = new HostCapabilityAuthority();
  const context = {
    principal: "sam", resource: "storage/file", objectId: "file-1",
    generation: 1, rangeStart: 0, rangeEnd: 64, now: 10,
  };
  assert.throws(
    () => registry.dispatch("storage.consume", "v1(move:Memory)->number",
      [value], authority, new Map(), context),
    (error) => error.code === "missing-grant",
  );
  assert.equal(value.read(), 99);
});

test("dynamic call authorizes first, then moves and validates result", () => {
  const registry = new DynamicCallRegistry();
  registry.register("storage.consume", "v1(move:Memory)->number",
    [{ validate: (value) => value instanceof ResourceOwner, ownership: "move" }],
    ["filesystem.read"], (result) => typeof result === "number",
    (value) => value.read());
  const value = owner(42);
  const authority = new HostCapabilityAuthority();
  const context = {
    principal: "sam", resource: "storage/file", objectId: "file-1",
    generation: 1, rangeStart: 0, rangeEnd: 64, now: 10,
  };
  const token = authority.issue({ ...context, operation: "filesystem.read", expiresAt: 100, quota: 1 });
  const result = registry.dispatch(
    "storage.consume", "v1(move:Memory)->number", [value], authority,
    new Map([["filesystem.read", token]]), context,
  );
  assert.equal(result, 42);
  assert.throws(() => value.read(), (error) => error.code === "stale-owner");
});

test("dynamic exclusive borrow is scoped to the call", () => {
  const registry = new DynamicCallRegistry();
  let escaped;
  registry.register("memory.update", "v1(borrow-exclusive:Memory)->number",
    [{ validate: (value) => value instanceof ResourceOwner, ownership: "borrow_exclusive" }],
    [], (result) => typeof result === "number",
    (lease) => { escaped = lease; lease.write(13); return lease.read(); });
  const value = owner(1);
  assert.equal(registry.dispatch("memory.update", "v1(borrow-exclusive:Memory)->number",
    [value], new HostCapabilityAuthority(), new Map(), {
      principal: "sam", resource: "memory", objectId: "m1",
      generation: 1, rangeStart: 0, rangeEnd: 1, now: 1,
    }), 13);
  assert.equal(value.read(), 13);
  assert.throws(() => escaped.read(), (error) => error.code === "stale-lease");
});
