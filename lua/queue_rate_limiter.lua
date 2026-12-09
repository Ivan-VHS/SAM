local M = {}

function M.allow_fleet_tick(tokens, capacity)
  if tokens > 0 then
    return true, tokens - 1
  end
  return false, 0
end

return M
