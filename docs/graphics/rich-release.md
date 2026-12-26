# Rich checklist delivery

## Scope and release decision

Publish the first Linux viewer release as v0.1.0. The zero major reflects the tested Rex preview API. Preserve the read-only writer contract, existing lists, configuration, pane ownership and CLI. Include the four runtime Lua files and executable with documentation from the verified merge revision. Source and tests must remain available for exact verification. Preserve the independent graphics investigation in PR #8.

The user accepted the [capture-only latency miss](rich-results.md#isolated-observation-timing) as nonblocking. Current and Rich exceeded one second at p95 with sequential capture. Concurrent polling gave different timings. App latency remains unmeasured. Both clients passed the observed readability, interaction, recovery and reconnect checks. The user waived remaining untested client scenarios. Publish these limitations.

## Delivery and rollback safeguards

Use the existing PR and merge commit convention. Require regression tests, a clean-server install and a reversible upgrade from f5336e4 before merge. Use an annotated tag on the fetched merge commit. Prefer the GitHub source archive over a second repackaged distribution to keep code, tests and documentation together. Download it from the published release, compare files with the tag and repeat smoke and viewer checks before deployment.

The verified local target is the existing rexpad module on Linux Rex API 69. Preserve its registration name and config bytes, install the management command on PATH and update only changed module bytes. Back up previous files and modes privately. Stop on unexpected target changes. Use only synthetic data for verification. A failed upgrade must restore previous files, remove only a newly installed command and verify the original viewer. Avoid restarting the shared server or changing unrelated panes. Reload can clear transient scroll and search state.

## Acceptance

Verify the remote release, tag target, installed file hashes, synthetic show, active row, percentage, search, live update and hide, original pane identities and cleanup. Retain rollback files. Record evidence and gaps. Do not remove a branch until its tip is preserved, no other open PR or worktree needs it and remote deletion is guarded against new commits.
