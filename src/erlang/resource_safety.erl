-module(resource_safety).

-export([
    new_owner/3, read_owner/1, write_owner/2, move_owner/1, release_owner/1,
    borrow/2, read_borrow/1, write_borrow/2, close_borrow/1,
    new_authority/0, issue_capability/4, authorize_batch/3,
    new_registry/0, register_dynamic/7, dispatch/8
]).

-define(TABLE, sam_linear_resource_handles).

ensure_table() ->
    case ets:whereis(?TABLE) of
        undefined ->
            try ets:new(?TABLE, [named_table, public, set, {read_concurrency, true},
                                  {write_concurrency, true}]) of
                _ -> ok
            catch error:badarg -> ok
            end;
        _ -> ok
    end.

new_owner(Kind, Value, Rights) when is_atom(Kind), is_list(Rights), Rights =/= [] ->
    ensure_table(),
    Token = make_ref(),
    State = #{kind => Kind, value => Value, rights => lists:usort(Rights),
              leases => #{}, active => true},
    true = ets:insert(?TABLE, {Token, State}),
    {ok, #{safety_type => resource_owner, token => Token, kind => Kind}};
new_owner(_, _, _) ->
    {error, invalid_owner_contract}.

lookup_owner(#{safety_type := resource_owner, token := Token, kind := Kind}) ->
    ensure_table(),
    case ets:lookup(?TABLE, Token) of
        [{Token, #{active := true, kind := Kind} = State}] -> {ok, Token, State};
        _ -> {error, stale_owner}
    end;
lookup_owner(_) ->
    {error, invalid_owner}.

read_owner(Owner) ->
    case lookup_owner(Owner) of
        {ok, _Token, State} ->
            Leases = maps:get(leases, State),
            case lists:member(exclusive, maps:values(Leases)) of
                true -> {error, borrow_conflict};
                false ->
                    case lists:member(read, maps:get(rights, State)) of
                        true -> {ok, maps:get(value, State)};
                        false -> {error, permission_denied}
                    end
            end;
        Error -> Error
    end.

write_owner(Owner, Value) ->
    case lookup_owner(Owner) of
        {ok, Token, State} ->
            case {lists:member(write, maps:get(rights, State)), map_size(maps:get(leases, State))} of
                {false, _} -> {error, permission_denied};
                {true, Count} when Count > 0 -> {error, borrow_conflict};
                {true, _} ->
                    true = ets:insert(?TABLE, {Token, State#{value => Value}}),
                    ok
            end;
        Error -> Error
    end.

move_owner(Owner) ->
    case lookup_owner(Owner) of
        {ok, OldToken, State} ->
            case {lists:member(move, maps:get(rights, State)), map_size(maps:get(leases, State))} of
                {false, _} -> {error, permission_denied};
                {true, Count} when Count > 0 -> {error, borrow_conflict};
                {true, _} ->
                    NewToken = make_ref(),
                    true = ets:delete(?TABLE, OldToken),
                    true = ets:insert(?TABLE, {NewToken, State}),
                    {ok, Owner#{token => NewToken}}
            end;
        Error -> Error
    end.

release_owner(Owner) ->
    case lookup_owner(Owner) of
        {ok, Token, State} ->
            case {lists:member(release, maps:get(rights, State)), map_size(maps:get(leases, State))} of
                {false, _} -> {error, permission_denied};
                {true, Count} when Count > 0 -> {error, borrow_conflict};
                {true, _} -> true = ets:delete(?TABLE, Token), ok
            end;
        Error -> Error
    end.

borrow(Owner, Mode) when Mode =:= shared; Mode =:= exclusive ->
    case lookup_owner(Owner) of
        {ok, Token, State} ->
            Leases = maps:get(leases, State),
            RightsOk = case Mode of
                shared -> lists:member(read, maps:get(rights, State));
                exclusive -> lists:member(write, maps:get(rights, State))
            end,
            Conflict = case Mode of
                exclusive -> map_size(Leases) > 0;
                shared -> lists:member(exclusive, maps:values(Leases))
            end,
            case {RightsOk, Conflict} of
                {false, _} -> {error, permission_denied};
                {true, true} -> {error, borrow_conflict};
                {true, false} ->
                    LeaseId = make_ref(),
                    true = ets:insert(?TABLE, {Token, State#{leases => maps:put(LeaseId, Mode, Leases)}}),
                    {ok, #{safety_type => resource_borrow, owner_token => Token,
                           lease_id => LeaseId, mode => Mode}}
            end;
        Error -> Error
    end;
borrow(_, _) ->
    {error, invalid_borrow_mode}.

lookup_borrow(#{safety_type := resource_borrow, owner_token := Token,
                lease_id := LeaseId, mode := Mode}) ->
    case ets:lookup(?TABLE, Token) of
        [{Token, #{active := true, leases := Leases} = State}] ->
            case maps:get(LeaseId, Leases, undefined) of
                Mode -> {ok, Token, LeaseId, Mode, State};
                _ -> {error, stale_lease}
            end;
        _ -> {error, stale_lease}
    end;
lookup_borrow(_) -> {error, stale_lease}.

read_borrow(Lease) ->
    case lookup_borrow(Lease) of
        {ok, _Token, _LeaseId, _Mode, State} -> {ok, maps:get(value, State)};
        Error -> Error
    end.

write_borrow(#{mode := exclusive} = Lease, Value) ->
    case lookup_borrow(Lease) of
        {ok, Token, _LeaseId, exclusive, State} ->
            true = ets:insert(?TABLE, {Token, State#{value => Value}}),
            ok;
        Error -> Error
    end;
write_borrow(_, _) -> {error, permission_denied}.

close_borrow(Lease) ->
    case lookup_borrow(Lease) of
        {ok, Token, LeaseId, _Mode, State} ->
            Leases = maps:remove(LeaseId, maps:get(leases, State)),
            true = ets:insert(?TABLE, {Token, State#{leases => Leases}}),
            ok;
        Error -> Error
    end.

new_authority() -> #{next_id => 1, grants => #{}}.

issue_capability(Authority, Request, ExpiresAt, Quota)
    when is_map(Authority), is_map(Request), is_integer(ExpiresAt),
         ExpiresAt > 0, is_integer(Quota), Quota > 0 ->
    Token = make_ref(),
    Grants = maps:get(grants, Authority),
    Grant = #{request => Request, expires_at => ExpiresAt, remaining => Quota},
    {ok, Token, Authority#{grants => maps:put(Token, Grant, Grants)}}.

authorize_batch(Authority, Requests, Now) when is_map(Authority), is_list(Requests), is_integer(Now) ->
    Grants = maps:get(grants, Authority),
    Tokens = [Token || {Token, _Request} <- Requests],
    case length(Tokens) =:= length(lists:usort(Tokens)) of
        false -> {error, duplicate_grant};
        true ->
            case validate_grants(Grants, Requests, Now) of
                ok ->
                    Updated = lists:foldl(fun({Token, _}, Acc) ->
                        Grant = maps:get(Token, Acc),
                        maps:put(Token, Grant#{remaining => maps:get(remaining, Grant) - 1}, Acc)
                    end, Grants, Requests),
                    {ok, Authority#{grants => Updated}};
                Error -> Error
            end
    end.

validate_grants(_Grants, [], _Now) -> ok;
validate_grants(Grants, [{Token, Request} | Rest], Now) ->
    case maps:get(Token, Grants, undefined) of
        undefined -> {error, missing_grant};
        Grant ->
            Actual = maps:get(request, Grant),
            Checks = [
                maps:get(expires_at, Grant) > Now,
                maps:get(principal, Actual) =:= maps:get(principal, Request),
                maps:get(resource, Actual) =:= maps:get(resource, Request),
                maps:get(object_id, Actual) =:= maps:get(object_id, Request),
                maps:get(generation, Actual) =:= maps:get(generation, Request),
                maps:get(operation, Actual) =:= maps:get(operation, Request),
                maps:get(range_start, Request) >= maps:get(range_start, Actual),
                maps:get(range_end, Request) =< maps:get(range_end, Actual),
                maps:get(range_end, Request) > maps:get(range_start, Request),
                maps:get(remaining, Grant) > 0
            ],
            case Checks of
                [false | _] -> {error, expired_or_invalid_grant};
                [true, true, true, true, true, true, true, true, true, true] ->
                    validate_grants(Grants, Rest, Now);
                _ -> {error, capability_mismatch}
            end
    end.

new_registry() -> #{}.

register_dynamic(Registry, Name, Signature, Parameters, Effects, ValidateResult, Implementation)
    when is_map(Registry), is_list(Parameters), is_list(Effects),
         is_function(ValidateResult, 1), is_function(Implementation, 1) ->
    case maps:is_key(Name, Registry) of
        true -> {error, duplicate_dynamic_symbol};
        false ->
            Contract = #{signature => Signature, parameters => Parameters,
                         effects => Effects, validate_result => ValidateResult,
                         implementation => Implementation},
            {ok, maps:put(Name, Contract, Registry)}
    end.

dispatch(Registry, Authority, Name, Signature, Arguments, GrantMap, Context, Now)
    when is_map(Registry), is_map(Authority), is_list(Arguments), is_map(GrantMap), is_map(Context) ->
    case maps:get(Name, Registry, undefined) of
        undefined -> {error, unknown_dynamic_symbol};
        Contract ->
            case {maps:get(signature, Contract) =:= Signature,
                  length(maps:get(parameters, Contract)) =:= length(Arguments)} of
                {false, _} -> {error, signature_mismatch};
                {_, false} -> {error, arity_mismatch};
                _ ->
                    case validate_dynamic_arguments(maps:get(parameters, Contract), Arguments) of
                        ok ->
                            Effects = maps:get(effects, Contract),
                            Requests = [{maps:get(Effect, GrantMap, undefined),
                                         Context#{operation => Effect}} || Effect <- Effects],
                            case lists:any(fun({Token, _}) -> Token =:= undefined end, Requests) of
                                true -> {error, missing_grant};
                                false ->
                                    case authorize_batch(Authority, Requests, Now) of
                                        {error, _} = Error -> Error;
                                        {ok, Authority1} ->
                                            invoke_dynamic(Contract, Arguments, maps:get(validate_result, Contract),
                                                maps:get(implementation, Contract), Authority1)
                                    end
                            end;
                        Error -> Error
                    end
            end
    end.

validate_dynamic_arguments(Parameters, Arguments) ->
    Linear = [Arg || {#{ownership := Mode}, Arg} <- lists:zip(Parameters, Arguments), Mode =/= value],
    case length(Linear) > 1 of
        true -> {error, linear_arity};
        false ->
            Checks = lists:zip(Parameters, Arguments),
            case lists:all(fun({Parameter, Value}) ->
                Validate = maps:get(validate, Parameter),
                is_function(Validate, 1) andalso Validate(Value)
            end, Checks) of
                true -> ok;
                false -> {error, dynamic_argument_mismatch}
            end
    end.

invoke_dynamic(Contract, Arguments, ValidateResult, Implementation, Authority) ->
    Parameters = maps:get(parameters, Contract),
    case prepare_dynamic(Parameters, Arguments, []) of
        {error, _} = Error -> Error;
        {ok, Prepared, Leases} ->
            try Implementation(Prepared) of
                Result ->
                    case ValidateResult(Result) of
                        true -> {ok, Result, Authority};
                        false -> {error, dynamic_result_mismatch}
                    end
            after
                lists:foreach(fun close_borrow/1, lists:reverse(Leases))
            end
    end.

prepare_dynamic([], [], Prepared) -> {ok, lists:reverse(Prepared), []};
prepare_dynamic([Parameter | Parameters], [Value | Values], Prepared) ->
    Mode = maps:get(ownership, Parameter),
    case Mode of
        value -> prepare_dynamic(Parameters, Values, [Value | Prepared]);
        move ->
            case move_owner(Value) of
                {ok, Moved} -> prepare_dynamic(Parameters, Values, [Moved | Prepared]);
                Error -> Error
            end;
        shared -> prepare_borrow(Parameters, Values, Prepared, Value, shared);
        exclusive -> prepare_borrow(Parameters, Values, Prepared, Value, exclusive);
        _ -> {error, invalid_ownership_mode}
    end.

prepare_borrow(Parameters, Values, Prepared, Owner, Mode) ->
    case borrow(Owner, Mode) of
        {ok, Lease} ->
            case prepare_dynamic(Parameters, Values, [Lease | Prepared]) of
                {ok, More, Leases} -> {ok, More, [Lease | Leases]};
                Error -> close_borrow(Lease), Error
            end;
        Error -> Error
    end.
