# rlaunch workflow

Use `rlaunch` for short interactive GPU debugging.

1. Select a project profile and its matching development host.
2. Verify the image, mounts, requested GPU/CPU/memory, and work directory.
3. Render a command with `scripts/hcluster.py rlaunch`.
4. Inspect the preview. Ask before requesting more than one GPU or enabling exceptional capabilities.
5. Launch from the selected development machine and run targeted checks.
6. Save useful changes and outputs to shared storage before leaving the worker.

Default flags generated from configuration include GPU, memory in MiB, CPU, charged group, private machine, image, `IfNotPresent`, NVIDIA capabilities, NVIDIA visibility, and all configured mounts.

Do not use an interactive worker for unattended long training. Convert a successful debug command into an RJob entrypoint on shared storage.
