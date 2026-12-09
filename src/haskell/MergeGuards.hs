module MergeGuards where

canAutoMerge :: Bool -> Bool -> Bool -> Bool -> Bool
canAutoMerge isDraft ciGreen threadsResolved hasIntent =
  not isDraft && ciGreen && threadsResolved && hasIntent
