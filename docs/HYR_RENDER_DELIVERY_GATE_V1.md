# HopeYouRise render delivery gate v1

SAM owns guarded merge/release delivery and binds every verification receipt to one exact source revision. A render feature is not releasable because its schema or C API exists: the receipt must include repository CMake/CTest, focused sanitizer/static-analysis results, Reaper policy conformance, artifact SHA-256 values and backend evidence where a hardware feature is advertised.

A hardware backend release additionally requires OPlague's exact adapter/driver/compiler qualification, device-loss/recovery evidence and an explicit statement of the tested target. The receipt keeps test states distinct: passed, failed, pending and not-run. Missing evidence cannot be interpreted as success.

A receipt with a stale reviewed source revision is invalid for the current branch head. SAM's merge/release actuator remains the only owner of final merge execution; this document does not enable auto-merge or approve the current task.
