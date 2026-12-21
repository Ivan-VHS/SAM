local M = {}

local owners = setmetatable({}, { __mode = "k" })
local leases = setmetatable({}, { __mode = "k" })
local grants = setmetatable({}, { __mode = "k" })
local next_owner = 1
local next_lease = 1

local function fail(code, message)
  return nil, { code = code, message = message }
end

local owner_mt = {
  __metatable = "linear resource owner",
  __newindex = function() error("owner identity is opaque", 2) end,
  __index = function() return nil end,
}
local lease_mt = {
  __metatable = "resource borrow lease",
  __newindex = function() error("lease identity is opaque", 2) end,
}
local token_mt = {
  __metatable = "host capability token",
  __newindex = function() error("capability token is opaque", 2) end,
}

local function owner_state(owner)
  local state = owners[owner]
  if not state or not state.active then return nil, "stale_owner" end
  return state
end

function M.new_owner(kind, value, rights)
  if type(kind) ~= "string" or kind == "" or type(rights) ~= "table" then
    return fail("invalid_owner", "resource kind and rights are required")
  end
  local right_set = {}
  for _, right in ipairs(rights) do
    if right ~= "read" and right ~= "write" and right ~= "move" and
       right ~= "release" and right ~= "execute" and right ~= "manage" then
      return fail("invalid_rights", "unknown resource right")
    end
    right_set[right] = true
  end
  if next(right_set) == nil then return fail("invalid_rights", "empty resource rights") end
  local owner = setmetatable({}, owner_mt)
  owners[owner] = {
    kind = kind, value = value, rights = right_set, generation = 1,
    owner_id = next_owner, active = true, leases = {},
  }
  next_owner = next_owner + 1
  return owner
end

function M.read_owner(owner)
  local state, err = owner_state(owner)
  if not state then return fail(err, "owner is stale") end
  if not state.rights.read then return fail("permission_denied", "read right required") end
  for _, mode in pairs(state.leases) do
    if mode == "exclusive" then return fail("borrow_conflict", "exclusive borrow blocks owner read") end
  end
  return state.value
end

function M.write_owner(owner, value)
  local state, err = owner_state(owner)
  if not state then return fail(err, "owner is stale") end
  if not state.rights.write then return fail("permission_denied", "write right required") end
  if next(state.leases) ~= nil then return fail("borrow_conflict", "active borrow blocks owner write") end
  state.value = value
  return true
end

function M.can_move(owner)
  local state = owner_state(owner)
  return state ~= nil and state.rights.move and next(state.leases) == nil
end

function M.can_borrow(owner, mode)
  local state = owner_state(owner)
  if not state then return false end
  if mode == "shared" then
    if not state.rights.read then return false end
    for _, active in pairs(state.leases) do if active == "exclusive" then return false end end
    return true
  end
  if mode == "exclusive" then return state.rights.write and next(state.leases) == nil end
  return false
end

function M.move_owner(owner)
  local state, err = owner_state(owner)
  if not state then return fail(err, "owner is stale") end
  if not state.rights.move then return fail("permission_denied", "move right required") end
  if next(state.leases) ~= nil then return fail("borrow_conflict", "cannot move while borrowed") end
  local moved = setmetatable({}, owner_mt)
  state.owner_id = next_owner
  next_owner = next_owner + 1
  owners[owner] = nil
  owners[moved] = state
  return moved
end

function M.release_owner(owner)
  local state, err = owner_state(owner)
  if not state then return fail(err, "owner is stale") end
  if not state.rights.release then return fail("permission_denied", "release right required") end
  if next(state.leases) ~= nil then return fail("borrow_conflict", "cannot release while borrowed") end
  state.active = false
  state.owner_id = 0
  state.generation = state.generation + 1
  owners[owner] = nil
  return true
end

function M.borrow(owner, mode)
  local state, err = owner_state(owner)
  if not state then return fail(err, "owner is stale") end
  if not M.can_borrow(owner, mode) then return fail("borrow_conflict", "borrow mode or rights are not admissible") end
  local id = next_lease
  next_lease = next_lease + 1
  local lease = setmetatable({}, lease_mt)
  state.leases[id] = mode
  leases[lease] = { state = state, owner = owner, generation = state.generation, id = id, mode = mode, active = true }
  return lease
end

local function lease_state(lease)
  local info = leases[lease]
  if not info or not info.active or not info.state.active or
     info.state.generation ~= info.generation or info.state.leases[info.id] ~= info.mode then
    return nil
  end
  return info
end

function M.read_borrow(lease)
  local info = lease_state(lease)
  if not info then return fail("stale_lease", "borrow lease expired") end
  return info.state.value
end

function M.write_borrow(lease, value)
  local info = lease_state(lease)
  if not info then return fail("stale_lease", "borrow lease expired") end
  if info.mode ~= "exclusive" then return fail("permission_denied", "shared borrow is read-only") end
  info.state.value = value
  return true
end

function M.close_borrow(lease)
  local info = lease_state(lease)
  if not info then return fail("stale_lease", "borrow lease expired") end
  info.state.leases[info.id] = nil
  info.active = false
  leases[lease] = nil
  return true
end

function M.new_authority()
  return { grants = {} }
end

function M.issue_capability(authority, request, expires_at, quota)
  if type(authority) ~= "table" or type(request) ~= "table" or
     type(expires_at) ~= "number" or expires_at <= 0 or
     type(quota) ~= "number" or quota <= 0 then
    return fail("invalid_grant", "capability request is malformed")
  end
  local token = setmetatable({}, token_mt)
  grants[token] = { request = request, expires_at = expires_at, remaining = quota }
  authority.grants[token] = true
  return token
