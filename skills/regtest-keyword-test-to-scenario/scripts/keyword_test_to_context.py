#!/usr/bin/env python3
"""
keyword_test_to_context.py — Parse a PRODUCT_COMPONENT .robot test file and its Resource
dependencies using the keyword-driven test framework 7.x AST API and emit a structured
JSON context suitable for AI-driven scenario documentation.

Usage (from test_suite/ with venv active):
    python3 ../skills/regtest-keyword-test-to-scenario/scripts/keyword_test_to_context.py \
        componentTests/PRODUCT_COMPONENT/test_cases/TESTGROUP_A/TESTGROUP_A_TCASE_01_example.robot

    # or by partial test name:
    python3 ../skills/regtest-keyword-test-to-scenario/scripts/keyword_test_to_context.py \
        TESTGROUP_A_TCASE_01

Output: JSON to stdout.
"""

import sys
import json
import re
from pathlib import Path

import yaml
from robot.api import get_model, get_resource_model

# ── Constants ────────────────────────────────────────────────────────────────
# Derived from the current working directory at runtime.
# Expected: script is invoked from <workspace>/test_suite/

WORKSPACE_ROOT = Path.cwd().parent
TEST_CASES_ROOT = Path.cwd() / "componentTests/PRODUCT_COMPONENT/test_cases"

# Built-in / external keywords: do not expand their bodies
_BUILTIN_PREFIXES = (
    "Should ", "Wait Until", "Run Keyword", "Set Variable", "Set Global",
    "Log ", "Log To", "Sleep", "Fail", "Pass Execution",
    "Get Length", "Length Should Be", "Convert To", "Evaluate",
    "Import ", "Append To", "Create Dictionary", "Create List",
    "FOR", "IF", "RETURN", "control.", "client_", "mock.",
    "cmd.", "Logging.",
)

# Key variable name prefixes we care about — filter the rest
_KEY_VAR_PREFIXES = (
    "${PRODUCT_CFG}", "@{clients}", "${PRODUCT_VERSION}", "${PRODUCT_IDs}",
    "${projMember14", "${projMember47",
    "${projMember60", "${mock_file", "${ld_preload",
    "${projMember90", "${projMember125",
    "${projMember124", "${ProjType48",
    "&{selection", "&{projMember120", "&{projMember123",
    "&{projMember04",
    "${control_returnStatus", "${control_cancelStatus",
    "${client_returnStatus",
)


# ── keyword_map.yaml (deterministic keyword -> PlantUML rules) ───────────────

KEYWORD_MAP_PATH = Path(__file__).resolve().parent.parent / "reference" / "keyword_map.yaml"


def _load_keyword_map() -> dict:
    try:
        with open(KEYWORD_MAP_PATH, encoding="utf-8") as f:
            kmap = yaml.safe_load(f) or {}
    except (OSError, yaml.YAMLError) as exc:
        print(f"WARNING: keyword_map.yaml not usable: {exc}", file=sys.stderr)
        return {}
    ctrl = "|".join(re.escape(m) for m in kmap.get("interfaces", {}).get("control_methods", []))

    def comp(pat: str):
        return re.compile(pat.replace("CONTROL_METHODS", ctrl), re.I)

    kmap["_ignore"] = [re.compile(p, re.I) for p in kmap.get("ignore", [])]
    kmap["_rules"] = [(comp(r["match"]), r) for r in kmap.get("rules", [])]
    kmap["_wrappers"] = {k.lower(): v for k, v in kmap.get("wrappers", {}).items()}
    return kmap


def _split_args(args: list[str]) -> tuple[list[str], dict]:
    pos, named = [], {}
    for a in args:
        m = re.match(r"^([A-Za-z_]\w*)=(.*)$", a, re.S)
        if m:
            named[m.group(1)] = m.group(2)
        else:
            pos.append(a)
    return pos, named


def _when_ok(when: dict, pos: list[str], named: dict) -> bool:
    for key, rx in (when or {}).items():
        if key.startswith("kw:"):
            val = named.get(key[3:])
        elif re.fullmatch(r"a\d+", key):
            i = int(key[1:])
            val = pos[i] if i < len(pos) else None
        else:
            continue
        if val is None or not re.fullmatch(str(rx), str(val)):
            return False
    return True


