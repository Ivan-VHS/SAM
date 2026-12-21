module Main where

import MergeGuards
import ResourceSafety (runResourceSafetyProbe)

eligible :: QueueEvidence
eligible = QueueEvidence
  { isOpen = True
  , isDraft = False
  , checksPresent = True
  , ciGreen = True
  , approvals = 1
  , requiredApprovals = 1
  , threadsResolved = True
  , hasAutoMergeIntent = True
  , hasBlockingLabel = False
  , hasConventionalTitle = True
  }

main :: IO ()
main = do
  if canAutoMerge eligible /= Eligible then fail "eligible PR rejected" else pure ()
  if canAutoMerge (eligible { ciGreen = False }) /= Rejected "checks_not_green"
    then fail "red CI must block queue admission" else pure ()
  if canAutoMerge (eligible { approvals = 0 }) /= Rejected "approval_required"
    then fail "missing approval must block queue admission" else pure ()
  runResourceSafetyProbe
  putStrLn "SAM_HASKELL_CONTRACT:PASS"
