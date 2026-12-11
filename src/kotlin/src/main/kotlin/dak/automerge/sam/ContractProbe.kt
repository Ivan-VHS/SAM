package dak.automerge.sam

fun main() {
    val eligible = QueueContext(
        LifecycleState.OPEN_REVIEW, true, true, 1, 1, true, true, false
    )
    check(PrStateMachine.evaluate(eligible).allowed)
    check(!PrStateMachine.evaluate(eligible.copy(ciGreen = false)).allowed)
    check(!PrStateMachine.evaluate(eligible.copy(approvals = 0)).allowed)
    check(PrStateMachine.forcePushPermitted(repositorySetting = true))
    println("SAM_KOTLIN_CONTRACT:PASS")
}