def _annotate(kmap: dict, step: dict) -> dict:
    """Attach the keyword_map.yaml verdict (ignore / wrapper / rule) to a step."""
    if not kmap:
        return step
    name = " ".join(step["keyword"].split())
    pos, named = _split_args(step["args"])
    if name.lower() in kmap["_wrappers"]:
        w = kmap["_wrappers"][name.lower()]
        inner_index = w.get("inner")
        mapping = {
            "wrapper": True,
            "inner_index": inner_index,
            "frame": w.get("frame"),
        }
        if isinstance(inner_index, int) and inner_index < len(step["args"]):
            inner = {
                "keyword": step["args"][inner_index],
                "args": step["args"][inner_index + 1:],
            }
            mapping["wrapped_step"] = _annotate(kmap, inner)
        step["map"] = mapping
        return step
    if any(rx.fullmatch(name) for rx in kmap["_ignore"]):
        step["map"] = {"ignore": True}
        return step
    for rx, rule in kmap["_rules"]:
        m = rx.fullmatch(name)
        if not m or not _when_ok(rule.get("when"), pos, named):
            continue
        review = [a for a in rule.get("review_args", []) if a in named]
        step["map"] = {
            "summary": rule.get("summary", ""),
            "puml": rule.get("puml", ""),
            "groups": list(m.groups()),
            "clients_from": rule.get("clients_from"),
            "review_args": review,
            "positional_args": pos,
            "named_args": named,
        }
        return step
    step["map"] = {"unmapped": True}
    return step


def _is_builtin(name: str) -> bool:
    return any(name.startswith(p) for p in _BUILTIN_PREFIXES)


def _is_key_var(name: str) -> bool:
    return any(name.startswith(p) for p in _KEY_VAR_PREFIXES)


# ── Token helpers ─────────────────────────────────────────────────────────────

def _toks(stmt) -> list[str]:
    """Return data_tokens as strings; empty list if not available."""
    try:
        return [str(t) for t in stmt.data_tokens]
    except AttributeError:
        return []


def _kw_call(toks: list[str]) -> tuple[str, list[str]]:
    """
    Given data_tokens of a KeywordCall, return (keyword_name, args).
    Handles return-variable prefix: ['${var}', 'KeywordName', arg, ...]
    """
    if not toks:
        return ("", [])
    # If first token looks like a variable assignment, keyword is second token
    first = toks[0]
    if (first.startswith("${") or first.startswith("@{") or first.startswith("&{")):
        if len(toks) > 1:
            return (toks[1], toks[2:])
        return (first, [])
    return (toks[0], toks[1:])


# ── Parsers ───────────────────────────────────────────────────────────────────

def _parse_settings(model) -> dict:
    result = {
        "doc": "",
        "setup_keyword": None,
        "setup_args": [],
        "teardown_keyword": None,
        "resources": [],
    }
    for sec in model.sections:
        if sec.__class__.__name__ != "SettingSection":
            continue
        for item in sec.body:
            cn = item.__class__.__name__
            toks = _toks(item)
            if not toks:
                continue
            if cn == "Documentation":
                result["doc"] = "\n".join(toks[1:])
            elif cn == "TestSetup":
                # toks: ['Test Setup', kw_name, arg1, arg2, ...]
                if len(toks) >= 2:
                    result["setup_keyword"] = toks[1]
                    result["setup_args"] = toks[2:]
            elif cn == "TestTeardown":
                if len(toks) >= 2:
                    result["teardown_keyword"] = toks[1]
            elif cn == "ResourceImport":
                if len(toks) >= 2:
                    result["resources"].append(toks[1])
    return result


def _parse_variables(model) -> dict:
    variables = {}
    for sec in model.sections:
        if sec.__class__.__name__ != "VariableSection":
            continue
        for item in sec.body:
            if item.__class__.__name__ != "Variable":
                continue
            toks = _toks(item)
            if not toks:
                continue
            name = toks[0]
            value = toks[1:]
            if name.startswith("$"):
                variables[name] = " ".join(value)
            else:
                variables[name] = value
    return variables


