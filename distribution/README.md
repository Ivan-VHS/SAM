# SAM Suite distribution source

This directory packages SAM together with the existing MEMENTO PWA and the
available Ynifed integration contracts.

## Build locally

From the SAM repository root, with Node.js 22+ and a local Reaper checkout:

~~~sh
node --test ../Reaper/applications/memento/tests/*.test.mjs
python -m unittest discover -s ../Reaper/tests -p 'test_memento_policy.py' -v
python distribution/build_suite.py --sam-dir . --reaper-dir ../Reaper --output dist
~~~

If a separately accessible Ynifed checkout is available, include it:

~~~sh
python distribution/build_suite.py --sam-dir . --reaper-dir ../Reaper --ynifed-dir ../Ynifed --output dist
~~~

Without that checkout, the bundle contains only the Reaper-owned contracts.
It does not fabricate or claim to include the independent Ynifed engine.

## Consumer workflow

See templates/consumer-workflow.yml. It downloads a build artifact by invoking
the reusable workflow under .github/workflows/reusable-suite-bundle.yml.

The package keeps SAM credentials out of the ZIP. Live fleet actions still
require a user's separately authenticated GitHub CLI and explicit confirmation.
