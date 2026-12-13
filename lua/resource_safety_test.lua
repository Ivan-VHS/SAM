local safety = require("lua.resource_safety")

local function expect_error(operation, code)
  local result, err = operation()
  assert(result == nil, "expected operation to fail")
  assert(type(err) == "table" and err.code == code,
    "expected " .. code .. ", got " .. tostring(err and err.code))
end

local owner = assert(safety.new_owner("memory", 41, {"read", "write", "move", "release"}))
local shared_a = assert(safety.borrow(owner, "shared"))
local shared_b = assert(safety.borrow(owner, "shared"))
assert(safety.read_borrow(shared_a) == 41)
expect_error(function() return safety.move_owner(owner) end, "borrow_conflict")
assert(safety.close_borrow(shared_a))
assert(safety.close_borrow(shared_b))
local exclusive = assert(safety.borrow(owner, "exclusive"))
expect_error(function() return safety.read_owner(owner) end, "borrow_conflict")
assert(safety.write_borrow(exclusive, 42))
assert(safety.close_borrow(exclusive))
assert(safety.read_owner(owner) == 42)

local moved = assert(safety.move_owner(owner))
expect_error(function() return safety.read_owner(owner) end, "stale_owner")
assert(safety.read_owner(moved) == 42)
assert(safety.release_owner(moved))
expect_error(function() return safety.read_owner(moved) end, "stale_owner")

local authority = safety.new_authority()
local registry = safety.new_registry()
local token, err = safety.issue_capability(authority, {
  principal = "sam-host", resource = "storage/log", object_id = "file-1",
  generation = 3, operation = "filesystem.read", range_start = 0, range_end = 64,
}, 100, 1)
assert(token, err and err.message)

assert(safety.register_dynamic(registry, "storage.consume", "v1(move:Memory)->int", {
  {
    ownership = "move",
    validate = function(value) return type(value) == "table" and safety.read_owner(value) ~= nil end,
  }
}, {"filesystem.read"}, function(value) return type(value) == "number" end,
function(values) return safety.read_owner(values[1]) end))

local target = assert(safety.new_owner("memory", 77, {"read", "move", "release"}))
local context = {
  principal = "sam-host", resource = "storage/log", object_id = "file-1",
  generation = 3, range_start = 0, range_end = 64,
}
expect_error(function()
  return safety.dispatch(registry, authority, "storage.consume", "v1(move:Memory)->int",
    {target}, {}, context, 10)
end, "missing_grant")
assert(safety.read_owner(target) == 77, "missing grant must not consume owner")

local value = safety.dispatch(registry, authority, "storage.consume", "v1(move:Memory)->int",
  {target}, {["filesystem.read"] = token}, context, 10)
assert(value == 77)
expect_error(function() return safety.read_owner(target) end, "stale_owner")
print("SAM_LUA_RESOURCE_SAFETY:PASS")
