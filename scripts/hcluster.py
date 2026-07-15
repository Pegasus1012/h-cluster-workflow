#!/usr/bin/env python3
"""Validate private H Cluster profiles and render commands without executing them."""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import sys
from pathlib import Path
from typing import Any


DEFAULT_CONFIG = Path("~/.config/codex/h-cluster.json").expanduser()
JOB_NAME = re.compile(r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$")


def config_path(value: str | None) -> Path:
    raw = value or os.environ.get("H_CLUSTER_CONFIG")
    return Path(raw).expanduser() if raw else DEFAULT_CONFIG


def load(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def table(cfg: dict[str, Any], name: str) -> dict[str, Any]:
    value = cfg.get(name)
    if not isinstance(value, dict):
        raise ValueError(f"missing [{name}] table")
    return value


def validate(cfg: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    hosts = table(cfg, "hosts")
    groups = table(cfg, "groups")
    mounts = table(cfg, "mounts")
    images = table(cfg, "images")
    projects = table(cfg, "projects")

    for name, host in hosts.items():
        argv = host.get("ssh_argv")
        if not isinstance(argv, list) or not argv or argv[0] != "ssh" or not all(isinstance(x, str) for x in argv):
            errors.append(f"hosts.{name}.ssh_argv must be a string array beginning with ssh")
        if host.get("project") not in groups:
            errors.append(f"hosts.{name}.project references an unknown group")
    for name, group in groups.items():
        if not group.get("charged_group"):
            errors.append(f"groups.{name}.charged_group is required")
    for name, mount in mounts.items():
        if not str(mount.get("source", "")).startswith("gpfs://"):
            errors.append(f"mounts.{name}.source must begin with gpfs://")
        if not str(mount.get("target", "")).startswith("/mnt/"):
            errors.append(f"mounts.{name}.target must be an absolute /mnt path")
    for name, image in images.items():
        if not image.get("uri"):
            errors.append(f"images.{name}.uri is required")
    for name, project in projects.items():
        host_name, group_name, image_name = project.get("host"), project.get("group"), project.get("image")
        if host_name not in hosts:
            errors.append(f"projects.{name}.host references an unknown host")
        if group_name not in groups:
            errors.append(f"projects.{name}.group references an unknown group")
        if image_name not in images:
            errors.append(f"projects.{name}.image references an unknown image")
        if host_name in hosts and hosts[host_name].get("project") != group_name:
            errors.append(f"projects.{name} routes through a host from a different group")
        for mount_name in project.get("mounts", []):
            if mount_name not in mounts:
                errors.append(f"projects.{name}.mounts references unknown mount {mount_name}")
        for key in ("default_gpu", "default_cpu", "default_memory_mib", "replicas"):
            if not isinstance(project.get(key), int) or project[key] < 1:
                errors.append(f"projects.{name}.{key} must be a positive integer")
    return errors


def quote(argv: list[str]) -> str:
    return shlex.join(argv)


def project_parts(cfg: dict[str, Any], name: str) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    project = table(cfg, "projects").get(name)
    if not project:
        raise ValueError(f"unknown project profile: {name}")
    group = table(cfg, "groups")[project["group"]]
    image = table(cfg, "images")[project["image"]]
    return project, group, image


def mount_args(cfg: dict[str, Any], project: dict[str, Any]) -> list[str]:
    result: list[str] = []
    mounts = table(cfg, "mounts")
    for name in project["mounts"]:
        result.append(f'--mount={mounts[name]["source"]}:{mounts[name]["target"]}')
    return result


def command_args(values: list[str], fallback: list[str] | None = None) -> list[str]:
    result = list(values)
    if result and result[0] == "--":
        result.pop(0)
    return result or list(fallback or [])


def render_rlaunch(cfg: dict[str, Any], args: argparse.Namespace) -> list[str]:
    project, group, image = project_parts(cfg, args.project)
    argv = [
        "rlaunch", f"--gpu={args.gpu or project['default_gpu']}",
        f"--memory={args.memory or project['default_memory_mib']}",
        f"--cpu={args.cpu or project['default_cpu']}",
        f"--charged-group={group['charged_group']}",
        f"--private-machine={group.get('private_machine', 'group')}",
        f"--image={image['uri']}", "--image-pull-policy=IfNotPresent",
        "-e", "NVIDIA_DRIVER_CAPABILITIES=all", "-e", "NVIDIA_VISIBLE_DEVICES=all",
    ]
    argv.extend(mount_args(cfg, project))
    argv.append("--")
    argv.extend(command_args(args.command, ["bash"]))
    return argv


def render_rjob(cfg: dict[str, Any], args: argparse.Namespace) -> list[str]:
    if not JOB_NAME.fullmatch(args.name):
        raise ValueError("job name must contain only lowercase letters, digits, and hyphens")
    project, group, image = project_parts(cfg, args.project)
    replicas = args.replicas or project["replicas"]
    argv = [
        "rjob", "submit", f"--name={args.name}", f"-P={replicas}",
        f"--gpu={args.gpu or project['default_gpu']}",
        f"--memory={args.memory or project['default_memory_mib']}",
        f"--cpu={args.cpu or project['default_cpu']}",
        f"--charged-group={group['charged_group']}",
        f"--private-machine={group.get('private_machine', 'group')}",
        f"--image={image['uri']}", "--image-pull-policy=IfNotPresent",
    ]
    if group.get("namespace"):
        argv.append(f"--namespace={group['namespace']}")
    argv.extend(mount_args(cfg, project))
    if replicas > 1:
        argv.extend(["-e", "DISTRIBUTED_JOB=true", "--gang-start=true"])
    if project.get("wandb_dir"):
        argv.extend(["-e", "WANDB_MODE=offline", "-e", f"WANDB_DIR={project['wandb_dir']}"])
    if args.enable_sshd:
        argv.append("--enable-sshd")
    argv.append("--")
    argv.extend(command_args(args.command))
    return argv


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config")
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("validate")
    ssh = sub.add_parser("ssh")
    ssh.add_argument("--host", required=True)
    for action in ("rlaunch", "rjob"):
        q = sub.add_parser(action)
        q.add_argument("--project", required=True)
        q.add_argument("--gpu", type=int)
        q.add_argument("--cpu", type=int)
        q.add_argument("--memory", type=int)
        if action == "rjob":
            q.add_argument("--name", required=True)
            q.add_argument("--replicas", type=int)
            q.add_argument("--enable-sshd", action="store_true")
        q.add_argument("command", nargs=argparse.REMAINDER)
    return p


def main() -> int:
    args = parser().parse_args()
    path = config_path(args.config)
    try:
        cfg = load(path)
        errors = validate(cfg)
        if errors:
            for error in errors:
                print(f"ERROR: {error}", file=sys.stderr)
            return 2
        if args.action == "validate":
            print(f"OK: valid configuration: {path}")
        elif args.action == "ssh":
            host = table(cfg, "hosts").get(args.host)
            if not host:
                raise ValueError(f"unknown host profile: {args.host}")
            print(quote(host["ssh_argv"]))
        elif args.action == "rlaunch":
            print(quote(render_rlaunch(cfg, args)))
        elif args.action == "rjob":
            if not command_args(args.command):
                raise ValueError("rjob requires a command after --")
            print(quote(render_rjob(cfg, args)))
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
