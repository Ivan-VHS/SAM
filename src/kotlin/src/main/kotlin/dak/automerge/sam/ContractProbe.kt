package dak.automerge.sam

fun main() {
    val eligible = QueueContext(
        LifecycleState.OPEN_REVIEW, true, true, 1, 1, true, true, false
    )
    check(PrStateMachine.evaluate(eligible).allowed)
    check(!PrStateMachine.evaluate(eligible.copy(ciGreen = false)).allowed)
    check(!PrStateMachine.evaluate(eligible.copy(approvals = 0)).allowed)
    check(PrStateMachine.forcePushPermitted(repositorySetting = true))
    val owner = ResourceOwner.create(
        41, SafetyResourceKind.MEMORY,
        setOf("read", "write", "move", "release")
    )
    val sharedA = owner.borrow(SafetyBorrowMode.SHARED)
    val sharedB = owner.borrow(SafetyBorrowMode.SHARED)
    check(sharedA.read() == 41)
    check(runCatching { owner.move() }.exceptionOrNull() is ResourceSafetyException)
    sharedA.close()
    sharedB.close()
    val exclusive = owner.borrow(SafetyBorrowMode.EXCLUSIVE)
    check(runCatching { owner.read() }.exceptionOrNull() is ResourceSafetyException)
    exclusive.write(42)
    exclusive.close()
    check(owner.read() == 42)

    val dynamic = DynamicCallRegistry()
    dynamic.register(
        "storage.consume",
        DynamicCallContract(
            "v1(move:Memory)->int",
            listOf(DynamicParameter({ it is ResourceOwner<*> }, SafetyOwnership.MOVE)),
            listOf(SafetyEffect.FILESYSTEM_READ),
            { it is Int },
            { values -> (values[0] as ResourceOwner<Int>).read() }
        )
    )
    val moveOwner = ResourceOwner.create(
        77, SafetyResourceKind.MEMORY,
        setOf("read", "move", "release")
    )
    val authority = HostCapabilityAuthority()
    val context = DynamicContext("sam-host", "storage/log", "file-1", 3, 0, 64, 10)
    check(runCatching {
        dynamic.dispatch("storage.consume", "v1(move:Memory)->int", listOf(moveOwner),
            authority, emptyMap(), context)
    }.exceptionOrNull() is ResourceSafetyException)
    check(moveOwner.read() == 77) // missing grant must not consume the owner
    val request = CapabilityRequest(
        context.principal, context.resource, context.objectId, context.generation,
        SafetyEffect.FILESYSTEM_READ, context.rangeStart, context.rangeEnd
    )
    val grant = authority.issue(request, 100, 1)
    val result = dynamic.dispatch(
        "storage.consume", "v1(move:Memory)->int", listOf(moveOwner),
        authority, mapOf(SafetyEffect.FILESYSTEM_READ to grant), context
    )
    check(result == 77)
    check(runCatching { moveOwner.read() }.exceptionOrNull() is ResourceSafetyException)

    println("SAM_KOTLIN_RESOURCE_SAFETY:PASS")
    println("SAM_KOTLIN_CONTRACT:PASS")
}
