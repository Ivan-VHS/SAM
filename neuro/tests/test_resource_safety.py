from __future__ import annotations

import unittest

from neuro.resource_safety import (
    BorrowMode,
    CapabilityRequest,
    DynamicCallRegistry,
    DynamicContext,
    DynamicContract,
    DynamicParameter,
    EffectOperation,
    HostCapabilityAuthority,
    OwnershipMode,
    ResourceKind,
    ResourceOwner,
    SafetyError,
)


class LinearResourceSafetyTests(unittest.TestCase):
    def test_move_invalidates_old_owner_and_preserves_payload(self):
        owner = ResourceOwner.create(
            41, ResourceKind.MEMORY, ["read", "write", "move", "release"]
        )
        moved = owner.move()
        self.assertEqual(moved.read(), 41)
        with self.assertRaisesRegex(SafetyError, "stale-owner"):
            owner.read()

    def test_shared_and_exclusive_borrow_lifetimes(self):
        owner = ResourceOwner.create(
            3, ResourceKind.MEMORY, ["read", "write", "move", "release"]
        )
        with owner.borrow(BorrowMode.SHARED) as first:
            with owner.borrow(BorrowMode.SHARED) as second:
                self.assertEqual(first.read(), 3)
                self.assertEqual(second.read(), 3)
                with self.assertRaisesRegex(SafetyError, "borrow-conflict"):
                    owner.move()
        with owner.borrow(BorrowMode.EXCLUSIVE) as exclusive:
            with self.assertRaisesRegex(SafetyError, "borrow-conflict"):
                owner.read()
            exclusive.write(9)
        self.assertEqual(owner.read(), 9)

    def test_release_is_one_shot(self):
        owner = ResourceOwner.create(7, ResourceKind.FILE, ["read", "release"])
        owner.release()
        with self.assertRaisesRegex(SafetyError, "stale-owner"):
            owner.read()
        with self.assertRaisesRegex(SafetyError, "stale-owner"):
            owner.release()

    def test_capability_batch_is_atomic_with_respect_to_quota(self):
        authority = HostCapabilityAuthority()
        read = CapabilityRequest("sam", "storage", "file-1", 3,
                                 EffectOperation.FILESYSTEM_READ, 0, 64)
        token = authority.issue(read, expires_at=100, quota=1)
        write = CapabilityRequest("sam", "storage", "file-1", 3,
                                  EffectOperation.FILESYSTEM_WRITE, 0, 64)
        write_token = authority.issue(write, expires_at=100, quota=1)
        out_of_range = CapabilityRequest("sam", "storage", "file-1", 3,
                                         EffectOperation.FILESYSTEM_WRITE, 0, 128)
        with self.assertRaisesRegex(SafetyError, "out-of-range"):
            authority.authorize_batch([(token, read), (write_token, out_of_range)], now=10)
        # The failed second leg does not burn the first token's quota.
        authority.authorize_batch([(token, read)], now=10)
        with self.assertRaisesRegex(SafetyError, "quota-exceeded"):
            authority.authorize_batch([(token, read)], now=10)
        with self.assertRaisesRegex(SafetyError, "quota-exceeded"):
            authority.authorize_batch([(token, read)], now=10)

    def test_dynamic_call_requires_grant_before_move(self):
        owner = ResourceOwner.create(77, ResourceKind.MEMORY, ["read", "move", "release"])
        registry = DynamicCallRegistry()
        registry.register("storage.consume", DynamicContract(
            "v1(move:Memory)->int",
            (DynamicParameter(ResourceOwner, OwnershipMode.MOVE),),
            (EffectOperation.FILESYSTEM_READ,),
            int,
            lambda values: values[0].read(),
        ))
        authority = HostCapabilityAuthority()
        context = DynamicContext("sam-host", "storage/log", "file-1", 3, 0, 64, 10)
        with self.assertRaisesRegex(SafetyError, "missing-grant"):
            registry.dispatch("storage.consume", "v1(move:Memory)->int", [owner],
                              authority=authority, grants={}, context=context)
        self.assertEqual(owner.read(), 77)

        request = CapabilityRequest("sam-host", "storage/log", "file-1", 3,
                                    EffectOperation.FILESYSTEM_READ, 0, 64)
        token = authority.issue(request, expires_at=100, quota=1)
        result = registry.dispatch(
            "storage.consume", "v1(move:Memory)->int", [owner], authority=authority,
            grants={EffectOperation.FILESYSTEM_READ: token}, context=context,
        )
        self.assertEqual(result, 77)
        with self.assertRaisesRegex(SafetyError, "stale-owner"):
            owner.read()

    def test_unknown_symbol_signature_and_result_contract_fail_closed(self):
        registry = DynamicCallRegistry()
        registry.register("math.twice", DynamicContract(
            "v1(int)->int",
            (DynamicParameter(int, OwnershipMode.VALUE),),
            (),
            int,
            lambda values: values[0] * 2,
        ))
        authority = HostCapabilityAuthority()
        context = DynamicContext("sam", "math", "m1", 1, 0, 1, 1)
        with self.assertRaisesRegex(SafetyError, "unknown-symbol"):
            registry.dispatch("math.unknown", "v1(int)->int", [2],
                              authority=authority, grants={}, context=context)
        with self.assertRaisesRegex(SafetyError, "signature-mismatch"):
            registry.dispatch("math.twice", "wrong", [2],
                              authority=authority, grants={}, context=context)


if __name__ == "__main__":
    unittest.main()
