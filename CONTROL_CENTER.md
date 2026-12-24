# SAM GitHub Control Center

Run the unified local application from the SAM repository root:

~~~sh
gh auth login
make sam-app
~~~

Then open http://127.0.0.1:4173. The full setup, capabilities and security boundary are documented in [control-center/README.md](control-center/README.md).

The Control Center is the single application surface for the configured repository fleet, pull requests, CI / Actions, issues, releases, queue automation, governance and system status. Authenticated GitHub calls stay on the local machine through GitHub CLI; no token is exposed to the browser.

Run the app checks with:

~~~sh
make test-control-center
~~~

The canonical architecture and policy ownership boundaries remain in [ARCHITECTURE.md](ARCHITECTURE.md).