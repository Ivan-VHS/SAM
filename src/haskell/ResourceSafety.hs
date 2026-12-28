{-# LANGUAGE DataKinds #-}
{-# LANGUAGE GADTs #-}
{-# LANGUAGE KindSignatures #-}
{-# LANGUAGE LinearTypes #-}
{-# LANGUAGE RankNTypes #-}
{-# LANGUAGE ScopedTypeVariables #-}

module ResourceSafety
  ( Owner
  , Borrow
  , Ur(..)
  , newOwner
  , readOwner
  , writeOwner
  , moveOwner
  , releaseOwner
  , withBorrow
  , readBorrow
  , writeBorrow
  , EffectOperation(..)
  , CapabilityRequest(..)
  , CapabilityToken
  , HostCapabilityAuthority
  , newHostAuthority
  , issueCapability
  , authorizeBatch
  , DynamicRegistry
  , newDynamicRegistry
  , registerDynamic
  , callDynamic
  , SafetyError(..)
  , runResourceSafetyProbe
  , Nat(..)
  , Fin
  , Vec(..)
  , index
  , firstIndex
  ) where

import Control.Concurrent.MVar
import Data.Dynamic
import Data.IORef
import Data.List (sort)
import qualified Data.Map.Strict as Map
import Data.Map.Strict (Map)
import Data.Typeable
import Data.Word

-- Indexed vectors give a bounded-index guarantee at compile time.
-- A Fin n cannot represent an index outside the vector's Peano length.
data Nat = Zero | Succ Nat

data Fin (n :: Nat) where
  FZ :: Fin ('Succ n)
  FS :: Fin n -> Fin ('Succ n)

data Vec (n :: Nat) a where
  VNil :: Vec 'Zero a
  VCons :: a -> Vec n a -> Vec ('Succ n) a

index :: Fin n -> Vec n a -> a
index FZ (VCons value _) = value
index (FS position) (VCons _ rest) = index position rest

firstIndex :: Fin ('Succ n)
firstIndex = FZ

-- Ur marks a value that may be copied even when the outer owner is linear.
data Ur a where
  Ur :: a -> Ur a

data Owner a where
  Owner :: Ur (IORef a) %1 -> Ur Word64 %1 -> Owner a

data Borrow scope a where
  Borrow :: Ur (IORef a) %1 -> Borrow scope a

newOwner :: a -> IO (Owner a)
newOwner value = do
  ref <- newIORef value
  pure (Owner (Ur ref) (Ur 1))

readOwner :: Owner a %1 -> IO (Ur a, Owner a)
readOwner (Owner (Ur ref) (Ur generation)) = do
  value <- readIORef ref
  pure (Ur value, Owner (Ur ref) (Ur generation))

writeOwner :: Owner a %1 -> a -> IO (Owner a)
writeOwner (Owner (Ur ref) (Ur generation)) value = do
  writeIORef ref value
  pure (Owner (Ur ref) (Ur generation))

moveOwner :: Owner a %1 -> IO (Owner a)
moveOwner (Owner (Ur ref) (Ur generation)) =
  pure (Owner (Ur ref) (Ur (generation + 1)))

releaseOwner :: Owner a %1 -> IO ()
releaseOwner (Owner (Ur _ref) (Ur _generation)) = pure ()

-- The region variable is universally quantified and absent from result b:
-- a borrow cannot be returned by the callback or retained in its result type.
withBorrow :: Owner a %1 -> (forall scope. Borrow scope a %1 -> IO b) -> IO (Owner a, b)
withBorrow (Owner (Ur ref) (Ur generation)) use = do
  result <- use (Borrow (Ur ref))
  pure (Owner (Ur ref) (Ur generation), result)

readBorrow :: Borrow scope a %1 -> IO (Ur a)
readBorrow (Borrow (Ur ref)) = Ur <$> readIORef ref

writeBorrow :: Borrow scope a %1 -> a -> IO ()
writeBorrow (Borrow (Ur ref)) value = writeIORef ref value

data EffectOperation
  = ConsoleRead | ConsoleWrite
  | FilesystemRead | FilesystemWrite
  | NetworkReceive | NetworkSend
  | ProcessSpawn | NativeInvoke
  | DeviceRead | DeviceWrite
  | MemoryAllocate | MemoryRelease
  deriving (Eq, Ord, Show)

data CapabilityRequest = CapabilityRequest
  { requestPrincipal :: String
  , requestResource :: String
  , requestObject :: String
  , requestGeneration :: Word64
  , requestOperation :: EffectOperation
  , requestRangeStart :: Word64
  , requestRangeEnd :: Word64
  } deriving (Eq, Show)

newtype CapabilityToken = CapabilityToken Word64
  deriving (Eq, Ord, Show)

data Grant = Grant
  { grantRequest :: CapabilityRequest
  , grantExpires :: Word64
  , grantRemaining :: Word64
  }

newtype HostCapabilityAuthority = HostCapabilityAuthority (MVar (Word64, Map Word64 Grant))

data SafetyError
  = MissingGrant | ExpiredGrant | WrongPrincipal | WrongObjectGeneration
  | WrongOperation | OutOfRange | QuotaExhausted
  | UnknownDynamicSymbol | SignatureMismatch | ArgumentMismatch
  | DuplicateDynamicRegistration
  deriving (Eq, Show)

newHostAuthority :: IO HostCapabilityAuthority
newHostAuthority = HostCapabilityAuthority <$> newMVar (1, Map.empty)

issueCapability
  :: HostCapabilityAuthority
  -> CapabilityRequest
  -> Word64
  -> Word64
  -> IO CapabilityToken
issueCapability (HostCapabilityAuthority lock) request expires quota =
  modifyMVar lock $ \(next, grants) -> do
    let grant = Grant request expires quota
    pure ((next + 1, Map.insert next grant grants), CapabilityToken next)

authorizeBatch
  :: HostCapabilityAuthority
  -> [(CapabilityToken, CapabilityRequest)]
  -> Word64
  -> IO (Either SafetyError ())
authorizeBatch (HostCapabilityAuthority lock) requests now =
  modifyMVar lock $ \(next, grants) ->
    let validateOne (CapabilityToken token, request) =
          case Map.lookup token grants of
            Nothing -> Left MissingGrant
            Just grant
              | grantExpires grant <= now -> Left ExpiredGrant
              | requestPrincipal (grantRequest grant) /= requestPrincipal request -> Left WrongPrincipal
              | requestResource (grantRequest grant) /= requestResource request -> Left WrongPrincipal
              | requestObject (grantRequest grant) /= requestObject request -> Left WrongObjectGeneration
              | requestGeneration (grantRequest grant) /= requestGeneration request -> Left WrongObjectGeneration
              | requestOperation (grantRequest grant) /= requestOperation request -> Left WrongOperation
              | requestRangeStart request < requestRangeStart (grantRequest grant) -> Left OutOfRange
              | requestRangeEnd request > requestRangeEnd (grantRequest grant) -> Left OutOfRange
              | requestRangeStart request >= requestRangeEnd request -> Left OutOfRange
              | grantRemaining grant == 0 -> Left QuotaExhausted
              | otherwise -> Right ()
        validation = if null requests then Right () else foldl combine (Right ()) requests
        combine (Left err) _ = Left err
        combine (Right ()) item = validateOne item
    in case validation of
      Left err -> pure ((next, grants), Left err)
      Right () ->
        let decrement table (CapabilityToken token, _) =
              Map.adjust (\grant -> grant { grantRemaining = grantRemaining grant - 1 }) token table
            updated = foldl decrement grants requests
        in pure ((next, updated), Right ())

data DynamicEntry = DynamicEntry
  { dynamicSignature :: String
  , dynamicArguments :: [String]
  , dynamicEffects :: [EffectOperation]
  , dynamicImplementation :: [Dynamic] -> IO Dynamic
  }

newtype DynamicRegistry = DynamicRegistry (MVar (Map String DynamicEntry))

newDynamicRegistry :: IO DynamicRegistry
newDynamicRegistry = DynamicRegistry <$> newMVar Map.empty

registerDynamic
  :: DynamicRegistry -> String -> String -> [String]
  -> [EffectOperation] -> ([Dynamic] -> IO Dynamic)
  -> IO (Either SafetyError ())
registerDynamic (DynamicRegistry lock) name signature arguments effects implementation =
  modifyMVar lock $ \entries ->
    if Map.member name entries
      then pure (entries, Left DuplicateDynamicRegistration)
      else
        let entry = DynamicEntry signature arguments effects implementation
        in pure (Map.insert name entry entries, Right ())

callDynamic
  :: DynamicRegistry
  -> HostCapabilityAuthority
  -> String
  -> String
  -> [Dynamic]
  -> [(CapabilityToken, CapabilityRequest)]
  -> Word64
  -> IO (Either SafetyError Dynamic)
callDynamic (DynamicRegistry lock) authority name signature arguments grants now = do
  entries <- readMVar lock
  case Map.lookup name entries of
    Nothing -> pure (Left UnknownDynamicSymbol)
    Just entry
      | dynamicSignature entry /= signature -> pure (Left SignatureMismatch)
      | length arguments /= length (dynamicArguments entry) -> pure (Left ArgumentMismatch)
      | zipWith (\expected value -> expected == show (dynTypeRep value))
          (dynamicArguments entry) arguments /= replicate (length arguments) True ->
          pure (Left ArgumentMismatch)
      | sort (map (requestOperation . snd) grants) /= sort (dynamicEffects entry)
          && any (\effect -> effect `notElem` map (requestOperation . snd) grants) (dynamicEffects entry) ->
          pure (Left MissingGrant)
      | sort (map (requestOperation . snd) grants) /= sort (dynamicEffects entry) ->
          pure (Left WrongOperation)
      | otherwise -> do
          authorized <- authorizeBatch authority grants now
          case authorized of
            Left err -> pure (Left err)
            Right () -> Right <$> dynamicImplementation entry arguments

runResourceSafetyProbe :: IO ()
runResourceSafetyProbe = do
  let bounded = VCons 17 (VCons 23 VNil)
  if index firstIndex bounded /= 17 then fail "indexed vector lookup failed" else pure ()
  owner <- newOwner (41 :: Int)
  (Ur firstValue, owner1) <- readOwner owner
  if firstValue /= 41 then fail "linear owner read failed" else pure ()
  (owner2, Ur borrowedValue) <- withBorrow owner1 readBorrow
  if borrowedValue /= 41 then fail "rank-2 borrow read failed" else pure ()
  owner3 <- writeOwner owner2 42
  (Ur updated, owner4) <- readOwner owner3
  if updated /= 42 then fail "linear owner write failed" else pure ()
  owner5 <- moveOwner owner4
  releaseOwner owner5

  authority <- newHostAuthority
  registry <- newDynamicRegistry
  let request = CapabilityRequest "sam-host" "storage/log" "file-1" 3 FilesystemRead 0 64
  token <- issueCapability authority request 100 1
  let implementation values = pure (toDyn ((fromDyn (head values) (0 :: Int)) + 1))
  registered <- registerDynamic registry "math.increment" "v1(int)->int"
    ["Int"] [FilesystemRead] implementation
  case registered of
    Left err -> fail (show err)
    Right () -> pure ()
  let missingCall = callDynamic registry authority "math.increment" "v1(int)->int"
        [toDyn (4 :: Int)] [] 10
  missing <- missingCall
  case missing of
    Left MissingGrant -> pure ()
    Left other -> fail ("dynamic effect returned the wrong error: " ++ show other)
    Right _ -> fail "dynamic effect bypass accepted"
  let allowedCall = callDynamic registry authority "math.increment" "v1(int)->int"
        [toDyn (4 :: Int)] [(token, request)] 10
  result <- allowedCall
  case result of
    Left err -> fail (show err)
    Right value ->
      if fromDynamic value /= Just (5 :: Int) then fail "dynamic result mismatch" else pure ()
  putStrLn "SAM_HASKELL_RESOURCE_SAFETY:PASS"