def _parse_kw_body(kw) -> list[dict]:
    """Extract ordered steps from a Keyword body (skip non-call items)."""
    steps = []
    for item in kw.body:
        cn = item.__class__.__name__
        if cn == "KeywordCall":
            toks = _toks(item)
            kw_name, args = _kw_call(toks)
            if kw_name:
                steps.append({"keyword": kw_name, "args": args})
        elif cn in ("If", "For", "While", "Try"):
            # Represent control flow as a placeholder
            steps.append({"keyword": f"[{cn}]", "args": []})
    return steps


def _parse_keywords(model) -> dict:
    """Return {kw_name: {doc, args, steps}} from a model's KeywordSection."""
    keywords = {}
    for sec in model.sections:
        if sec.__class__.__name__ != "KeywordSection":
            continue
        for kw in sec.body:
            if kw.__class__.__name__ != "Keyword":
                continue
            doc = ""
            args = []
            for item in kw.body:
                cn = item.__class__.__name__
                toks = _toks(item)
                if cn == "Documentation" and toks:
                    doc = "\n".join(toks[1:])
                elif cn == "Arguments" and toks:
                    args = toks[1:]
            keywords[kw.name] = {
                "doc": doc,
                "args": args,
                "steps": _parse_kw_body(kw),
                "source": "",   # filled in by caller
            }
    return keywords


def _parse_test_case(model) -> dict:
    """Return dict for the first (only) test case in the model."""
    for sec in model.sections:
        if sec.__class__.__name__ != "TestCaseSection":
            continue
        for tc in sec.body:
            if tc.__class__.__name__ != "TestCase":
                continue
            doc = ""
            proj_name_03 = ""
            tags = []
            steps = []
            for item in tc.body:
                cn = item.__class__.__name__
                toks = _toks(item)
                if not toks:
                    continue
                if cn == "Documentation":
                    doc = "\n".join(toks[1:])
                    m = re.search(r"TRACE-ID:\[([^\]]+)\]", doc)
                    if m:
                        proj_name_03 = m.group(1)
                elif cn == "Tags":
                    tags = toks[1:]
                elif cn == "KeywordCall":
                    kw_name, args = _kw_call(toks)
                    if kw_name:
                        steps.append({"keyword": kw_name, "args": args})
            return {
                "name": tc.name,
                "doc": doc,
                "proj_name_03": proj_name_03,
                "tags": tags,
                "steps": steps,
            }
    return {}


# ── Resource loader ──────────────────────────────────────────────────────────

def _resolve_path(ref: str, base_dir: Path) -> Path | None:
    """Resolve a RF resource reference (handles ${CURDIR}, ${/}) to an absolute Path."""
    path = ref.replace("${CURDIR}", str(base_dir))
    path = path.replace("${/}", "/")
    p = Path(path)
    if not p.is_absolute():
        p = base_dir / p
    p = p.resolve()
    return p if p.exists() else None


def _load_resources(
    resources: list[str],
    base_dir: Path,
    depth: int,
    loaded: set,
    all_keywords: dict,
    all_variables: dict,
    loaded_list: list,
):
    if depth > 2:
        return
    for ref in resources:
        path = _resolve_path(ref, base_dir)
        if path is None or str(path) in loaded:
            continue
        loaded.add(str(path))
        try:
            rm = get_resource_model(str(path))
        except Exception:
            continue

        rel = str(path.relative_to(WORKSPACE_ROOT)) if path.is_relative_to(WORKSPACE_ROOT) else str(path)
        loaded_list.append(rel)

        # Merge variables (local / earlier-loaded take priority)
        for k, v in _parse_variables(rm).items():
            if k not in all_variables:
                all_variables[k] = v

        # Merge keywords (local / earlier-loaded take priority)
        kws = _parse_keywords(rm)
        for name, defn in kws.items():
            defn["source"] = rel
            if name not in all_keywords:
                all_keywords[name] = defn

        # Recurse into sub-resources
        sub_settings = _parse_settings(rm)
        _load_resources(
            sub_settings["resources"],
            path.parent,
            depth + 1,
            loaded,
            all_keywords,
            all_variables,
            loaded_list,
        )


