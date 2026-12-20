# Local development

This checkout is the isolated localhost workspace. Its Git repository has no remote configured. The installed desktop app and its journal remain separate.

Run the launcher from this directory in PowerShell.

```powershell
.\scripts\start-local-dev.ps1 -Open
```

Open [the development site](http://127.0.0.1:5173/). Frontend changes refresh through Vite and Python changes reload the backend on port 8767. The backend also serves the last compiled frontend at port 8767 when a build exists.

Use Ctrl+C in the launcher terminal or run the following from a second terminal.

```powershell
.\scripts\stop-local-dev.ps1
```

The launcher always uses `%LOCALAPPDATA%\OblivionAtlasSandbox` for writable data. Its initial contents were copied from the development data, with a consistent SQLite backup. Changes made here stay in the sandbox. Logs are in `.local`. Do not copy personal data or game assets into Git.

The checkout needs Python 3.12 and Node 22.12 or newer. If Node is outside PATH, pass `-Node 'C:\path\to\node.exe'`. The copied virtual environment and Node dependencies are ready for this machine.

To verify changes, run the Python tests with `PYTHONPATH` set to `backend`, then run the frontend tests and build from `frontend`. Use the sandbox for write tests. Production packaging and GitHub publication are separate actions.
