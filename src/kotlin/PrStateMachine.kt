package dak.automerge.v10

enum class LifecycleState { DRAFT, OPEN_REVIEW, QUEUED_LOCKED, MERGED, RELEASED, CLOSED }

object PrStateMachine {
    fun canEnterQueue(ciGreen: Boolean, approvals: Int, threadsResolved: Boolean, hasAutoMerge: Boolean): Boolean =
        ciGreen && approvals >= 1 && threadsResolved && hasAutoMerge
}
