#!/usr/bin/env python3
"""Parse MCP-provided Git and Coverage-tool data into delta coverage gaps."""

import base64
import json
import re
import sys
from bisect import bisect_left, bisect_right
from pathlib import PurePosixPath
from xml.etree import ElementTree


class ParserError(Exception):
    """Raised when the MCP payload is not deterministic or complete."""


def normalize_relative_path(value):
    normalized = value.replace("\\", "/")
    parts = normalized.split("/")
    if parts and parts[0] == "":
        parts = parts[1:]
    if not parts or any(part in ("", ".", "..") for part in parts):
        raise ParserError(f"invalid path: {value}")
    return PurePosixPath(*parts)


def coverage_relative_path(location, repo_root):
    normalized = location.replace("\\", "/")
    repo_normalized = repo_root.replace("\\", "/").rstrip("/")
    if normalized.startswith(repo_normalized + "/"):
        return normalize_relative_path(normalized[len(repo_normalized) + 1 :])
    repo_name = PurePosixPath(repo_normalized).name
    if normalized.startswith("/" + repo_name + "/"):
        return normalize_relative_path(normalized[len(repo_name) + 2 :])
    if normalized.startswith(repo_name + "/"):
        return normalize_relative_path(normalized[len(repo_name) + 1 :])
    if normalized.startswith("/"):
        return None
    return normalize_relative_path(normalized)


def is_production_path(path, source_root):
    root_parts = source_root.parts
    if path.parts[: len(root_parts)] != root_parts:
        return False
    excluded = {part.lower() for part in path.parts}
    return not excluded.intersection({"generated", "test", "tests"})


def parse_hunk_header(line):
    match = re.search(r"@@\s+-\d+(?:,\d+)?\s+\+(\d+)(?:,(\d+))?\s+@@", line)
    if match is None:
        raise ParserError(f"unrecognized diff hunk: {line}")
    return int(match.group(1)), int(match.group(2) or "1")


def parse_diff(diff_text, source_root):
    delta = {}
    current_path = None
    file_header_seen = False
    new_line = None
    remaining = None

    def finish_hunk():
        if remaining not in (None, 0):
            raise ParserError("diff hunk line count did not match its header")

    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            finish_hunk()
            current_path = None
            file_header_seen = False
            new_line = None
            remaining = None
            continue
        if remaining is None and line == "+++ /dev/null":
            current_path = None
            file_header_seen = True
            continue
        if line.startswith("+++ b/") and remaining is None:
            current_path = normalize_relative_path(line[6:])
            file_header_seen = True
            continue
        if line.startswith("@@ "):
            if not file_header_seen:
                raise ParserError("diff hunk has no file path")
            finish_hunk()
            new_line, remaining = parse_hunk_header(line)
            continue
        if current_path is None or remaining is None:
            continue
        if line.startswith("+"):
            if remaining == 0:
                raise ParserError("diff contains more new lines than its hunk header")
            if is_production_path(current_path, source_root):
                delta.setdefault(current_path.as_posix(), set()).add(new_line)
            new_line += 1
            remaining -= 1
        elif line.startswith("-") or line.startswith("\\"):
            continue
        elif line.startswith(" "):
            if remaining == 0:
                raise ParserError("diff contains more context lines than its hunk header")
            new_line += 1
            remaining -= 1
        else:
            raise ParserError(f"unrecognized diff line: {line}")
    finish_hunk()
    return {path: sorted(lines) for path, lines in sorted(delta.items())}


def line_span(newline_offsets, start, end):
    start_line = bisect_left(newline_offsets, start) + 1
    end_line = bisect_right(newline_offsets, end - 1) + 1
    return range(start_line, end_line + 1)


def parse_int_list(element, path, name):
    value = element.get("val") if element is not None else None
    if not value:
        raise ParserError(f"SC coverage element {name} is empty for {path}")
    try:
        return [int(item) for item in value.split(";")]
    except ValueError as error:
        raise ParserError(f"SC coverage element {name} is not numeric for {path}") from error


