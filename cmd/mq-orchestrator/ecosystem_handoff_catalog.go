package main

import "time"

// DefaultEcosystemHandoffPolicies is the capability catalogue for project
// specialists. The host must provide an adapter for each selected target;
// no network transport or private-data grant is implied by this catalogue.
func DefaultEcosystemHandoffPolicies() []ProjectHandoffPolicy {
	const (
		inputBudget  = int64(128 << 20)
		outputBudget = int64(64 << 20)
		memoryBudget = int64(128 << 20)
		taskDuration = 5 * time.Minute
	)
	policy := func(source, target, capability string, tasks, modalities []string) ProjectHandoffPolicy {
		return ProjectHandoffPolicy{
			SourceProject: source, TargetProject: target, Capability: capability,
			Tasks: append([]string(nil), tasks...),
			Modalities: append([]string(nil), modalities...),
			MaximumInputBytes: inputBudget, MaximumOutputBytes: outputBudget,
			MaximumMemoryBytes: memoryBudget, MaximumDuration: taskDuration,
			AllowPrivate: false,
		}
	}
	return []ProjectHandoffPolicy{
		policy("sam", "dak", "os.hardware.inspect",
			[]string{"inventory_devices", "explain_system_diagnostics"},
			[]string{"text", "document"}),
		policy("reaper", "dak", "os.hardware.inspect",
			[]string{"inspect_compatibility_evidence"},
			[]string{"text", "document", "code"}),
		policy("sam", "reaper", "code.review",
			[]string{"review_patch", "plan_repository_change"},
			[]string{"text", "code", "document"}),
		policy("sam", "pytyliki", "numeric.verify",
			[]string{"validate_tensor_output", "run_numeric_regression"},
			[]string{"tensor", "document"}),
		policy("kaskad", "pytyliki", "numeric.verify",
			[]string{"check_computational_conjecture"},
			[]string{"tensor", "document"}),
		policy("sam", "ventusample", "music.analysis",
			[]string{"analyze_audio", "propose_arrangement", "verify_audio_render"},
			[]string{"audio", "document", "text"}),
		policy("dind", "ventusample", "music.generation",
			[]string{"generate_score", "render_sound_design", "mix_final_audio"},
			[]string{"audio", "document", "text"}),
		policy("sam", "dind", "video.previsualize",
			[]string{"create_storyboard", "qualify_video_model", "inspect_temporal_quality"},
			[]string{"video", "image", "document", "text"}),
		policy("ventusample", "dind", "video.audio_conform",
			[]string{"conform_audio_stems", "verify_audio_sync"},
			[]string{"audio", "video", "document"}),
		policy("sam", "oplague", "device.risk-triage",
			[]string{"triage_device_evidence", "explain_driver_risk"},
			[]string{"document", "text"}),
		policy("sam", "kaskad", "math.research",
			[]string{"map_claim_dependencies", "suggest_counterexample"},
			[]string{"document", "text", "tensor"}),
		policy("sam", "kungen", "knowledge.retrieve",
			[]string{"retrieve_project_evidence", "synthesize_cited_brief"},
			[]string{"document", "text"}),
		policy("sam", "potreby", "game.opponent-policy",
			[]string{"calibrate_opponent_policy", "analyze_match_replay"},
			[]string{"document", "text", "tensor"}),
	}
}
