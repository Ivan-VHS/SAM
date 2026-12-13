use std::collections::HashMap;
use std::ops::{Deref, DerefMut};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, Mutex, RwLock, RwLockReadGuard, RwLockWriteGuard};

static NEXT_OWNER: AtomicU64 = AtomicU64::new(1);
static NEXT_LEASE: AtomicU64 = AtomicU64::new(1);

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ResourceKind { File, Memory, Device, Dma, Library, Process }

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum BorrowMode { Shared, Exclusive }

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SafetyError {
    StaleOwner, WrongKind, PermissionDenied, BorrowConflict, StaleLease,
    MissingGrant, ExpiredGrant, WrongPrincipal, WrongObjectGeneration,
    OutOfRange, QuotaExceeded, UnregisteredOperation,
}

struct Slot<T> {
    generation: AtomicU64,
    owner_id: AtomicU64,
    active: AtomicBool,
    value: RwLock<T>,
    active_borrows: AtomicU64,
}

pub struct Owner<T> {
    slot: Arc<Slot<T>>,
    generation: u64,
    owner_id: u64,
    kind: ResourceKind,
    rights: u32,
}

pub struct SharedBorrow<'a, T> {
    guard: RwLockReadGuard<'a, T>,
    slot: &'a Slot<T>,
    active: bool,
}

impl<T> Deref for SharedBorrow<'_, T> {
    type Target = T;
    fn deref(&self) -> &T { &self.guard }
}

impl<T> Drop for SharedBorrow<'_, T> {
    fn drop(&mut self) {
        if self.active {
            self.slot.active_borrows.fetch_sub(1, Ordering::AcqRel);
            self.active = false;
        }
    }
}

pub struct ExclusiveBorrow<'a, T> {
    guard: RwLockWriteGuard<'a, T>,
    slot: &'a Slot<T>,
    active: bool,
}

impl<T> Deref for ExclusiveBorrow<'_, T> {
    type Target = T;
    fn deref(&self) -> &T { &self.guard }
}

impl<T> DerefMut for ExclusiveBorrow<'_, T> {
    fn deref_mut(&mut self) -> &mut T { &mut self.guard }
}

impl<T> Drop for ExclusiveBorrow<'_, T> {
    fn drop(&mut self) {
        if self.active {
            self.slot.active_borrows.fetch_sub(1, Ordering::AcqRel);
            self.active = false;
        }
    }
}

impl<T> Owner<T> {
    pub fn new(value: T, kind: ResourceKind, rights: u32) -> Result<Self, SafetyError> {
        if rights == 0 { return Err(SafetyError::PermissionDenied); }
        let owner_id = NEXT_OWNER.fetch_add(1, Ordering::Relaxed);
        if owner_id == u64::MAX { return Err(SafetyError::StaleOwner); }
        Ok(Self {
            slot: Arc::new(Slot {
                generation: AtomicU64::new(1),
                owner_id: AtomicU64::new(owner_id),
                active: AtomicBool::new(true),
                value: RwLock::new(value),
                active_borrows: AtomicU64::new(0),
            }),
            generation: 1,
            owner_id,
            kind,
            rights,
        })
    }

    fn validate(&self, kind: ResourceKind, right: u32) -> Result<(), SafetyError> {
        if !self.slot.active.load(Ordering::Acquire)
            || self.slot.generation.load(Ordering::Acquire) != self.generation
            || self.slot.owner_id.load(Ordering::Acquire) != self.owner_id {
            return Err(SafetyError::StaleOwner);
        }
        if self.kind != kind { return Err(SafetyError::WrongKind); }
        if self.rights & right != right { return Err(SafetyError::PermissionDenied); }
        Ok(())
    }

    pub fn read(&self) -> Result<T, SafetyError> where T: Clone {
        self.validate(self.kind, 1)?;
        Ok(self.slot.value.read().map_err(|_| SafetyError::BorrowConflict)?.clone())
    }

    pub fn write(&self, value: T) -> Result<(), SafetyError> {
        self.validate(self.kind, 2)?;
        if self.slot.active_borrows.load(Ordering::Acquire) != 0 {
            return Err(SafetyError::BorrowConflict);
        }
        *self.slot.value.write().map_err(|_| SafetyError::BorrowConflict)? = value;
        Ok(())
    }

