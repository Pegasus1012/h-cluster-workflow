---
name: h-cluster-workflow
description: Operate H Cluster development machines and offline GPU workers through SSH, rlaunch, and RJob. Use when Codex needs to edit or test code on an H Cluster CPU development machine, prepare offline dependencies or shared storage, launch interactive GPU debugging with rlaunch, submit reproducible training with rjob, monitor jobs and logs, diagnose scheduling or runtime failures, or sync offline experiment tracking data.
---

# H Cluster Workflow

Operate the H Cluster from a local Codex session while keeping account-specific hosts, groups, images, mounts, and project paths in a private local configuration.

## Load configuration

1. Read `H_CLUSTER_CONFIG` when set; otherwise use `~/.config/codex/h-cluster.json`.
2. Never print secrets or copy the private configuration into a repository.
3. Use `scripts/hcluster.py validate` before the first operation in a session.
4. Read [references/configuration.md](references/configuration.md) when creating or changing configuration.

## Choose the execution path

- Use the CPU development machine for code edits, Git inspection, lightweight tests, downloads, image preparation, and experiment synchronization.
- Use `rlaunch` for short interactive GPU debugging.
- Use `rjob` for reproducible, long-running, restartable, or distributed jobs.
- Route every GPU request through a development machine whose project matches the charged GPU group. Do not silently cross projects.
- Treat workers as offline. Prepare packages, model weights, datasets, caches, and images before launch.

Read [references/architecture.md](references/architecture.md) for storage and network constraints. Read [references/rlaunch.md](references/rlaunch.md) before interactive GPU work. Read [references/rjob.md](references/rjob.md) before submitting or managing RJob work.

## Prepare safely

1. Resolve the project profile and development host from the private configuration.
2. Connect with the configured SSH argv. Do not reconstruct or expose private hostnames.
3. Inspect the remote working tree with `git status --short --branch` before editing.
4. Preserve unrelated or uncommitted user changes.
5. Keep code, datasets, caches, logs, checkpoints, and offline metrics on mounted shared storage. Avoid the system disk and development-machine cloud disk for durable data.
6. Verify every referenced path, image, mount, resource group, and entrypoint before requesting GPUs.
7. For Python or model workloads, confirm that runtime dependencies can resolve without network access.

## Render commands

Use the helper to validate private profiles and render commands without executing them:

```bash
python3 scripts/hcluster.py validate
python3 scripts/hcluster.py ssh --host <host-profile>
python3 scripts/hcluster.py rlaunch --project <project-profile> -- command args...
python3 scripts/hcluster.py rjob --project <project-profile> --name <job-name> -- command args...
```

Treat rendered output as a preview. Inspect it before execution. Prefer passing an executable script on shared storage for complex commands instead of embedding shell pipelines.

## Approval boundaries

Proceed with read-only SSH inspection after normal host authentication is available. Ask for confirmation before:

- submitting any RJob;
- launching more than one GPU with `rlaunch`;
- enabling SSHD, privileged mode, idle-task restart, host NVMe, fixed-node tags, or cross-namespace execution;
- starting a service or opening a forwarded port;
- installing or upgrading cluster tooling;
- stopping a job, force-stopping a job, deleting a job, overwriting checkpoints, or removing shared-storage data.

Never use `rjob delete` merely to avoid a name collision. Generate a unique lowercase name with digits and hyphens, inspect existing jobs, and change the name. Never use `--force`, `--force-all`, or destructive cleanup without explicit confirmation.

## Monitor and diagnose

For RJob, inspect in this order:

1. `rjob list --name <showname> --namespace <namespace>`
2. `rjob get --name <showname> --namespace <namespace>`
3. `rjob logs job <metadata-name> -n 100 --namespace <namespace>`
4. `rjob events <metadata-name> --namespace <namespace>`
5. Increase log tail, inspect a replica, download logs, or enter an SSH-enabled worker only when needed.

Poll conservatively. Report the metadata name, show name, namespace, state, development host profile, image profile, command, log location, and output/checkpoint location. Distinguish scheduling, image-pull, mount, OOM, distributed-communication, application, and preemption failures.

## Track experiments offline

Default to W&B offline mode on GPU workers and write its run directory to shared storage. Sync from a networked development machine only after the run or when explicitly requested. Do not deploy W&B Local by default. Read [references/experiment-tracking.md](references/experiment-tracking.md) for the exceptional real-time workflow.

## Finish work

Verify outputs and checkpoints before declaring success. Summarize code changes, commands run, resource request, job identity, final state, relevant logs, and remaining follow-up. Never claim a submission or run occurred when only a command was rendered.
