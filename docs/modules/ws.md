# Testing

Only `/ws` is exposed to frontend.

For other REST methods, visit `http://localhost:7000/docs`.

If there are any issues with the server, add `--log-level trace` to `backend/dev-ws.sh`, and restart Docker Compose.

Run only ws tests (you can also enter backend and use backend .venv, does not matter in this case):
```sh
docker exec -it dus-ws-1 /bin/bash
source .venv-ws/bin/activate
# -s to prevent capturing stdout, so you can see print() in terminal output
clear && uv run --active pytest app/ws/test_ws.py -s
# to test specific function
clear && uv run --active pytest app/ws/test_ws.py -s -k auth_connect_fail
```

If you want Python IDE support (on host computer):
```sh
cd backend
uv venv --seed
uv pip install -r pyproject.toml
```

To validate:
- Check VScode bottom panel (Output) -> Select "Python Environments". It should show "Terminal activation sent: /home/garnet/pr/dus/backend/.venv/bin/python (succeeded)" or something similar.
- Orrr, Ctrl+Shift+P -> Python: Run Python Environment Tool (PET) in Terminal... -> Resolve Environment... -> Copy the absolute path of `backend/.venv/bin/python`. If you see any errors, file might be missing, or it might be owned by containers, which have different symlinks and paths.
- Also, you should see which Python environment is used in the bottom right corner of the screen when you are inside Python file in VSCode.

Then once environment is good, you need to set it to use it. It should already be setup for you in `.vscode/settings.json`, but all it really does is makes sure that "Python" extension uses "Python Environments" extension. This options is in preview, so it is not enabled automatically. By default, "Python" extension has very primitive environment finding system, only in `{workspaceRoot}/.venv` most of the times.