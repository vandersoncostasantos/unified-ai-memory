# Installing unified-ai-memory as a systemd service

## Installation

Adjust `WorkingDirectory` and `ExecStart` in `unified-ai-memory.service` if you cloned the repository outside `~/unified-ai-memory`.

```bash
# 1. Copy service file to systemd user directory
mkdir -p ~/.config/systemd/user
cp ~/unified-ai-memory/systemd/unified-ai-memory.service ~/.config/systemd/user/

# 2. Reload systemd daemon
systemctl --user daemon-reload

# 3. Enable service to start on boot
systemctl --user enable unified-ai-memory

# 4. Start the service
systemctl --user start unified-ai-memory

# 5. Enable linger (keep service running after logout)
loginctl enable-linger $USER
```

## Management

```bash
# Check status
systemctl --user status unified-ai-memory

# View logs
journalctl --user -u unified-ai-memory -f

# Restart service
systemctl --user restart unified-ai-memory

# Stop service
systemctl --user stop unified-ai-memory

# Disable service
systemctl --user disable unified-ai-memory
```

## Troubleshooting

If the service fails to start:

1. Check logs: `journalctl --user -u unified-ai-memory -n 50`
2. Verify Qdrant is running: `curl http://localhost:6333/collections`
3. Test manually: `cd ~/unified-ai-memory && source .venv/bin/activate && python -m src.main`
4. Check permissions on state directory: `ls -la ~/.local/state/unified-ai-memory/`
