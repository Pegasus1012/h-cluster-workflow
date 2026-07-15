# H Cluster architecture

- CPU development machines are networked workspaces for code, lightweight debugging, downloads, image preparation, and synchronization. They do not provide GPUs.
- `rlaunch` starts an interactive worker Pod and may inherit the development environment when no image is supplied. Prefer an explicit image for repeatability.
- RJob is the stable job abstraction for single-node and distributed training. It requires an image.
- GPU workers are treated as offline. Prepare dependencies, weights, datasets, and caches in advance.
- Route submissions through a development machine belonging to the project that owns the requested GPU group.
- Shared GPFS storage is the normal location for code, environments, logs, checkpoints, and modest datasets.
- Use object storage for very large datasets when the project supports it.
- Avoid durable data on the development-machine system disk or cloud disk.
- Avoid service ports `0-1000` and `30000-32768`; prefer `20000-29999` when a service is explicitly required.

When storage names or mount targets differ, use the exact private configuration rather than guessing from a similar project.