end

local function request_matches(actual, requested)
  return actual.principal == requested.principal and
    actual.resource == requested.resource and actual.object_id == requested.object_id and
    actual.generation == requested.generation and actual.operation == requested.operation and
    requested.range_start >= actual.range_start and requested.range_end <= actual.range_end and
    requested.range_end > requested.range_start
end

function M.authorize_batch(authority, requests, now)
  if type(authority) ~= "table" or type(requests) ~= "table" then
    return fail("invalid_authority", "authority and requests are required")
  end
  local seen, selected = {}, {}
  for _, item in ipairs(requests) do
    local token, request = item.token, item.request
    if seen[token] then return fail("duplicate_grant", "capability token reused in batch") end
    seen[token] = true
    local grant = grants[token]
    if not grant or not authority.grants[token] then return fail("missing_grant", "declared effect has no host grant") end
    if grant.expires_at <= now then return fail("expired_grant", "host grant expired") end
    if not request_matches(grant.request, request) then return fail("capability_mismatch", "scope, principal or operation mismatch") end
    if grant.remaining <= 0 then return fail("quota_exceeded", "capability quota exhausted") end
    selected[#selected + 1] = grant
  end
  -- Decrement only after the entire batch has been validated.
  for _, grant in ipairs(selected) do grant.remaining = grant.remaining - 1 end
  return true
end

function M.new_registry() return {} end

function M.register_dynamic(registry, name, signature, parameters, effects, validate_result, implementation)
  if type(registry) ~= "table" or type(name) ~= "string" or name == "" or
     registry[name] ~= nil or type(signature) ~= "string" or signature == "" or
     type(parameters) ~= "table" or type(effects) ~= "table" or
     type(validate_result) ~= "function" or type(implementation) ~= "function" then
    return fail("invalid_registration", "dynamic contract is invalid or duplicated")
  end
  local unique = {}
  for _, effect in ipairs(effects) do
    if unique[effect] then return fail("duplicate_effect", "effect list has duplicates") end
    unique[effect] = true
  end
  registry[name] = {
    signature = signature, parameters = parameters, effects = effects,
    validate_result = validate_result, implementation = implementation,
  }
  return true
end

function M.dispatch(registry, authority, name, signature, arguments, grant_map, context, now)
  local contract = registry[name]
  if not contract then return fail("unknown_dynamic_symbol", "dynamic symbol is not registered") end
  if contract.signature ~= signature then return fail("signature_mismatch", "dynamic signature mismatch") end
  if #arguments ~= #contract.parameters then return fail("arity_mismatch", "dynamic argument count mismatch") end
  local linear_count = 0
  for index, parameter in ipairs(contract.parameters) do
    local value = arguments[index]
    if not parameter.validate(value) then return fail("type_mismatch", "dynamic argument failed validation") end
    if parameter.ownership ~= "value" then
      if type(value) ~= "table" or not owners[value] then return fail("ownership_mismatch", "linear argument is not an owner") end
      linear_count = linear_count + 1
      if linear_count > 1 then return fail("linear_arity", "v1 admits one linear argument per call") end
      local mode = parameter.ownership == "borrow_shared" and "shared" or
        parameter.ownership == "borrow_exclusive" and "exclusive" or nil
      if parameter.ownership == "move" then
        if not M.can_move(value) then return fail("move_unavailable", "owner cannot be moved") end
      elseif mode and not M.can_borrow(value, mode) then
        return fail("borrow_unavailable", "borrow is not admissible")
      elseif not mode then
        return fail("ownership_mismatch", "unknown ownership mode")
      end
    end
  end
  local requests = {}
  for _, effect in ipairs(contract.effects) do
    local token = grant_map[effect]
    if not token then return fail("missing_grant", "effect has no host token") end
    local request = {
      principal = context.principal, resource = context.resource,
      object_id = context.object_id, generation = context.generation,
      operation = effect, range_start = context.range_start, range_end = context.range_end,
    }
    requests[#requests + 1] = { token = token, request = request }
  end
  local authorized, auth_error = M.authorize_batch(authority, requests, now)
  if not authorized then return nil, auth_error end

  local prepared, active_leases = {}, {}
  for i, value in ipairs(arguments) do prepared[i] = value end
  local ok, result = xpcall(function()
    for index, parameter in ipairs(contract.parameters) do
      if parameter.ownership == "borrow_shared" or parameter.ownership == "borrow_exclusive" then
        local mode = parameter.ownership == "borrow_shared" and "shared" or "exclusive"
        local lease, err = M.borrow(arguments[index], mode)
        if not lease then error(err, 0) end
        active_leases[#active_leases + 1] = lease
        prepared[index] = lease
      end
    end
    for index, parameter in ipairs(contract.parameters) do
      if parameter.ownership == "move" then
        local moved, err = M.move_owner(arguments[index])
        if not moved then error(err, 0) end
        prepared[index] = moved
      end
    end
    local value = contract.implementation(prepared)
    if not contract.validate_result(value) then error({ code = "result_mismatch" }, 0) end
    return value
  end, function(err) return err end)
  for i = #active_leases, 1, -1 do M.close_borrow(active_leases[i]) end
  if not ok then return nil, result end
  return result
end

return M
