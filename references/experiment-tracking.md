# Offline experiment tracking

Default to offline logging on GPU workers:

```bash
export WANDB_MODE=offline
export WANDB_DIR=<shared-storage-directory>
```

After the job, connect to a networked development machine, enable the required proxy or network environment, inspect the run directory, and run `wandb sync <run-directory>`. Never expose or print the W&B API key.

Deploy W&B Local only when the user explicitly requires real-time viewing. Prefer the supported Docker image, persistent local storage, and a port in `20000-29999`; confirm before using `sudo`, starting Docker, or forwarding a port.

SwanLab's legacy offline board can hit SQLite/mmap errors on GPFS. Copy the board data to development-machine local storage before reading when that failure occurs, while preserving ownership and permissions.
