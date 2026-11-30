#!/usr/bin/env python3
"""Export the settings stored in the forum's database into data/settings/ (issue #41).

The export runs on the server: this script sends tools/settings/export.php to
PHP over SSH through standard input, so no file is written there. The PHP code
loads config.php to connect, reads in a read-only transaction and filters on
the server: a setting's value leaves the server only if its key is in
tools/settings/allowlist.txt. Every other key is listed with its name only,
and whether it differs from the default in tools/settings/defaults.json.

Usage
  tools/export-settings.py --ssh USER@HOST [--port 22] [--identity KEY] --forum PATH [--php php] [--out data/settings]

--forum is the folder on the server that holds config.php, absolute or relative
to the home folder.
"""
import argparse
import base64
import json
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPORT_PHP = ROOT / "tools" / "settings" / "export.php"
ALLOWLIST = ROOT / "tools" / "settings" / "allowlist.txt"
DEFAULTS = ROOT / "tools" / "settings" / "defaults.json"
OUT = ROOT / "data" / "settings"

# Settings whose value goes into a file of its own, exactly as stored.
OWN_FILES = {
    "custom_header": "custom_header.html",
    "custom_less": "custom_less.less",
    "custom_footer": "custom_footer.html",
}


def read_allowlist(path=ALLOWLIST):
    keys = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            keys.append(line)
    return keys


def read_defaults(path=DEFAULTS):
    return json.loads(path.read_text(encoding="utf-8"))


def build_program(allowlist, defaults):
    """The PHP program for standard input: the policy as a constant, then export.php."""
    policy = json.dumps({"allowlist": allowlist, "defaults": defaults}, sort_keys=True)
    encoded = base64.b64encode(policy.encode("utf-8")).decode("ascii")
    return f"<?php const POLICY = '{encoded}';\n?>\n" + EXPORT_PHP.read_text(encoding="utf-8")


def run(command, program):
    """Run PHP with the program on standard input; return the decoded export or exit."""
    result = subprocess.run(command, input=program, capture_output=True, text=True)
    if result.returncode != 0:
        sys.stderr.write(result.stderr)
        sys.exit(result.returncode or 1)
    return json.loads(result.stdout)


def dump(data):
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def write_record(export, out=OUT):
    """Write the export into `out`, in a fixed order and without timestamps."""
    out.mkdir(parents=True, exist_ok=True)
    settings = export["settings"]
    for key, name in OWN_FILES.items():
        target = out / name
        entry = settings.get(key)
        if entry is not None and "value" in entry and entry["value"]:
            # newline="" keeps the value byte for byte.
            with open(target, "w", encoding="utf-8", newline="") as f:
                f.write(entry["value"])
            entry["value"] = {"file": name}
        elif target.exists():
            target.unlink()
    files = {
        "settings.json": settings,
        "groups.json": export["groups"],
        # PHP sends an empty object as a list.
        "permissions.json": export["permissions"] or {},
        "tags.json": export["tags"],
        "ranks.json": export["ranks"],
    }
    for name, data in files.items():
        (out / name).write_text(dump(data), encoding="utf-8")


def report(export):
    settings = export["settings"]
    withheld = sorted(k for k, v in settings.items() if v.get("withheld"))
    print(f"{len(settings)} settings, {len(withheld)} withheld (name only):")
    for key in withheld:
        print(f"  {key}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ssh", required=True, help="USER@HOST of the server")
    parser.add_argument("--port", default="22", help="SSH port (default: 22)")
    parser.add_argument("--identity", help="SSH private key to log in with (only this key is tried)")
    parser.add_argument("--forum", required=True, help="folder on the server that holds config.php")
    parser.add_argument("--php", default="php", help="PHP command on the server (default: php)")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()

    remote = f"{shlex.quote(args.php)} -- {shlex.quote(args.forum)}"
    program = build_program(read_allowlist(), read_defaults())
    ssh = ["ssh", "-o", "BatchMode=yes", "-p", args.port]
    if args.identity:
        ssh += ["-i", args.identity, "-o", "IdentitiesOnly=yes"]
    export = run(ssh + [args.ssh, remote], program)
    write_record(export, args.out)
    report(export)


if __name__ == "__main__":
    main()
