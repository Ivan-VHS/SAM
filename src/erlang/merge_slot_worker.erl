-module(merge_slot_worker).
-behaviour(gen_server).

-export([start_link/1, init/1, handle_call/3, handle_cast/2, handle_info/2]).

start_link(Repo) ->
    gen_server:start_link(?MODULE, #{repo => Repo, status => ready}, []).

init(State) -> {ok, State}.
handle_call(_Req, _From, State) -> {reply, ok, State}.
handle_cast(_Msg, State) -> {noreply, State}.
handle_info(_Info, State) -> {noreply, State}.
