import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ecosystem_foundation import PlaybackSession, PlaybackState, analyze_project, consolidation_plan, decode_pcm_wave, encode_pcm16_wave, improve_files, load_profile, probe_media, record_event, resample_linear, MediaBackendRegistry
PROFILE={"schema":"ecosystem-foundation.profile.v1","repository":{"name":"Fixture"},"subsystems":[{"id":"media_io","domain":"media-io"},{"id":"codec","domain":"codec-runtime"}],"observability":{"enabled":False,"mode":"local"}}
class FoundationTests(unittest.TestCase):
 def test_wav_round_trip(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"tone.wav"; encode_pcm16_wave([0.0,0.5,-0.5],p,48000); self.assertEqual(probe_media(p).format,"wav"); self.assertEqual(decode_pcm_wave(p)["frames"],3)
 def test_bad_wav_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"bad.wav"; p.write_bytes(b"RIFF\\x04\\x00\\x00\\x00WAVE")
   with self.assertRaises(Exception): probe_media(p)
 def test_bounded_transport(self):
  s=PlaybackSession(queue_limit=1); s.open(48000,2); s.enqueue(bytes(4))
  with self.assertRaises(Exception): s.enqueue(bytes(4))
  s.play(); self.assertEqual(s.state,PlaybackState.PLAYING); self.assertTrue(s.drain_one()); s.pause(); s.stop()
 def test_codec_availability_is_honest(self):
  with self.assertRaises(Exception): MediaBackendRegistry().require("h264","decode")
 def test_project_scan_and_consolidation(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t); (root/"main.py").write_text("pass\\n",encoding="utf-8"); self.assertEqual(analyze_project(root,PROFILE)["inventory"]["languages"]["Python"],1)
  self.assertTrue(consolidation_plan(PROFILE)["proposals"][0]["requires_review"])
 def test_improver_creates_backup(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t); (root/"settings.json").write_text('{"x":1}',encoding="utf-8"); out=improve_files(root,apply=True); self.assertTrue((root/out["changes"][0]["backup"]).is_file())
 def test_event_ledger_disabled(self):
  with tempfile.TemporaryDirectory() as t: self.assertFalse(record_event(PROFILE,Path(t),"build",{"ok":True}))
 def test_profile_validation(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"profile.json"; p.write_text(json.dumps(PROFILE),encoding="utf-8"); self.assertEqual(load_profile(p)["repository"]["name"],"Fixture")
if __name__=="__main__": unittest.main()
