package main

import (
	"errors"
	"fmt"
	"sync"
)

type ResourceKind string
type BorrowMode string
type EffectOperation string
type OwnershipMode string

const (
	KindFile ResourceKind = "file"
	KindMemory ResourceKind = "memory"
	KindDevice ResourceKind = "device"
	KindDMA ResourceKind = "dma"
	KindLibrary ResourceKind = "library"
	KindProcess ResourceKind = "process"

	BorrowShared BorrowMode = "shared"
	BorrowExclusive BorrowMode = "exclusive"

	OwnValue OwnershipMode = "value"
	OwnBorrowShared OwnershipMode = "borrow_shared"
	OwnBorrowExclusive OwnershipMode = "borrow_exclusive"
	OwnMove OwnershipMode = "move"

	EffectFilesystemRead EffectOperation = "filesystem.read"
	EffectFilesystemWrite EffectOperation = "filesystem.write"
	EffectNetworkReceive EffectOperation = "network.receive"
	EffectNetworkSend EffectOperation = "network.send"
	EffectProcessSpawn EffectOperation = "process.spawn"
	EffectNativeInvoke EffectOperation = "native.invoke"
	EffectDeviceRead EffectOperation = "device.read"
	EffectDeviceWrite EffectOperation = "device.write"
	EffectMemoryAllocate EffectOperation = "memory.allocate"
	EffectMemoryRelease EffectOperation = "memory.release"
)

var (
	ErrStaleOwner = errors.New("stale or moved resource owner")
	ErrWrongKind = errors.New("resource kind mismatch")
	ErrPermission = errors.New("resource right denied")
	ErrBorrowConflict = errors.New("borrow conflict")
	ErrStaleLease = errors.New("borrow lease is stale")
	ErrMissingGrant = errors.New("host capability grant is missing")
	ErrQuota = errors.New("host capability quota exhausted")
	ErrDynamicCall = errors.New("dynamic call contract rejected")
)

type resourceSlot struct {
	generation uint64
	ownerID uint64
	kind ResourceKind
	rights map[string]bool
	value any
	active bool
	leases map[uint64]BorrowMode
}

type ResourceRegistry struct {
	mu sync.Mutex
	slots map[uint32]*resourceSlot
	nextSlot uint32
	nextOwner uint64
	nextLease uint64
}

func NewResourceRegistry() *ResourceRegistry {
	return &ResourceRegistry{slots: make(map[uint32]*resourceSlot), nextOwner: 1, nextLease: 1}
}

type ResourceOwner struct {
	registry *ResourceRegistry
	slot uint32
	generation uint64
	ownerID uint64
	kind ResourceKind
	valid bool
}

func (r *ResourceRegistry) NewOwner(kind ResourceKind, value any, rights ...string) (*ResourceOwner, error) {
	if kind == "" || len(rights) == 0 { return nil, ErrPermission }
	allowed := map[string]bool{"read":true,"write":true,"move":true,"release":true,"execute":true,"manage":true}
	set := make(map[string]bool, len(rights))
	for _, right := range rights {
		if !allowed[right] { return nil, ErrPermission }
		set[right] = true
	}
	r.mu.Lock()
	defer r.mu.Unlock()
	if r.nextOwner == ^uint64(0) { return nil, errors.New("owner identity exhausted") }
	slotID := r.nextSlot
	r.nextSlot++
	slot := &resourceSlot{generation:1,ownerID:r.nextOwner,kind:kind,rights:set,value:value,active:true,leases:make(map[uint64]BorrowMode)}
	r.nextOwner++
	r.slots[slotID] = slot
	return &ResourceOwner{registry:r,slot:slotID,generation:slot.generation,ownerID:slot.ownerID,kind:kind,valid:true},nil
}

func (o *ResourceOwner) slotLocked() (*resourceSlot,error) {
	if o == nil || !o.valid || o.registry == nil { return nil,ErrStaleOwner }
	slot := o.registry.slots[o.slot]
	if slot == nil || !slot.active || slot.generation != o.generation || slot.ownerID != o.ownerID {
		return nil,ErrStaleOwner
	}
	if slot.kind != o.kind { return nil,ErrWrongKind }
	return slot,nil
}

func (o *ResourceOwner) Read() (any,error) {
	r:=o.registry; if r==nil{return nil,ErrStaleOwner};r.mu.Lock();defer r.mu.Unlock()
	slot,err:=o.slotLocked();if err!=nil{return nil,err}
	if !slot.rights["read"] {return nil,ErrPermission}
	for _,mode:=range slot.leases {if mode==BorrowExclusive{return nil,ErrBorrowConflict}}
	return slot.value,nil
}

