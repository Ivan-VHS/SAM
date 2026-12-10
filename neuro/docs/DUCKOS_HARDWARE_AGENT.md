# DuckOS Hardware Agent

The agent implementation lives in the **DAK** repository at
\`agent/duckos_hardware_agent.py\`. SAM consumes its contracts and does not
duplicate the host-side Windows device-control implementation.

## Inventory and driver package operations

Run from the DAK repository root:

~~~sh
python -m agent.duckos_hardware_agent snapshot --output hardware-snapshot.json
~~~

Windows Driver Store export and selected Windows Update driver operations:

~~~powershell
python -m agent.duckos_hardware_agent export-drivers --output D:\DuckOSDriverBackup
python -m agent.duckos_hardware_agent scan-driver-updates --output driver-offers.json
python -m agent.duckos_hardware_agent install-driver-update --update-id <GUID> --backup-dir D:\DuckOSDriverBackup
~~~

The update path requires one exact offered update GUID, an operator confirmation,
a complete Driver Store export to an empty folder and a Windows System Restore
checkpoint before the Windows Update Agent downloads and installs the selected
offer. It never accepts an EULA automatically.

## PnP device lifecycle

The DAK agent also provides explicit Windows device actions:

~~~powershell
python -m agent.duckos_hardware_agent device-state enable "<INSTANCE_ID>" --confirm "ENABLE <INSTANCE_ID>"
python -m agent.duckos_hardware_agent device-state disable "<INSTANCE_ID>" --confirm "DISABLE <INSTANCE_ID>"
python -m agent.duckos_hardware_agent device-state restart "<INSTANCE_ID>" --confirm "RESTART <INSTANCE_ID>"
python -m agent.duckos_hardware_agent device-state remove "<INSTANCE_ID>" --confirm "REMOVE <INSTANCE_ID>"
~~~

The command checks the exact present PnP instance and an elevated administrator
token before invoking PnPUtil with a fixed argument vector and shell disabled.
The post-operation state is queried again and appended to a local journal.
Enable/disable actions attempt the inverse action when postcondition verification
fails. Restart and device-instance removal do not promise generic rollback.
Removing a PnP instance does not delete its Driver Store package.

## SAM integration boundary

SAM may validate the caller's intent, operation class, target identity,
authorization evidence and audit receipt. It must not run PnPUtil, invoke an
elevation prompt from a neural task, invent approval, or treat a model proposal
as operator confirmation. A SAM neural policy fixture remains an evidence and
admission contract; an approved host operation is delegated to the DAK/OPlague
managed operation boundary.

These are host-Windows capabilities. They are not a Duck kernel driver loader,
a DABI64 kernel transport, firmware management or a claim that device operations
work on Linux/macOS. Windows VM qualification remains a separate release gate.
