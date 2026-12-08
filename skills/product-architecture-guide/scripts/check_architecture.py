#!/usr/bin/env python3
"""Validate architecture_rules.yaml and run its mechanical checks.

Run from the workspace root:
    python3 skills/product-architecture-guide/scripts/check_architecture.py [rulesFile] [--update-baseline]

Exit code 0 means: the file is well formed and every rule's recorded status
matches what the code shows now (active -> check passes, violated -> check
fails exactly at known_violations).
"""
import glob
import re
import subprocess
import sys
from pathlib import Path

import yaml

DEFAULT = "skills/product-code-review/rules/architecture_rules.yaml"
STATUSES = {"active", "violated", "deprecated", "superseded"}
SEVERITIES = {"blocker", "major", "minor"}
METHODS = {"include-grep", "cmake-target", "manual"}
BASES = {"cmake", "code", "guide-verified", "guide-inference"}
REQUIRED = ["id", "category", "statement", "severity", "status", "check", "basis", "guide_anchor"]
SCOPES = ["public", "private", "interface"]


def loadRules(path):
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def expand(patterns, excludes):
    found = set()
    for pattern in patterns:
        found.update(glob.glob(pattern, recursive=True))
    for pattern in excludes or []:
        found.difference_update(glob.glob(pattern, recursive=True))
    return sorted(item for item in found if Path(item).is_file())


def runIncludeGrep(check):
    regex = re.compile(check["pattern"])
    hits = []
    for name in expand(check["paths"], check.get("exclude_paths")):
        with open(name, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if regex.search(line):
                    hits.append(name)
                    break
    return hits


def stripComments(text):
    return re.sub(r"(?m)#.*$", "", text)


def cmakeScopes(file, target, command):
    text = stripComments(Path(file).read_text(encoding="utf-8"))
    result = {name: set() for name in SCOPES}
    pattern = re.compile(command + r"\(\s*(\S+)([^)]*)\)", re.S)
    for match in pattern.finditer(text):
        if match.group(1) != target:
            continue
        scope = None
        for token in match.group(2).split():
            upper = token.upper()
            if upper in ("PUBLIC", "PRIVATE", "INTERFACE"):
                scope = upper.lower()
            elif upper != "SYSTEM" and scope:
                result[scope].add(token)
    return result


def runCmakeTarget(check):
    actual = cmakeScopes(check["file"], check["target"], check["command"])
    problems = []
    for scope in SCOPES:
        if scope in check["expect"]:
            want = set(check["expect"][scope])
            if actual[scope] != want:
                problems.append("%s: expected %s, found %s" % (scope, sorted(want), sorted(actual[scope])))
    return problems


def evaluate(rule):
    """Returns (passed, details); passed is None for manual rules."""
    check = rule["check"]
    method = check["method"]
    if method == "include-grep":
        hits = runIncludeGrep(check)
        return (not hits), hits
    if method == "cmake-target":
        problems = runCmakeTarget(check)
        return (not problems), problems
    return None, "manual"


def validate(data):
    errors = []
    seen = set()
    for key in ("schema_version", "baseline", "rules"):
        if key not in data:
            errors.append("missing top-level key: " + key)
    for rule in data.get("rules", []):
        ident = rule.get("id", "<no id>")
        if ident in seen:
            errors.append("duplicate id " + ident)
        seen.add(ident)
        for field in REQUIRED:
            if field not in rule:
                errors.append("%s: missing %s" % (ident, field))
        if rule.get("status") not in STATUSES:
            errors.append("%s: bad status" % ident)
        if rule.get("severity") not in SEVERITIES:
            errors.append("%s: bad severity" % ident)
        if rule.get("basis") not in BASES:
            errors.append("%s: bad basis" % ident)
        check = rule.get("check", {})
        if check.get("method") not in METHODS:
            errors.append("%s: bad check.method" % ident)
        elif check["method"] == "include-grep":
            for field in ("pattern", "paths"):
                if field not in check:
                    errors.append("%s: check.%s missing" % (ident, field))
        elif check["method"] == "cmake-target":
            for field in ("file", "target", "command", "expect"):
                if field not in check:
                    errors.append("%s: check.%s missing" % (ident, field))
        elif not check.get("examples"):
            errors.append("%s: manual check needs examples" % ident)
        if rule.get("status") == "violated" and not rule.get("known_violations"):
            errors.append("%s: violated rule needs known_violations" % ident)
    return errors


def projMember16(data):
    result = {}
    for name in data["baseline"]:
        out = subprocess.run(["git", "-C", name, "rev-parse", "HEAD"], capture_output=True, text=True)
        result[name] = out.stdout.strip() if out.returncode == 0 else "unknown"
    return result


def checkRules(data, errors):
    counts = {"pass": 0, "violated-as-recorded": 0, "manual": 0, "skipped": 0}
    for rule in data["rules"]:
        ident = rule["id"]
        if rule["status"] in ("deprecated", "superseded"):
            counts["skipped"] += 1
            continue
        passed, details = evaluate(rule)
        if passed is None:
            counts["manual"] += 1
        elif rule["status"] == "active":
            if passed:
                counts["pass"] += 1
            else:
                errors.append("%s: active but fails: %s" % (ident, details))
        elif passed:
            errors.append("%s: recorded as violated but now passes (promote to active)" % ident)
        elif rule["check"]["method"] == "include-grep" and sorted(details) != sorted(rule["known_violations"]):
            errors.append("%s: violations changed: found %s, recorded %s" % (ident, details, rule["known_violations"]))
        else:
            counts["violated-as-recorded"] += 1
    return counts


def main():
    args = [item for item in sys.argv[1:] if not item.startswith("--")]
    path = args[0] if args else DEFAULT
    data = loadRules(path)
    errors = validate(data)
    counts = checkRules(data, errors) if not errors else {}
    current = projMember16(data) if "baseline" in data else {}
    drift = {k: (v, current.get(k)) for k, v in data.get("baseline", {}).items() if v != current.get(k)}
    if drift:
        print("baseline drift (code is newer than the recorded baseline):")
        for name, pair in drift.items():
            print("  %s: recorded %s, now %s" % (name, pair[0], pair[1]))
        if "--update-baseline" in sys.argv and not errors:
            text = Path(path).read_text(encoding="utf-8")
            for pair in drift.values():
                text = text.replace(pair[0], pair[1])
            Path(path).write_text(text, encoding="utf-8")
            print("baseline updated")
    print("rules=%d %s" % (len(data.get("rules", [])), counts))
    for error in errors:
        print("ERROR " + error)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
