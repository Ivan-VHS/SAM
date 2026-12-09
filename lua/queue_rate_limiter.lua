local M = {}

local function positive_number(value, fallback)
  if type(value) ~= "number" or value ~= value or value < 0 then
    return fallback
  end
  return value
end

function M.new(capacity, refill_per_tick, initial_tokens)
  capacity = positive_number(capacity, 1)
  refill_per_tick = positive_number(refill_per_tick, 0)
  local tokens = positive_number(initial_tokens, capacity)
  if capacity < 1 then capacity = 1 end
  if tokens > capacity then tokens = capacity end

  return {
    capacity = capacity,
    refill_per_tick = refill_per_tick,
    tokens = tokens,
    tick = 0,
  }
end

function M.allow_fleet_tick(bucket, cost)
  assert(type(bucket) == "table", "bucket is required")
  cost = positive_number(cost, 1)
  if cost == 0 then return true, bucket.tokens end

  bucket.tokens = math.min(
    bucket.capacity,
    bucket.tokens + bucket.refill_per_tick
  )
  bucket.tick = bucket.tick + 1

  if bucket.tokens < cost then
    return false, bucket.tokens
  end
  bucket.tokens = bucket.tokens - cost
  return true, bucket.tokens
end

return M
