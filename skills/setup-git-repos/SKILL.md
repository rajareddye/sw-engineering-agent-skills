---
name: setup-git-repos
description: >
  Use this skill whenever a user mentions setting up a workspace for a ticket,
  cloning repos for an ticket, creating a branch for a bugfix or feature,
  or working with the PRODUCT or CLIENT_PKG (VARIANT_A, VARIANT_A_MIN, VARIANT_B) packages or ARCH_DOCS_PKG. Triggers on:
  "setup ticket", "clone repos", "new branch for TICKET-", "setup workspace",
  "prepare repos", "get repos ready", "start working on TICKET-", "I have ticket TICKET-",
  GIT_HOST, DEV_PLATFORM_HOST, or any combination of a ticket ID (TICKET-XXXXXX) with a
  package name. Trigger even if the user just pastes a ticket ID with no other
  context — they almost certainly want a workspace set up immediately.
---

# Setup Git Repos

Turn a ticket ID plus a few words of context into a ready workspace: clone every repository of the
matching package into `./<ticket_id>/<repo>`, create the feature branch, and report what was done.

## Ground rules

- `package_config.json` (same directory as this file) is the only source for repo URLs, roles,
  base branches, packages, auth commands and links. Never hardcode any of them.
- Read files with `read_file`; run every shell command with `run_in_terminal`.
- Infer first. Ask at most once, and only for fields still missing after Step 2.

## Workflow

### Step 1 — Load config

Read `package_config.json`. Keys used below:

| Key | Use |
|-----|-----|
| `login`, `auth_status`, `setup_git` | Auth commands (Step 4a) |
| `repositories` | Per repo: `url`, `role`, optional `ci` / `registry` links |
| `packages` | Per package: `repo → base branch` |

### Step 2 — Resolve inputs

The message is either plain text or a TRACKER title:

```
TICKET-0001 product_variant_a bugfix fix example behavior
```
```
TICKET-0001
[PRODUCT][VARIANT_A] [IN TRACKER ID TRACKER_ID_0001][RELEASE_TAG_0001] projMember03 not sent
```

Resolve four fields:

| Field | Rule |
|-------|------|
| `ticket_id` | First match of `[A-Z]+-\d+` |
| `package` | Package matching, below |
| `branch_type` | bug / fix / issue → `bugfix`; feat / add / new → `feature`; release → `release` |
| `ticket_name` | The message with all `[...]` blocks, the ticket ID, and package / branch-type keywords removed; the remaining words |

**Package matching** — normalise every candidate (lowercase, hyphens removed: `CLIENT-PKG` → `client_pkg`)
and compare it exactly with the keys of `packages`:

1. Scan `[...]` tags left to right. At each tag try `<tag>_<next tag>` first, then `<tag>` alone.
   The first candidate that matches wins; stop scanning.
2. If no tag matches, search the plain text for a package key on word boundaries.

| Tags | Package |
|------|---------|
| `[PRODUCT][VARIANT_A]` | `product_variant_a` |
| `[PRODUCT][VARIANT_A_MIN]` | `product_variant_a_min` |
| `[PRODUCT][VARIANT_B]` | `product_variant_b` |
| `[CLIENT-PKG][VARIANT_A]` | `client_pkg_variant_a` |

For the TRACKER example: package `product_variant_a` (the later tags are never evaluated) and
`ticket_name` = `projMember03 not sent`.

If all four fields resolve, continue immediately. Otherwise send **one** message asking for
everything missing, wait for the reply, and do not ask again:

```
I need a couple of details:
- Ticket ID: (e.g. TICKET-0001)
- Description: (short name for the branch, e.g. "fix example behavior")
- Branch type: bugfix / feature / release
- Package(s): <keys of `packages` in package_config.json> / all
```

### Step 3 — Derive the branch name

```
<branch_type>/<ticket_id>-<slug>
```

Slug: lowercase → spaces, `/`, `_` to `-` → drop characters outside `[a-z0-9-]` → collapse repeated `-` → trim leading/trailing `-`.