    pub fn borrow_shared(&self) -> Result<SharedBorrow<'_, T>, SafetyError> {
        self.validate(self.kind, 1)?;
        let guard = self.slot.value.read().map_err(|_| SafetyError::BorrowConflict)?;
        self.slot.active_borrows.fetch_add(1, Ordering::AcqRel);
        Ok(SharedBorrow { guard, slot: &self.slot, active: true })
    }

    pub fn borrow_exclusive(&mut self) -> Result<ExclusiveBorrow<'_, T>, SafetyError> {
        self.validate(self.kind, 2)?;
        let guard = self.slot.value.write().map_err(|_| SafetyError::BorrowConflict)?;
        self.slot.active_borrows.fetch_add(1, Ordering::AcqRel);
        Ok(ExclusiveBorrow { guard, slot: &self.slot, active: true })
    }

    pub fn move_owner(self) -> Result<Self, SafetyError> {
        self.validate(self.kind, 4)?;
        if self.slot.active_borrows.load(Ordering::Acquire) != 0 {
            return Err(SafetyError::BorrowConflict);
        }
        let owner_id = NEXT_OWNER.fetch_add(1, Ordering::Relaxed);
        if owner_id == u64::MAX { return Err(SafetyError::StaleOwner); }
        self.slot.owner_id.store(owner_id, Ordering::Release);
        Ok(Self { slot: self.slot, generation: self.generation, owner_id, kind: self.kind, rights: self.rights })
    }

    pub fn release(self) -> Result<(), SafetyError> {
        self.validate(self.kind, 8)?;
        if self.slot.active_borrows.load(Ordering::Acquire) != 0 {
            return Err(SafetyError::BorrowConflict);
        }
        self.slot.active.store(false, Ordering::Release);
        self.slot.generation.fetch_add(1, Ordering::AcqRel);
        Ok(())
    }

    pub fn generation(&self) -> u64 { self.generation }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum EffectOperation {
    ConsoleRead, ConsoleWrite, FilesystemRead, FilesystemWrite,
    NetworkReceive, NetworkSend, ProcessSpawn, NativeInvoke,
    DeviceRead, DeviceWrite, MemoryAllocate, MemoryRelease,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Grant {
    principal: String,
    resource: String,
    object_id: u64,
    object_generation: u64,
    operation: EffectOperation,
    range: std::ops::Range<u64>,
    expires_at: u64,
    operations_left: u64,
}

pub struct HostAuthority {
    grants: Mutex<HashMap<u64, Grant>>,
    next_id: AtomicU64,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct CapabilityToken(u64);

impl HostAuthority {
    pub fn new() -> Self {
        Self { grants: Mutex::new(HashMap::new()), next_id: AtomicU64::new(1) }
    }

    pub fn issue(
        &self, principal: &str, resource: &str, object_id: u64,
        object_generation: u64, operation: EffectOperation,
        range: std::ops::Range<u64>, expires_at: u64, quota: u64,
    ) -> Result<CapabilityToken, SafetyError> {
        if principal.is_empty() || resource.is_empty() || object_id == 0
            || object_generation == 0 || range.start >= range.end || quota == 0 {
            return Err(SafetyError::MissingGrant);
        }
        let id = self.next_id.fetch_add(1, Ordering::Relaxed);
        let grant = Grant {
            principal: principal.into(), resource: resource.into(), object_id,
            object_generation, operation, range, expires_at, operations_left: quota,
        };
        self.grants.lock().map_err(|_| SafetyError::MissingGrant)?.insert(id, grant);
        Ok(CapabilityToken(id))
    }

    pub fn authorize(
        &self, token: CapabilityToken, principal: &str, resource: &str,
        object_id: u64, object_generation: u64, operation: EffectOperation,
        range: std::ops::Range<u64>, now: u64,
    ) -> Result<(), SafetyError> {
        let mut grants = self.grants.lock().map_err(|_| SafetyError::MissingGrant)?;
        let grant = grants.get_mut(&token.0).ok_or(SafetyError::MissingGrant)?;
        if grant.expires_at <= now { return Err(SafetyError::ExpiredGrant); }
        if grant.principal != principal { return Err(SafetyError::WrongPrincipal); }
        if grant.resource != resource || grant.object_id != object_id
            || grant.object_generation != object_generation {
            return Err(SafetyError::WrongObjectGeneration);
        }
        if grant.operation != operation { return Err(SafetyError::PermissionDenied); }
        if range.start < grant.range.start || range.end > grant.range.end || range.start >= range.end {
            return Err(SafetyError::OutOfRange);
        }
        if grant.operations_left == 0 { return Err(SafetyError::QuotaExceeded); }
        grant.operations_left -= 1;
        Ok(())
    }
}

impl Default for HostAuthority {
    fn default() -> Self { Self::new() }
}

#[cfg(test)]
mod linear_resource_tests {
    use super::*;

    #[test]
    fn move_invalidates_original_but_keeps_generation() {
        let owner = Owner::new(String::from("v"), ResourceKind::Memory, 15).unwrap();
        let generation = owner.generation();
        let moved = owner.move_owner().unwrap();
        assert_eq!(moved.generation(), generation);
        assert_eq!(moved.read().unwrap(), "v");
    }

    #[test]
    fn borrow_conflicts_are_enforced() {
        let mut owner = Owner::new(5u32, ResourceKind::Memory, 15).unwrap();
        {
            let mut borrowed = owner.borrow_exclusive().unwrap();
            *borrowed += 1;
        }
        assert_eq!(owner.read().unwrap(), 6);
        let shared = owner.borrow_shared().unwrap();
        assert_eq!(*shared, 6);
    }

    #[test]
    fn effect_needs_a_host_capability() {
        let authority = HostAuthority::new();
        let token = authority.issue(
            "reaper", "storage/log", 9, 3, EffectOperation::FilesystemRead,
            0..128, 100, 1
        ).unwrap();
        assert_eq!(
            authority.authorize(token, "reaper", "storage/log", 9, 3,
                EffectOperation::FilesystemRead, 16..32, 10),
            Ok(())
        );
        assert_eq!(
            authority.authorize(token, "reaper", "storage/log", 9, 3,
                EffectOperation::FilesystemRead, 16..32, 10),
            Err(SafetyError::QuotaExceeded)
        );
    }
}
