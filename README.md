# moz-tools

Small helpers for working on Firefox and Thunderbird. Every tool works from anywhere inside a Firefox checkout, in the Firefox repo itself or in its nested `comm/` repo, and refuses to run outside of one. Run a tool with `--help` for details.

Install by symlinking the scripts into a folder on your `PATH`:

```sh
ln -s "$PWD/moz-config/moz-config" ~/.local/bin/moz-config
ln -s "$PWD/moz-pull/moz-pull" ~/.local/bin/moz-pull
ln -s "$PWD/moz-try/moz-try" ~/.local/bin/moz-try
ln -s "$PWD/moz-worktree/moz-worktree" ~/.local/bin/moz-worktree
```

## moz-config

Pick a mozconfig template from a menu and copy it to the root of the checkout, or to `$MOZCONFIG` if set. The templates are the `configs/mozconfig-*` files.

## moz-pull

Update the Firefox repo and the nested `comm/` repo to the tip of their upstream branch, with your local commits rebased on top. The upstream branch (main, beta, release or esrNNN) is detected from the history of the checked out work. Uncommitted changes are autostashed, and on conflicts the rebase is aborted. A repo with an unfinished rebase, merge, cherry-pick or revert is skipped. `-n` only fetches and reports.

## moz-try

Push the checkout to try via `mach try`. Pick the tasks in the web interface, from a preset in `presets/`, or from `--target`, `--type` and `--tests` arguments. The mozconfig decides whether it goes to the Thunderbird or the Firefox try server. `--sequential` pushes a stack of patches one by one (1, then 1-2, ..., then 1-N), and `--no-push` only shows the selection.

## moz-worktree

List, create and delete worktrees of a Firefox checkout and its nested `comm/` checkout. A worktree is an additional checkout with its own files and its own objdir, so you can review a patch or start on another bug there without touching your ongoing work: no stashing, no branch switching, and all parallel checkouts can build and run tests at the same time. They all share the repository of the original checkout, so all branches and commits are available in each of them.

`moz-worktree <name>` creates `<name>` next to the checkout you are in. The Firefox repo, and the nested `comm/` repo if the checkout has one, start detached at the tip of their upstream branch (main, beta, release or esrNNN). With `moz-worktree <name> -b` (or `--create-branch`), the repo you called it from (Firefox or `comm/`) gets the branch `<name>` instead. `mozconfig` is copied over (an absolute `$MOZCONFIG` is shared instead). `moz-worktree -d <name>` deletes a worktree, but refuses while it has uncommitted changes, unless you add `-f`.

To review a revision, create a worktree and run `moz-phab patch D123456` in it. A plain `moz-phab patch` in the checkout you are working in switches its branch: your uncommitted changes have to be stashed first, and running builds, tests or any other analysis of the code break, because the files change under them. In its own worktree, the revision gets its own checkout and your work is not touched.

## git setup

Recommended git settings and the `git wip` command: [jobisoft.github.io/moz-tools/git-setup.html](https://jobisoft.github.io/moz-tools/git-setup.html)
