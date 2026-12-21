package dak.automerge.sam

enum class LifecycleState { DRAFT, OPEN_REVIEW, QUEUED_LOCKED, MERGED, RELEASED, CLOSED }

data class QueueContext(
    val state: LifecycleState,
    val checksPresent: Boolean,
    val ciGreen: Boolean,
    val approvals: Int,
    val requiredApprovals: Int,
    val threadsResolved: Boolean,
    val autoMergeIntent: Boolean,
    val hasBlockingLabel: Boolean,
)

data class GateDecision(val allowed: Boolean, val reason: String)

object PrStateMachine {
    fun evaluate(context: QueueContext): GateDecision = when {
        context.state != LifecycleState.OPEN_REVIEW -> GateDecision(false, "not_open_review")
        !context.checksPresent -> GateDecision(false, "missing_checks")
        !context.ciGreen -> GateDecision(false, "checks_not_green")
        !context.threadsResolved -> GateDecision(false, "threads_unresolved")
        context.approvals < maxOf(1, context.requiredApprovals) -> GateDecision(false, "approval_required")
        !context.autoMergeIntent -> GateDecision(false, "missing_intent")
        context.hasBlockingLabel -> GateDecision(false, "blocking_label")
        else -> GateDecision(true, "eligible")
    }

    fun forcePushPermitted(repositorySetting: Boolean): Boolean = repositorySetting
}
