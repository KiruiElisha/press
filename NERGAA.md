# Nergaa's Press

This fork runs Nergaa Cloud (https://cloud.nergaa.cloud). Branches:

- `master`: Frappe's Press, as it was when the fork was made (not used).
- `nergaa`: **what Nergaa Cloud runs.** Frappe's `master` plus the commits below. Nergaa Cloud's
  `config/platform.yml` (`press.press_repo`, `press.press_branch`, `press.press_ref`) points at it, pinned to a
  tested commit.
- `sync/upstream-YYYY-MM-DD`: a daily scheduled job merges Frappe's `master` into `nergaa` on such a branch and
  opens a pull request. Nothing reaches `nergaa`, or customers, without that PR being reviewed and merged.

## Our changes (keep them small; each one says why)

1. `press/press/doctype/app_release/app_release.py` — `check_python_syntax` compiles in memory and only a real
   syntax error marks a release invalid. `compileall` wrote `__pycache__`, so a full build disk ("No space left
   on device") marked good releases invalid for good ("Invalid release found" on every later deploy).

2. `press/press/doctype/deploy_candidate/deploy_notifications.py`: a build step the kernel killed for memory
   (exit code 137, SIGKILL) is reported as "Build ran out of memory". It used to fall through to "App frontend
   build failed… may be due to issues with the app", which blamed the app for a small build server.

3. Patch builds on public benches (Press Settings → Allow Patch Builds On Public Benches): a deploy where only
   apps changed updates them in the last image instead of building a new one. Patch instructions carry a download
   link for each app's built assets in the asset store (filled by the asset farm), so the agent can extract them
   instead of running the app's frontend build.

4. `press/api/github.py`, `press/www/github/authorize.py` — GitHub App user tokens expire after 8 hours,
   and Press kept only the access token, so every 8 hours the dashboard asked to re-authorize GitHub.
   The refresh token GitHub sends with it is now kept (encrypted in `__Auth`, no Team column), and a
   refused token is renewed with it before falling back to "Re-authorize". Drop once Frappe keeps refresh
   tokens. Only Press's team-token path needs it: for a team with Frappe's GitHub Installation linking
   (`is_enabled_for_team`), Frappe's flow is left as it is.

5. `press/press/doctype/agent_job/agent_job.py` — `cancel_job_from_dashboard` passes `job.site or ""` to
   `has_support_access`, which takes a `str`. mypy (follow_imports = skip) only sees that signature when both
   files change in one PR, and a sync does, so "Format & Type Check" failed. The empty name takes the same path
   as `None`. Drop once Frappe types it.

6. `press/press/doctype/app_source/app_source.py` — `commit_hash: None | str` written as `str | None` in
   `get_commit_info` and `poll_github`. CI's lint installs the newest ruff, and ruff 0.17.6 added RUF036 ("None
   not at the end of the type union"), so "Check for Changes and Lint" failed on a sync that touched the file and
   the server tests behind it never ran. Same type, no behaviour change. Drop once Frappe reorders it.

7. `press/playbooks/roles/nginx_revert/tasks/main.yml` — "Unhold Ubuntu NGINX Packages" retries (register,
   until, retries 15, delay 120) like the Wazuh agent's unhold. Unattended upgrades can hold the dpkg lock and
   fail `apt-mark`, and the repository's own Semgrep rule `apt-without-retries` blocked the sync that brought the
   playbook in. Drop once Frappe adds the retries.

8. `press/press/doctype/troubleshoot_settings/test_troubleshoot_settings.py` — the version test saves with
   `ignore_version=False`. Frappe's `Document._save` sets `ignore_version = frappe.in_test` when it isn't passed,
   so a plain `save()` keeps no Version in tests and the test failed with `DoesNotExistError` on the Frappe build
   CI uses. Same check (track changes keeps the old and new prompt). Drop once Frappe's test passes as written.

9. `press/mcp/test_frappe_docs.py` — `test_a_route_that_leaves_the_docs_is_refused_without_a_request` expects
   "The docs route is invalid", the message `clean_route` raises since Frappe reworded it in #8525. The test still
   asked for the old "Send a docs.frappe.io route", so it failed on upstream master too. Same check (a bad route
   is refused before any request). Drop once Frappe updates the test.

Fixes that still live as runtime patches in nergaa-cloud (`apps/nergaa_cloud/nergaa_cloud/press_fixes.py`) move
here one by one; the patches check whether Press already has the fix, so both can run during the move.

## Syncing with Frappe

```
git fetch upstream master
git checkout -b sync/upstream-$(date +%F) origin/nergaa
git merge upstream/master        # conflicts: keep Frappe's change and re-apply ours on top
```
Then a PR into `nergaa`. Upstream CI runs on it; nergaa-cloud's own suite (`bench run-tests --app nergaa_cloud`)
is the check that matters for us.