Example: `bugfix` + `TICKET-0001` + `projMember03 not sent` →
`bugfix/TICKET-0001-projmember03-not-sent`

### Step 4 — Authenticate, clone and branch

#### 4a — Credentials (`GIT_HOST`)

1. Run `auth_status`. If no account is logged in, run `login`: it prints a one-time code and opens a
   browser, so show the code to the user, wait until they finish signing in with the identity provider, then
   run `auth_status` again.
2. Run `setup_git` so git uses the `gh` token for HTTPS. It is idempotent; run it every time.
3. Check access before cloning anything, using the first repository of the package:
   ```bash
   GIT_TERMINAL_PROMPT=0 git ls-remote --heads <url> <base_branch>
   ```
   Expect exactly one `refs/heads/<base_branch>` line. Otherwise stop and apply the hints under "On failure".

Credentials are only set up for `GIT_HOST`. A repo on any other host is cloned as-is; relay its error if it fails.

#### 4b — Clone and branch each repo

For each `repo: base_branch` pair of the selected package, look `repo` up in `repositories` for its
`url` and `role`. The folder name is the repo key, which equals the Git repo name.

```bash
# clone (idempotent)
[ -d "<ticket_id>/<repo>" ] || \
  git clone --no-single-branch <url> <ticket_id>/<repo>

# base branch, up to date
git -C <ticket_id>/<repo> checkout <base_branch>
git -C <ticket_id>/<repo> pull --ff-only

# feature branch: create, or switch if it already exists (skip for role test)
git -C <ticket_id>/<repo> checkout -b <branch_name> 2>/dev/null || \
  git -C <ticket_id>/<repo> checkout <branch_name>
```

| Role | Ends on |
|------|---------|
| `test` | `<base_branch>`, no feature branch |
| any other (`code`, `emulator`, ...) | `<branch_name>` |

Run one block per repo so the output stays separate. Re-running is safe: the `[ -d ... ] ||` guard
skips repos that are already cloned.

#### On failure

Relay the raw error verbatim and add one hint line:

| Error | Hint |
|-------|------|
| `Authentication failed` / HTTP 403 on `GIT_HOST` | Run `login` and `setup_git`, then authorise SSO for `GIT_ORG` |
| Empty `ls-remote` output | Base branch not found; check `packages` in `package_config.json` |
| `Could not resolve host` / `timed out` | VPN not connected |
| `Repository not found` | Check the URL in `package_config.json` or request access |

### Step 5 — Report

On success, reply with a short summary. Use the absolute path of `./<ticket_id>/`:

```
Ready! Here's what was set up:

Branch:  bugfix/TICKET-0001-example-bugfix-slug
Folder:  /path/to/TICKET-0001/

  CODE_REPO               → bugfix/TICKET-0001-example-bugfix-slug
  PAL_REPO         → bugfix/TICKET-0001-example-bugfix-slug
  EMULATOR_REPO               → bugfix/TICKET-0001-example-bugfix-slug
  TEST_REPO  → PRODUCT-develop-variant_a  (base branch, no feature branch)

Links:
  CODE_REPO        CI  CI_SERVER_URL/job/CI_FOLDER/job/CODE_REPO/
                     Registry    ARTIFACT_REGISTRY_URL/packages/product?name=product&type=packages
  PAL_REPO  CI  ...
                     Registry    ...
```

Links: for each repo list whichever of `ci` / `registry` it has in `repositories` (e.g.
`EMULATOR_REPO` has only `registry`). Omit the `Links:` block if no repo has either.

If a step failed, report the raw error and hint from Step 4 instead of the summary.

## Maintaining the config

`SKILL.md` holds the instructions; `package_config.json` holds all data. Change data there only,
this file needs no edit.

- URL or branch changed: edit the value in place.
- New package: add a key under `packages` mapping each repo to its base branch.
- New repo: define it once under `repositories` with its `role` and `url`; the key must equal the Git repo name.