func (o *ResourceOwner) Write(value any) error {
	r:=o.registry;if r==nil{return ErrStaleOwner};r.mu.Lock();defer r.mu.Unlock()
	slot,err:=o.slotLocked();if err!=nil{return err}
	if !slot.rights["write"] {return ErrPermission}
	if len(slot.leases)!=0{return ErrBorrowConflict}
	slot.value=value;return nil
}

func (o *ResourceOwner) CanMove() bool {
	r:=o.registry;if r==nil{return false};r.mu.Lock();defer r.mu.Unlock()
	slot,err:=o.slotLocked();return err==nil&&slot.rights["move"]&&len(slot.leases)==0
}

func (o *ResourceOwner) CanBorrow(mode BorrowMode) bool {
	r:=o.registry
	if r==nil { return false }
	r.mu.Lock()
	defer r.mu.Unlock()
	slot,err:=o.slotLocked()
	if err!=nil { return false }
	if mode==BorrowShared && !slot.rights["read"] { return false }
	if mode==BorrowExclusive && !slot.rights["write"] { return false }
	if mode!=BorrowShared && mode!=BorrowExclusive { return false }
	for _,active:=range slot.leases {
		if mode==BorrowExclusive || active==BorrowExclusive { return false }
	}
	return true
}

func (o *ResourceOwner) Move() (*ResourceOwner,error) {
	r:=o.registry;if r==nil{return nil,ErrStaleOwner};r.mu.Lock();defer r.mu.Unlock()
	slot,err:=o.slotLocked();if err!=nil{return nil,err}
	if !slot.rights["move"] {return nil,ErrPermission}
	if len(slot.leases)!=0 {return nil,ErrBorrowConflict}
	if r.nextOwner==^uint64(0){return nil,errors.New("owner identity exhausted")}
	slot.ownerID=r.nextOwner;r.nextOwner++;o.valid=false
	return &ResourceOwner{registry:r,slot:o.slot,generation:o.generation,ownerID:slot.ownerID,kind:o.kind,valid:true},nil
}

func (o *ResourceOwner) Release() error {
	r:=o.registry;if r==nil{return ErrStaleOwner};r.mu.Lock();defer r.mu.Unlock()
	slot,err:=o.slotLocked();if err!=nil{return err}
	if !slot.rights["release"] {return ErrPermission}
	if len(slot.leases)!=0{return ErrBorrowConflict}
	slot.active=false;slot.ownerID=0;slot.value=nil;slot.generation++;o.valid=false
	return nil
}

func (o *ResourceOwner) Borrow(mode BorrowMode) (*BorrowLease,error) {
	r:=o.registry;if r==nil{return nil,ErrStaleOwner};r.mu.Lock();defer r.mu.Unlock()
	slot,err:=o.slotLocked();if err!=nil{return nil,err}
	if mode==BorrowShared&&!slot.rights["read"] {return nil,ErrPermission}
	if mode==BorrowExclusive&&!slot.rights["write"] {return nil,ErrPermission}
	if mode!=BorrowShared&&mode!=BorrowExclusive {return nil,ErrPermission}
	for _,active:=range slot.leases {
		if mode==BorrowExclusive||active==BorrowExclusive {return nil,ErrBorrowConflict}
	}
	if r.nextLease==^uint64(0){return nil,errors.New("borrow lease identity exhausted")}
	id:=r.nextLease;r.nextLease++;slot.leases[id]=mode
	return &BorrowLease{owner:o,id:id,mode:mode,active:true},nil
}

type BorrowLease struct { owner *ResourceOwner; id uint64; mode BorrowMode; active bool }

func (l *BorrowLease) Read() (any,error) {
	if l==nil||l.owner==nil||l.owner.registry==nil{return nil,ErrStaleLease}
	r:=l.owner.registry;r.mu.Lock();defer r.mu.Unlock()
	if !l.active{return nil,ErrStaleLease}
	slot:=r.slots[l.owner.slot]
	if slot==nil||!slot.active||slot.generation!=l.owner.generation||slot.leases[l.id]!=l.mode{return nil,ErrStaleLease}
	if l.mode==BorrowExclusive || l.mode==BorrowShared { return slot.value,nil }
	return nil,ErrStaleLease
}

