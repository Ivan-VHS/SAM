module MergeGuards
  ( QueueEvidence(..)
  , GateDecision(..)
  , canAutoMerge
  ) where

data QueueEvidence = QueueEvidence
  { isOpen :: Bool
  , isDraft :: Bool
  , checksPresent :: Bool
  , ciGreen :: Bool
  , approvals :: Int
  , requiredApprovals :: Int
  , threadsResolved :: Bool
  , hasAutoMergeIntent :: Bool
  , hasBlockingLabel :: Bool
  , hasConventionalTitle :: Bool
  } deriving (Eq, Show)

data GateDecision = Eligible | Rejected String
  deriving (Eq, Show)

canAutoMerge :: QueueEvidence -> GateDecision
canAutoMerge pr
  | not (isOpen pr) = Rejected "not_open"
  | isDraft pr = Rejected "draft"
  | not (checksPresent pr) = Rejected "missing_checks"
  | not (ciGreen pr) = Rejected "checks_not_green"
  | not (threadsResolved pr) = Rejected "threads_unresolved"
  | approvals pr < max 1 (requiredApprovals pr) = Rejected "approval_required"
  | not (hasAutoMergeIntent pr) = Rejected "missing_intent"
  | hasBlockingLabel pr = Rejected "blocking_label"
  | not (hasConventionalTitle pr) = Rejected "invalid_title"
  | otherwise = Eligible
