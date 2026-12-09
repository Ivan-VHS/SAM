-module(merge_slot_worker_tests).
-include_lib("eunit/include/eunit.hrl").

eligible_pr() ->
    #{state => open, draft => false, checks_present => true, ci_green => true,
      approvals => 1, required_approvals => 1, threads_resolved => true,
      auto_merge_intent => true, blocking_label => false, conventional_title => true}.

queue_gate_accepts_complete_evidence_test() ->
    ?assertEqual({ok, eligible}, merge_slot_worker:evaluate(eligible_pr())).

queue_gate_fails_closed_test() ->
    ?assertEqual({error, checks_not_green},
        merge_slot_worker:evaluate((eligible_pr())#{ci_green => false})),
    ?assertEqual({error, approval_required},
        merge_slot_worker:evaluate((eligible_pr())#{approvals => 0})),
    ?assertEqual({error, blocking_label},
        merge_slot_worker:evaluate((eligible_pr())#{blocking_label => true})),
    ?assertEqual({error, draft},
        merge_slot_worker:evaluate((eligible_pr())#{draft => true})).
