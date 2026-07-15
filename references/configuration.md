# Private configuration

Keep personal configuration outside the skill repository. Use `~/.config/codex/h-cluster.json` or set `H_CLUSTER_CONFIG` to another absolute path. Start from `config.example.json` and replace every angle-bracket value with a value from the target environment.

Required mappings:

- `hosts.<name>.ssh_argv`: argument array used to connect without shell parsing.
- `hosts.<name>.project`: project owning the development machine.
- `groups.<name>.charged_group`: GPU quota group passed to the scheduler.
- `groups.<name>.namespace`: namespace for RJob commands; use an empty string only when the current context is verified.
- `groups.<name>.private_machine`: normally `group`.
- `mounts.<name>.source` and `target`: exact storage mapping.
- `images.<name>.uri`: immutable or intentional image tag.
- `projects.<name>`: host, group, image, workdir, mounts, defaults, and optional W&B directory.

Do not store passwords, private keys, access keys, API keys, cookies, `.netrc` contents, or registry credentials. Restrict permissions with `chmod 600`.

Validate after every edit:

```bash
python3 scripts/hcluster.py validate
```

The validator rejects project/host mismatches, missing profiles, invalid mounts, invalid job defaults, and non-SSH connection arrays. It does not contact the cluster.