func (l *BorrowLease) Write(value any) error {
	if l==nil||l.owner==nil||l.owner.registry==nil{return ErrStaleLease}
	r:=l.owner.registry;r.mu.Lock();defer r.mu.Unlock()
	if !l.active{return ErrStaleLease}
	if l.mode!=BorrowExclusive{return ErrPermission}
	slot:=r.slots[l.owner.slot]
	if slot==nil||!slot.active||slot.generation!=l.owner.generation||slot.leases[l.id]!=l.mode{return ErrStaleLease}
	slot.value=value;return nil
}

func (l *BorrowLease) Close() error {
	if l==nil||l.owner==nil||l.owner.registry==nil{return ErrStaleLease}
	r:=l.owner.registry;r.mu.Lock();defer r.mu.Unlock()
	if !l.active{return ErrStaleLease}
	slot:=r.slots[l.owner.slot]
	if slot==nil||!slot.active||slot.generation!=l.owner.generation{return ErrStaleLease}
	if _,ok:=slot.leases[l.id];!ok{return ErrStaleLease}
	delete(slot.leases,l.id);l.active=false;return nil
}

type CapabilityRequest struct {
	Principal string
	Resource string
	ObjectID string
	Generation uint64
	Operation EffectOperation
	RangeStart uint64
	RangeEnd uint64
	ExpiresAt uint64
	Quota uint64
}
type CapabilityToken struct { id uint64 }
type capabilityGrant struct { CapabilityRequest; remaining uint64 }
type HostCapabilityAuthority struct { mu sync.Mutex; next uint64; grants map[uint64]*capabilityGrant }

func NewHostCapabilityAuthority() *HostCapabilityAuthority {
	return &HostCapabilityAuthority{next:1,grants:make(map[uint64]*capabilityGrant)}
}
func (a *HostCapabilityAuthority) Issue(request CapabilityRequest) (CapabilityToken,error) {
	if request.Principal==""||request.Resource==""||request.ObjectID==""||request.Generation==0||
		request.RangeEnd<=request.RangeStart||request.Quota==0||request.ExpiresAt==0{return CapabilityToken{},ErrMissingGrant}
	a.mu.Lock();defer a.mu.Unlock()
	id:=a.next;a.next++;a.grants[id]=&capabilityGrant{CapabilityRequest:request,remaining:request.Quota}
	return CapabilityToken{id:id},nil
}
func (a *HostCapabilityAuthority) Authorize(token CapabilityToken, request CapabilityRequest, now uint64) error {
	return a.AuthorizeBatch([]CapabilityRequest{request}, map[EffectOperation]CapabilityToken{request.Operation:token}, now)
}

func (a *HostCapabilityAuthority) AuthorizeBatch(requests []CapabilityRequest, tokens map[EffectOperation]CapabilityToken, now uint64) error {
	if a==nil { return ErrMissingGrant }
	a.mu.Lock();defer a.mu.Unlock()
	used:=make(map[uint64]bool,len(requests))
	// Validate the whole effect set before decrementing any quota.
	for _,request:=range requests {
		token,ok:=tokens[request.Operation];if !ok{return ErrMissingGrant}
		grant:=a.grants[token.id];if grant==nil{return ErrMissingGrant}
		if used[token.id] { return ErrPermission }
		used[token.id]=true
		if grant.ExpiresAt<=now{return errors.New("capability expired")}
		if grant.Principal!=request.Principal||grant.Resource!=request.Resource{return ErrPermission}
		if grant.ObjectID!=request.ObjectID||grant.Generation!=request.Generation{return ErrStaleOwner}
		if grant.Operation!=request.Operation{return ErrPermission}
		if request.RangeStart<grant.RangeStart||request.RangeEnd>grant.RangeEnd||request.RangeEnd<=request.RangeStart{return ErrPermission}
		if grant.remaining==0{return ErrQuota}
	}
	for _,request:=range requests {
		grant:=a.grants[tokens[request.Operation].id]
		grant.remaining--
	}
	return nil
}

type DynamicOwnership string
const (
	DynamicValue DynamicOwnership = "value"
	DynamicBorrowShared DynamicOwnership = "borrow_shared"
	DynamicBorrowExclusive DynamicOwnership = "borrow_exclusive"
	DynamicMove DynamicOwnership = "move"
)
type DynamicParameter struct { Ownership DynamicOwnership; Validate func(any)bool }
type DynamicContext struct { Principal,Resource,ObjectID string; Generation,RangeStart,RangeEnd,Now uint64 }
type DynamicImplementation func([]any)(any,error)
type DynamicCallContract struct {
	Signature string
	Parameters []DynamicParameter
	Effects []EffectOperation
	ValidateResult func(any)bool
	Implementation DynamicImplementation
}
type DynamicCallRegistry struct { mu sync.RWMutex; entries map[string]DynamicCallContract }

