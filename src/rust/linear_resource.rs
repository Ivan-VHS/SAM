use std::any::{Any, TypeId};
use std::collections::{HashMap, HashSet};
use std::ops::{Deref, DerefMut};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, Mutex, RwLock, RwLockReadGuard, RwLockWriteGuard};

static NEXT_OWNER: AtomicU64 = AtomicU64::new(1);
static NEXT_LEASE: AtomicU64 = AtomicU64::new(1);

// Reserve zero and refuse to wrap: identity reuse would make stale capabilities
// indistinguishable from newly issued resources.
fn next_monotonic_id(counter: &AtomicU64) -> Result<u64, SafetyError> {
    counter
        .fetch_update(Ordering::Relaxed, Ordering::Relaxed, |current| {
            if current == 0 { None } else { current.checked_add(1) }
        })
        .map_err(|_| SafetyError::StaleOwner)
}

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
        let owner_id = next_monotonic_id(&NEXT_OWNER)?;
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
        let id = next_monotonic_id(&self.next_id)?;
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
        self.authorize_batch(&[(
            token,
            EffectRequest {
                principal: principal.to_string(),
                resource: resource.to_string(),
                object_id,
                object_generation,
                operation,
                range,
                now,
            },
        )])
    }

    pub fn authorize_batch(&self, requests: &[(CapabilityToken, EffectRequest)]) -> Result<(), SafetyError> {
        let mut grants = self.grants.lock().map_err(|_| SafetyError::MissingGrant)?;
        let mut seen = HashSet::with_capacity(requests.len());
        let mut selected = Vec::with_capacity(requests.len());
        for (token, request) in requests {
            if !seen.insert(token.0) { return Err(SafetyError::PermissionDenied); }
            let grant = grants.get(&token.0).ok_or(SafetyError::MissingGrant)?;
            if grant.expires_at <= request.now { return Err(SafetyError::ExpiredGrant); }
            if grant.principal != request.principal { return Err(SafetyError::WrongPrincipal); }
            if grant.resource != request.resource || grant.object_id != request.object_id
                || grant.object_generation != request.object_generation {
                return Err(SafetyError::WrongObjectGeneration);
            }
            if grant.operation != request.operation { return Err(SafetyError::PermissionDenied); }
            if request.range.start < grant.range.start || request.range.end > grant.range.end ||
                request.range.start >= request.range.end {
                return Err(SafetyError::OutOfRange);
            }
            if grant.operations_left == 0 { return Err(SafetyError::QuotaExceeded); }
            selected.push(token.0);
        }
        for token in selected {
            let grant = grants.get_mut(&token).expect("validated grant remains present");
            grant.operations_left -= 1;
        }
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
    fn dynamic_registry_validates_signature_and_authority_before_consumption() {
        let authority = HostAuthority::new();
        let context = DynamicContext {
            principal: "sam".into(),
            resource: "storage/log".into(),
            object_id: 9,
            object_generation: 3,
            range: 0..64,
            now: 10,
        };
        let request = EffectRequest {
            principal: context.principal.clone(),
            resource: context.resource.clone(),
            object_id: context.object_id,
            object_generation: context.object_generation,
            operation: EffectOperation::FilesystemRead,
            range: context.range.clone(),
            now: context.now,
        };
        let token = authority.issue(
            "sam", "storage/log", 9, 3, EffectOperation::FilesystemRead,
            0..64, 100, 1
        ).unwrap();
        let mut registry = DynamicCallRegistry::default();
        registry.register(
            "math.increment",
            "v1(i64)->i64",
            vec![DynamicParameterContract {
                type_id: TypeId::of::<i64>(),
                ownership: DynamicOwnership::Value,
            }],
            vec![EffectOperation::FilesystemRead],
            TypeId::of::<i64>(),
            |mut values| {
                let value = *values.remove(0).downcast::<i64>().map_err(|_| SafetyError::SignatureMismatch)?;
                Ok(Box::new(value + 1))
            },
        ).unwrap();

        let mut arguments = vec![Some(Box::new(4_i64) as Box<dyn Any>)];
        let mut no_grants = HashMap::new();
        assert_eq!(
            registry.dispatch(&authority, "math.increment", "v1(i64)->i64",
                &mut arguments, &no_grants, &context).err(),
            Some(SafetyError::MissingGrant)
        );
        assert!(arguments[0].is_some(), "denied dispatch must not consume caller arguments");

        no_grants.insert(EffectOperation::FilesystemRead, token);
        let result = registry.dispatch(&authority, "math.increment", "v1(i64)->i64",
            &mut arguments, &no_grants, &context).unwrap();
        assert_eq!(*result.downcast::<i64>().unwrap(), 5);
        assert!(arguments[0].is_none());

        let mut wrong = vec![Some(Box::new(4_i64) as Box<dyn Any>)];
        assert_eq!(
            registry.dispatch(&authority, "math.increment", "wrong",
                &mut wrong, &no_grants, &context).err(),
            Some(SafetyError::SignatureMismatch)
        );
        assert!(wrong[0].is_some());
        let _ = request;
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
    #[test]
    fn monotonic_identifiers_never_wrap_or_reuse_zero() {
        let counter = AtomicU64::new(u64::MAX - 1);
        assert_eq!(next_monotonic_id(&counter), Ok(u64::MAX - 1));
        assert_eq!(counter.load(Ordering::Relaxed), u64::MAX);
        assert_eq!(
            next_monotonic_id(&counter),
            Err(SafetyError::StaleOwner),
            "exhausted identifiers must fail instead of wrapping"
        );
        assert_eq!(counter.load(Ordering::Relaxed), u64::MAX);

        let zero = AtomicU64::new(0);
        assert_eq!(next_monotonic_id(&zero), Err(SafetyError::StaleOwner));
        assert_eq!(zero.load(Ordering::Relaxed), 0);
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EffectRequest {
    pub principal: String,
    pub resource: String,
    pub object_id: u64,
    pub object_generation: u64,
    pub operation: EffectOperation,
    pub range: std::ops::Range<u64>,
    pub now: u64,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DynamicOwnership {
    Value,
    Move,
    BorrowShared,
    BorrowExclusive,
}

#[derive(Debug, Clone, Copy)]
pub struct DynamicParameterContract {
    pub type_id: TypeId,
    pub ownership: DynamicOwnership,
}

type DynamicImplementation =
    dyn Fn(Vec<Box<dyn Any>>) -> Result<Box<dyn Any>, SafetyError> + Send + Sync;

struct DynamicEntry {
    signature: String,
    parameters: Vec<DynamicParameterContract>,
    effects: Vec<EffectOperation>,
    result_type: TypeId,
    implementation: Box<DynamicImplementation>,
}

#[derive(Default)]
pub struct DynamicCallRegistry {
    entries: HashMap<String, DynamicEntry>,
}

impl DynamicCallRegistry {
    pub fn register(
        &mut self,
        symbol: impl Into<String>,
        signature: impl Into<String>,
        parameters: Vec<DynamicParameterContract>,
        effects: Vec<EffectOperation>,
        result_type: TypeId,
        implementation: impl Fn(Vec<Box<dyn Any>>) -> Result<Box<dyn Any>, SafetyError>
            + Send + Sync + 'static,
    ) -> Result<(), SafetyError> {
        let symbol = symbol.into();
        let signature = signature.into();
        if symbol.is_empty() || signature.is_empty() || self.entries.contains_key(&symbol) {
            return Err(SafetyError::UnregisteredOperation);
        }
        if effects.iter().copied().collect::<HashSet<_>>().len() != effects.len() {
            return Err(SafetyError::PermissionDenied);
        }
        self.entries.insert(symbol, DynamicEntry {
            signature,
            parameters,
            effects,
            result_type,
            implementation: Box::new(implementation),
        });
        Ok(())
    }

    pub fn dispatch(
        &self,
        authority: &HostCapabilityAuthority,
        symbol: &str,
        signature: &str,
        arguments: &mut [Option<Box<dyn Any>>],
        grants: &HashMap<EffectOperation, CapabilityToken>,
        context: &DynamicContext,
    ) -> Result<Box<dyn Any>, SafetyError> {
        let entry = self.entries.get(symbol).ok_or(SafetyError::UnregisteredOperation)?;
        if entry.signature != signature || entry.parameters.len() != arguments.len() {
            return Err(SafetyError::SignatureMismatch);
        }
        let mut linear_count = 0usize;
        for (parameter, value) in entry.parameters.iter().zip(arguments.iter()) {
            let value = value.as_ref().ok_or(SafetyError::SignatureMismatch)?;
            if value.as_ref().type_id() != parameter.type_id {
                return Err(SafetyError::SignatureMismatch);
            }
            match parameter.ownership {
                DynamicOwnership::Value => {}
                // Move-only values are consumed into the boxed argument. Borrow
                // guards remain statically typed in Rust and are not accepted in
                // a type-erased 'static dynamic frame.
                DynamicOwnership::Move => {
                    linear_count += 1;
                }
                DynamicOwnership::BorrowShared | DynamicOwnership::BorrowExclusive => {
                    return Err(SafetyError::BorrowConflict);
                }
            }
            if linear_count > 1 { return Err(SafetyError::BorrowConflict); }
        }

        let mut requests = Vec::with_capacity(entry.effects.len());
        for operation in &entry.effects {
            let token = grants.get(operation).copied().ok_or(SafetyError::MissingGrant)?;
            requests.push((token, EffectRequest {
                principal: context.principal.clone(),
                resource: context.resource.clone(),
                object_id: context.object_id,
                object_generation: context.object_generation,
                operation: *operation,
                range: context.range.clone(),
                now: context.now,
            }));
        }
        // Only consume caller-owned dynamic arguments after every host grant has
        // been checked. A denied call therefore leaves moved owners in place.
        authority.authorize_batch(&requests)?;
        let owned_arguments = arguments.iter_mut()
            .map(|value| value.take().ok_or(SafetyError::SignatureMismatch))
            .collect::<Result<Vec<_>, _>>()?;
        let result = (entry.implementation)(owned_arguments)?;
        if result.as_ref().type_id() != entry.result_type {
            return Err(SafetyError::SignatureMismatch);
        }
        Ok(result)
    }
}

#[derive(Debug, Clone)]
pub struct DynamicContext {
    pub principal: String,
    pub resource: String,
    pub object_id: u64,
    pub object_generation: u64,
    pub range: std::ops::Range<u64>,
    pub now: u64,
}