def parse_coverage(root, repo_root, source_root, source_files):
    if root.tag != "ProjType67":
        raise ParserError("coverage report root must be ProjType67")
    file_elements = root.findall("./Exec/Coverage/Files/File")
    if not file_elements:
        raise ParserError("coverage report has no Coverage/Files/File elements")

    uncovered = {}
    seen_paths = set()
    for file_element in file_elements:
        location = file_element.get("loc")
        if not location:
            raise ParserError("coverage file element has no loc attribute")
        relative = coverage_relative_path(location, repo_root)
        if relative is None or not is_production_path(relative, source_root):
            continue
        path = relative.as_posix()
        if path in seen_paths:
            raise ParserError(f"duplicate coverage file: {path}")
        seen_paths.add(path)
        source_bytes = source_files.get(path)
        if source_bytes is None:
            raise ParserError(f"MCP input has no source bytes for {path}")

        data_elements = [
            element
            for element in file_element.findall("ProjType15")
            if element.get("projMember18") == "SC"
        ]
        if len(data_elements) != 1:
            raise ParserError(f"expected one SC ProjType15 element for {path}")
        data = data_elements[0]
        offsets = parse_int_list(data.find("Off"), path, "Off")
        statuses = parse_int_list(data.find("Stat"), path, "Stat")
        if len(offsets) != len(statuses):
            raise ParserError(f"SC offsets and statuses do not align for {path}")
        if any(status not in (0, 1, 3) for status in statuses):
            raise ParserError(f"unknown SC coverage status for {path}")
        if any(left >= right for left, right in zip(offsets, offsets[1:])):
            raise ParserError(f"SC offsets are not strictly increasing for {path}")
        if any(offset < 0 or offset > len(source_bytes) for offset in offsets):
            raise ParserError(f"SC offset is outside source file for {path}")

        newline_offsets = [index for index, value in enumerate(source_bytes) if value == 10]
        file_uncovered = set()
        for index, status in enumerate(statuses):
            if status != 1:
                continue
            start = offsets[index]
            end = offsets[index + 1] if index + 1 < len(offsets) else len(source_bytes)
            if end > start:
                file_uncovered.update(line_span(newline_offsets, start, end))
        if file_uncovered:
            uncovered[path] = sorted(file_uncovered)
    return {path: lines for path, lines in sorted(uncovered.items())}


def validate_result(result, delta, uncovered, source_root):
    expected = {
        path: sorted(set(delta[path]).intersection(uncovered[path]))
        for path in sorted(set(delta).intersection(uncovered))
        if set(delta[path]).intersection(uncovered[path])
    }
    if result != expected:
        raise ParserError("artifact does not match the deterministic intersection")
    if list(result) != sorted(result):
        raise ParserError("artifact file keys are not sorted")
    for path, lines in result.items():
        if not is_production_path(PurePosixPath(path), source_root):
            raise ParserError(f"artifact contains a non-production path: {path}")
        if lines != sorted(set(lines)):
            raise ParserError(f"artifact lines are not unique and sorted for {path}")


def main():
    try:
        payload = json.load(sys.stdin)
    except (OSError, json.JSONDecodeError) as error:
        raise ParserError(f"MCP input is not valid JSON: {error}") from error
    if not isinstance(payload, dict):
        raise ParserError("MCP input must be a JSON object")
    required = {"repo_root", "source_root", "diff", "coverage_xml", "source_files"}
    if set(payload) != required:
        raise ParserError(f"MCP input keys must be exactly {sorted(required)}")
    if not all(isinstance(payload[key], str) for key in ("repo_root", "source_root", "diff", "coverage_xml")):
        raise ParserError("MCP scalar inputs must be strings")
    if not PurePosixPath(payload["repo_root"]).is_absolute():
        raise ParserError("MCP repo_root must be an absolute path")
    if not isinstance(payload["source_files"], dict):
        raise ParserError("MCP source_files must be an object")

    source_root = normalize_relative_path(payload["source_root"])
    source_files = {}
    try:
        for path, encoded in payload["source_files"].items():
            if not isinstance(path, str) or not isinstance(encoded, str):
                raise ParserError("MCP source_files keys and values must be strings")
            normalized_path = normalize_relative_path(path).as_posix()
            if normalized_path in source_files:
                raise ParserError(f"duplicate source file path: {normalized_path}")
            source_files[normalized_path] = base64.b64decode(encoded, validate=True)
        root = ElementTree.fromstring(payload["coverage_xml"])
    except (ValueError, ElementTree.ParseError) as error:
        raise ParserError(f"MCP coverage input is invalid: {error}") from error

    delta = parse_diff(payload["diff"], source_root)
    uncovered = parse_coverage(root, payload["repo_root"], source_root, source_files)
    result = {
        path: sorted(set(delta[path]).intersection(uncovered[path]))
        for path in sorted(set(delta).intersection(uncovered))
        if set(delta[path]).intersection(uncovered[path])
    }
    validate_result(result, delta, uncovered, source_root)
    print(json.dumps({
        "artifact": {"files": result},
        "production_files_changed": len(delta),
        "production_delta_lines": sum(len(lines) for lines in delta.values()),
        "uncovered_production_delta_lines": sum(len(lines) for lines in result.values()),
    }, indent=2))


if __name__ == "__main__":
    try:
        main()
    except ParserError as error:
        print(f"FAILED: {error}", file=sys.stderr)
        sys.exit(1)
