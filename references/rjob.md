# RJob workflow

Use RJob for stable, reproducible, long-running, or distributed work.

## Submit

- Require an explicit image and a lowercase show name containing only letters, digits, and hyphens.
- Use `-P` for replicas. `--gpu` is the GPU count per replica.
- Add `DISTRIBUTED_JOB=true` when replicas exceed one or the training launcher requires injected distributed variables.
- Consider Gang scheduling for multi-replica work.
- Use platform-provided `NODE_RANK`, `NODE_COUNT`, `MASTER_ADDR`, `PROC_PER_NODE`, and `JOB_ID` instead of inventing topology.
- Do not override platform RDMA environment variables.
- For distributed jobs using fewer than eight GPUs per node, verify whether the workload should set `NCCL_IB_DISABLE=1`.
- Add RDMA custom resources only when the workload and quota support them.
- Enable SSHD only for explicit interactive diagnosis.
- Prefer an executable entrypoint script on shared storage and `bash -exc <script>`.

Normal tasks are protected and non-preemptible. Idle tasks may be evicted; use them only when the user accepts interruption and the program handles `SIGTERM` and checkpoints safely.

## Inspect

```bash
rjob list --name <showname> --namespace <namespace>
rjob get --name <showname> --namespace <namespace>
rjob logs job <metadata-name> -n 100 --namespace <namespace>
rjob logs replica <replica-name> -n 100 --namespace <namespace>
rjob events <metadata-name> --namespace <namespace>
rjob events <replica-name> --replica --namespace <namespace>
```

Use `rjob download-logs` when complete multi-replica logs are necessary.

## Stop and delete

`rjob stop` requests termination. `--force` may lose checkpoints. `rjob delete` permanently removes job metadata and related resources. Confirm the exact metadata name, show name, namespace, state, and checkpoint status before either action. Never add `--force-all` automatically.
