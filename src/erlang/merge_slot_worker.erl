-module(merge_slot_worker).
-behaviour(gen_server).

-export([start_link/1, evaluate/1, init/1, handle_call/3, handle_cast/2, handle_info/2]).

start_link(Repo) ->
    gen_server:start_link(?MODULE, #{repo => Repo, status => ready}, []).

evaluate(Pr) ->
    IsOpen = maps:get(state, Pr, closed) =:= open,
    IsDraft = maps:get(draft, Pr, true),
    ChecksPresent = maps:get(checks_present, Pr, false),
    CiGreen = maps:get(ci_green, Pr, false),
    Approvals = maps:get(approvals, Pr, 0),
    Required = max(1, maps:get(required_approvals, Pr, 1)),
    ThreadsResolved = maps:get(threads_resolved, Pr, false),
    AutoMergeIntent = maps:get(auto_merge_intent, Pr, false),
    BlockingLabel = maps:get(blocking_label, Pr, false),
    TitleValid = maps:get(conventional_title, Pr, false),
    case {IsOpen, IsDraft, ChecksPresent, CiGreen, Approvals >= Required,
          ThreadsResolved, AutoMergeIntent, BlockingLabel, TitleValid} of
        {true, false, true, true, true, true, true, false, true} ->
            {ok, eligible};
        {false, _, _, _, _, _, _, _, _} -> {error, not_open};
        {_, true, _, _, _, _, _, _, _} -> {error, draft};
        {_, _, false, _, _, _, _, _, _} -> {error, missing_checks};
        {_, _, _, false, _, _, _, _, _} -> {error, checks_not_green};
        {_, _, _, _, false, _, _, _, _} -> {error, approval_required};
        {_, _, _, _, _, false, _, _, _} -> {error, threads_unresolved};
        {_, _, _, _, _, _, false, _, _} -> {error, missing_intent};
        {_, _, _, _, _, _, _, true, _} -> {error, blocking_label};
        _ -> {error, invalid_title}
    end.

init(State) -> {ok, State}.

handle_call({evaluate, Pr}, _From, State) ->
    {reply, evaluate(Pr), State};
handle_call(_Request, _From, State) ->
    {reply, {error, unsupported_request}, State}.

handle_cast(_Message, State) -> {noreply, State}.
handle_info(_Info, State) -> {noreply, State}.