func NewDynamicCallRegistry()*DynamicCallRegistry{return &DynamicCallRegistry{entries:make(map[string]DynamicCallContract)}}
func (r *DynamicCallRegistry) Register(name string,contract DynamicCallContract)error{
	if name==""||contract.Signature==""||contract.Implementation==nil||contract.ValidateResult==nil{return ErrDynamicCall}
	r.mu.Lock();defer r.mu.Unlock();if _,ok:=r.entries[name];ok{return ErrDynamicCall};r.entries[name]=contract;return nil
}
func (r *DynamicCallRegistry) Dispatch(name, signature string, args []any,
	authority *HostCapabilityAuthority, grants map[EffectOperation]CapabilityToken,
	context DynamicContext) (any, error) {
	r.mu.RLock()
	contract, ok := r.entries[name]
	r.mu.RUnlock()
	if !ok || contract.Signature != signature || len(args) != len(contract.Parameters) {
		return nil, ErrDynamicCall
	}
	linearCount := 0
	for i, param := range contract.Parameters {
		if param.Validate != nil && !param.Validate(args[i]) { return nil, ErrDynamicCall }
		if param.Ownership == DynamicValue { continue }
		owner, ok := args[i].(*ResourceOwner)
		if !ok || owner == nil { return nil, ErrDynamicCall }
		linearCount++
		if linearCount > 1 { return nil, ErrDynamicCall }
		switch param.Ownership {
		case DynamicMove:
			if !owner.CanMove() { return nil, ErrBorrowConflict }
		case DynamicBorrowShared:
			if !owner.CanBorrow(BorrowShared) { return nil, ErrBorrowConflict }
		case DynamicBorrowExclusive:
			if !owner.CanBorrow(BorrowExclusive) { return nil, ErrBorrowConflict }
		default:
			return nil, ErrDynamicCall
		}
	}

	requests := make([]CapabilityRequest, 0, len(contract.Effects))
	for _, effect := range contract.Effects {
		requests = append(requests, CapabilityRequest{
			Principal: context.Principal, Resource: context.Resource,
			ObjectID: context.ObjectID, Generation: context.Generation,
			Operation: effect, RangeStart: context.RangeStart,
			RangeEnd: context.RangeEnd,
		})
	}
	if len(requests) != 0 {
		if authority == nil { return nil, ErrMissingGrant }
		if err := authority.AuthorizeBatch(requests, grants, context.Now); err != nil { return nil, err }
	}

	prepared := append([]any(nil), args...)
	leases := make([]*BorrowLease, 0, 1)
	// The first pass creates a single borrow lease (if requested) and cannot
	// transfer ownership. A borrow conflict therefore never follows a move.
	for i, param := range contract.Parameters {
		if param.Ownership == DynamicBorrowShared || param.Ownership == DynamicBorrowExclusive {
			owner := args[i].(*ResourceOwner)
			mode := BorrowShared
			if param.Ownership == DynamicBorrowExclusive { mode = BorrowExclusive }
			lease, err := owner.Borrow(mode)
			if err != nil { return nil, err }
			leases = append(leases, lease)
			prepared[i] = lease
		}
	}
	// At most one linear argument is admitted, so the ownership transfer is
	// atomic with respect to other arguments in this call.
	for i, param := range contract.Parameters {
		if param.Ownership == DynamicMove {
			moved, err := args[i].(*ResourceOwner).Move()
			if err != nil {
				for j := len(leases)-1; j >= 0; j-- { _ = leases[j].Close() }
				return nil, err
			}
			prepared[i] = moved
		}
	}
	result, err := contract.Implementation(prepared)
	for i := len(leases)-1; i >= 0; i-- { _ = leases[i].Close() }
	if err != nil { return nil, err }
	if !contract.ValidateResult(result) { return nil, ErrDynamicCall }
	return result, nil
}

func IsStaleOwner(err error) bool { return errors.Is(err,ErrStaleOwner) }
func ResourceIdentity(owner *ResourceOwner) string {
	if owner==nil{return "<nil>"};return fmt.Sprintf("%d:%d:%d",owner.slot,owner.generation,owner.ownerID)
}
