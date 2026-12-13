-module(resource_safety_tests).
-include_lib("eunit/include/eunit.hrl").

linear_move_invalidates_old_token_test() ->
    {ok, Owner} = resource_safety:new_owner(memory, 41, [read, write, move, release]),
    {ok, Moved} = resource_safety:move_owner(Owner),
    ?assertEqual({error, stale_owner}, resource_safety:read_owner(Owner)),
    ?assertEqual({ok, 41}, resource_safety:read_owner(Moved)).

shared_and_exclusive_borrow_conflicts_test() ->
    {ok, Owner} = resource_safety:new_owner(memory, 3, [read, write, move, release]),
    {ok, A} = resource_safety:borrow(Owner, shared),
    {ok, B} = resource_safety:borrow(Owner, shared),
    ?assertEqual({error, borrow_conflict}, resource_safety:move_owner(Owner)),
    ?assertEqual({error, borrow_conflict}, resource_safety:release_owner(Owner)),
    ok = resource_safety:close_borrow(A),
    ok = resource_safety:close_borrow(B),
    {ok, Exclusive} = resource_safety:borrow(Owner, exclusive),
    ?assertEqual({error, borrow_conflict}, resource_safety:read_owner(Owner)),
    ok = resource_safety:write_borrow(Exclusive, 9),
    ?assertEqual({ok, 9}, resource_safety:read_borrow(Exclusive)),
    ok = resource_safety:close_borrow(Exclusive),
    ?assertEqual({error, stale_lease}, resource_safety:read_borrow(Exclusive)).

declared_effect_without_grant_is_rejected_test() ->
    Authority = resource_safety:new_authority(),
    Registry0 = resource_safety:new_registry(),
    Impl = fun([Value]) -> Value + 1 end,
    {ok, Registry} = resource_safety:register_dynamic(Registry0, "math.increment",
        "v1(int)->int", [#{ownership => value, validate => fun erlang:is_integer/1}],
        [filesystem_read], fun is_integer/1, Impl),
    Context = #{principal => "sam", resource => "storage/log", object_id => "file-1",
                generation => 3, range_start => 0, range_end => 64},
    ?assertEqual({error, missing_grant},
        resource_safety:dispatch(Registry, Authority, "math.increment",
            "v1(int)->int", [4], #{}, Context, 10)).

capability_scope_and_quota_are_enforced_test() ->
    Authority0 = resource_safety:new_authority(),
    Request = #{principal => "sam", resource => "storage/log", object_id => "file-1",
                generation => 3, operation => filesystem_read,
                range_start => 0, range_end => 64},
    {ok, Token, Authority} = resource_safety:issue_capability(Authority0, Request, 100, 1),
    ?assertMatch({ok, _}, resource_safety:authorize_batch(Authority,
        [{Token, Request}], 10)),
    {ok, Authority1} = resource_safety:authorize_batch(Authority, [{Token, Request}], 10),
    ?assertEqual({error, expired_or_invalid_grant},
        resource_safety:authorize_batch(Authority1, [{Token, Request}], 10)),
    Wrong = Request#{generation => 4},
    ?assertEqual({error, capability_mismatch},
        resource_safety:authorize_batch(Authority, [{Token, Wrong}], 10)).