# ── Main ──────────────────────────────────────────────────────────────────────

def find_test_file(name_or_path: str) -> Path:
    """Resolve a test name or partial path to an absolute .robot Path."""
    p = Path(name_or_path)
    if p.exists():
        return p.resolve()

    # Try relative to cwd
    cwd_p = Path.cwd() / name_or_path
    if cwd_p.exists():
        return cwd_p.resolve()

    # Search under TEST_CASES_ROOT
    pattern = f"*{name_or_path}*.robot"
    matches = sorted(TEST_CASES_ROOT.rglob(pattern))
    if matches:
        return matches[0]

    # Try exact stem
    pattern2 = f"{name_or_path}.robot"
    matches2 = sorted(TEST_CASES_ROOT.rglob(pattern2))
    if matches2:
        return matches2[0]

    raise FileNotFoundError(f"Cannot locate robot file for: {name_or_path!r}")


def main():
    if len(sys.argv) < 2:
        print("Usage: keyword_test_to_context.py <test_name_or_path>", file=sys.stderr)
        sys.exit(1)

    test_path = find_test_file(sys.argv[1])

    model = get_model(str(test_path))
    base_dir = test_path.parent

    settings = _parse_settings(model)
    local_variables = _parse_variables(model)
    test_case = _parse_test_case(model)
    local_keywords = _parse_keywords(model)
    for kw in local_keywords.values():
        kw["source"] = str(test_path.relative_to(WORKSPACE_ROOT)) if test_path.is_relative_to(WORKSPACE_ROOT) else str(test_path)

    # Aggregate across all resource files
    all_keywords: dict = dict(local_keywords)
    all_variables: dict = dict(local_variables)
    loaded_list: list = []

    _load_resources(
        settings["resources"],
        base_dir,
        depth=1,
        loaded=set(),
        all_keywords=all_keywords,
        all_variables=all_variables,
        loaded_list=loaded_list,
    )

    # ── Filter to only keywords actually referenced in test steps ──────────
    # First pass: keywords called directly from test steps
    direct_kws = {s["keyword"] for s in test_case.get("steps", [])}

    # Second pass: keywords called from those keywords (one level expansion)
    expanded_kws: set = set(direct_kws)
    for kw_name in direct_kws:
        if kw_name in all_keywords:
            for sub in all_keywords[kw_name].get("steps", []):
                expanded_kws.add(sub["keyword"])

    used_keywords = {
        name: defn
        for name, defn in all_keywords.items()
        if name in expanded_kws and not _is_builtin(name)
    }

    # ── Annotate steps with keyword_map.yaml rules ───────────────────────────
    kmap = _load_keyword_map()
    for step in test_case.get("steps", []):
        _annotate(kmap, step)
    for defn in used_keywords.values():
        for step in defn.get("steps", []):
            _annotate(kmap, step)

    # ── Filter variables to key ones only ───────────────────────────────────
    key_variables = {
        k: v for k, v in all_variables.items() if _is_key_var(k)
    }

    # ── Mock libraries named in LD_PRELOAD ───────────────────────────────────
    mock_libs = kmap.get("mock_libraries", {})
    preload = " ".join(str(v) for k, v in all_variables.items() if k.startswith("${ld_preload"))
    mock_libraries = {n: d for n, d in mock_libs.items() if n in preload}

    # ── Determine category from directory name ───────────────────────────────
    category = base_dir.name

    # ── Build output ─────────────────────────────────────────────────────────
    test_name = test_case.get("name", test_path.stem)
    output = {
        "test_name": test_name,
        "file_path": str(test_path.relative_to(WORKSPACE_ROOT)) if test_path.is_relative_to(WORKSPACE_ROOT) else str(test_path),
        "output_path": str(test_path.with_name(f"{test_name}.md")),
        "category": category,
        "settings": settings,
        "key_variables": key_variables,
        "test_case": test_case,
        "used_keywords": used_keywords,
        "mock_libraries": mock_libraries,
        "participants": kmap.get("participants", []),
        "resources_loaded": loaded_list,
    }

    print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
