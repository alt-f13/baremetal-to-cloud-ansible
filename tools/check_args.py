#!/usr/bin/env python3
"""Check that every module argument used in playbooks/ exists in the installed
collection and that required arguments are present.

ansible-lint skips this check for tasks whose arguments are templated, which is
nearly every task here, so it is done against `ansible-doc` output instead.
"""
import json
import pathlib
import subprocess
import sys

import yaml

TASK_KEYS = {
    "name", "when", "loop", "loop_control", "register", "tags", "no_log", "until",
    "retries", "delay", "failed_when", "changed_when", "delegate_to", "vars",
    "notify", "become", "ignore_errors", "run_once", "environment",
}
SKIP = {"ansible.builtin.import_role", "ansible.builtin.import_playbook",
        "ansible.builtin.debug", "ansible.builtin.assert",
        "ansible.builtin.set_fact"}
_cache = {}


def options(module):
    if module not in _cache:
        out = subprocess.run(["ansible-doc", "-t", "module", "-j", module],
                             capture_output=True, text=True, check=False).stdout
        try:
            doc = list(json.loads(out).values())[0]["doc"]
        except (ValueError, IndexError, KeyError):
            _cache[module] = None
        else:
            opts = doc.get("options", {})
            names = set(opts)
            for opt in opts.values():
                names.update(opt.get("aliases", []))
            required = {k for k, v in opts.items() if v.get("required")}
            _cache[module] = (names, required)
    return _cache[module]


def main():
    errors = 0
    for path in sorted(pathlib.Path("playbooks").glob("*.yml")) + sorted(pathlib.Path("tests").glob("*.yml")):
        for play in yaml.safe_load(path.read_text()) or []:
            defaults = {}
            for key, val in (play.get("module_defaults") or {}).items():
                defaults[key] = set(val or {})
            group_defaults = set().union(*[v for k, v in defaults.items() if k.startswith("group/")] or [set()])
            for task in play.get("tasks", []):
                for module, args in task.items():
                    if module in TASK_KEYS or module in SKIP or "." not in module:
                        continue
                    if not isinstance(args, dict):
                        continue  # free-form call (raw, command, shell)
                    spec = options(module)
                    if spec is None:
                        print(f"{path}: {task.get('name')}: unknown module {module}")
                        errors += 1
                        continue
                    names, required = spec
                    used = set(args or {}) if isinstance(args, dict) else set()
                    given = used | defaults.get(module, set()) | group_defaults
                    for bad in sorted(used - names):
                        print(f"{path}: {task.get('name')}: {module} has no option '{bad}'")
                        errors += 1
                    for miss in sorted(required - given):
                        print(f"{path}: {task.get('name')}: {module} needs '{miss}'")
                        errors += 1
    print(f"{errors} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
