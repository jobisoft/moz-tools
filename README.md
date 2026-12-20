# moz-tools

Small helpers for working on Firefox and Thunderbird.

| Tool | What it does |
| --- | --- |
| [moz-config](#moz-config) | Pick a mozconfig template from a menu |
| [moz-pull](#moz-pull) | Rebase Firefox and `comm/` onto the tip of their upstream branch |
| [moz-try](#moz-try) | Push to try, from the web interface, a preset or arguments |
| [moz-worktree](#moz-worktree) | List, create and delete parallel checkouts |

Every tool works from anywhere inside a Firefox checkout or one of its worktrees, in the Firefox repo itself or in its nested `comm/` repo, and refuses to run outside of one. Run a tool with `--help` for all details.

## Installation

The tools need Python 3 and git, nothing else. Clone this repo and symlink the scripts into a folder on your `PATH`:

```sh
git clone https://github.com/jobisoft/moz-tools.git
cd moz-tools
ln -s "$PWD/moz-config/moz-config" ~/.local/bin/moz-config
ln -s "$PWD/moz-pull/moz-pull" ~/.local/bin/moz-pull
ln -s "$PWD/moz-try/moz-try" ~/.local/bin/moz-try
ln -s "$PWD/moz-worktree/moz-worktree" ~/.local/bin/moz-worktree
```

Use symlinks, not copies: the scripts find the shared `moztools.py`, the mozconfig templates and the try presets next to their real location.

## moz-config

Pick a mozconfig template from a menu and copy it to the root of the checkout, or to `$MOZCONFIG` if set. The templates are the `configs/mozconfig-*` files. Each is listed by the name in its `# name: ...` line, so you can add your own. The template the current mozconfig is an exact copy of is marked with `>`, and the current mozconfig is shown below the menu. Type the number, ESC aborts.

```
$ moz-config
Checkout: /home/john/Mozilla/source/main

> 1) Thunderbird, opt, artifact                    [mozconfig-normal-artifact]
  2) Thunderbird, opt                              [mozconfig-normal]
  3) Thunderbird, debug, artifact                  [mozconfig-debug-artifact]
  4) Thunderbird, debug                            [mozconfig-debug]
  5) Firefox, opt, artifact                        [mozconfig-firefox-normal-artifact]
  6) Firefox, opt                                  [mozconfig-firefox-normal]

Current /home/john/Mozilla/source/main/mozconfig:
------------------------------------------------------------
# name: Thunderbird, opt, artifact
ac_add_options --enable-project=comm/mail
mk_add_options MOZ_OBJDIR=obj-normal-artifact
mk_add_options AUTOCLOBBER=1
ac_add_options --enable-artifact-builds
------------------------------------------------------------

Select 1-6 (ESC to abort):
```

## moz-pull

Update the Firefox repo and the nested `comm/` repo to the tip of their upstream branch, with your local commits rebased on top. No branch is switched.

- The upstream branch (main, beta, release or esrNNN) is detected from the history of the checked out work.
- Uncommitted changes are autostashed.
- On conflicts the rebase is aborted and that repo is left unchanged.
- A repo with an unfinished rebase, merge, cherry-pick or revert is skipped.

```sh
moz-pull       # update both repos
moz-pull -n    # dry run: only fetch and report, change nothing
```

## moz-try

Push the checkout to try via `mach try`. The mozconfig decides whether it goes to the Thunderbird or the Firefox try server. The working directory must be clean (untracked files are fine).

Pick the tasks from a menu: in the web interface, from a preset in `presets/`, or from `--target`, `--type` and `--tests` arguments. A preset is a file with `target:`, `type:` and `tests:` lines. The preset `default` is required: everything not set by the arguments or the chosen preset is taken from it.

```sh
moz-try                          # menu only
moz-try --tests bct2,X5          # last menu entry: just these test chunks
moz-try --tests X5 --no-push     # show what mach would select, push nothing
moz-try --sequential             # push a stack of patches one by one: 1, then 1-2, ..., then 1-N
```

```
$ moz-try --tests bct2,X5
Checkout:   /home/john/Mozilla/source/main
Try server: Thunderbird
Branch:     bug-2027528-drag-api

  1) select tasks via web interface
  2) default
       target: linux64 macosx64 win64
       type:   debug opt
       tests:  mochitest-thunderbird xpcshell
  3) from arguments
       target: linux64 macosx64 win64
       type:   debug opt
       tests:  bct2 X5

Select 1-3 (ESC to abort):
```

## moz-worktree

List, create and delete worktrees of a Firefox checkout and its nested `comm/` checkout. A worktree is an additional checkout with its own files and its own objdir, so you can review a patch or start on another bug there without touching your ongoing work: no stashing, no branch switching, and all parallel checkouts can build and run tests at the same time. They all share the repository of the original checkout, so all branches and commits are available in each of them.

```sh
moz-worktree               # list all worktrees, their branches and how far behind they are
moz-worktree <name>        # create <name> next to the checkout you are in
moz-worktree <name> -b     # same, with the branch <name>
moz-worktree -d <name>     # delete a worktree
moz-worktree -d <name> -f  # delete it even with uncommitted changes
```

- A new worktree starts detached at the tip of the upstream branch (main, beta, release or esrNNN), in the Firefox repo and in `comm/` if the checkout has one. With `-b` (or `--create-branch`), the repo you called it from (Firefox or `comm/`) gets the branch `<name>` instead.
- `mozconfig` is copied over (an absolute `$MOZCONFIG` is shared instead).
- Deleting also removes the worktree's mach state in `~/.mozbuild/srcdirs/`. Branches are never deleted: they belong to the shared repository.

### Reviewing a revision

Create a worktree and run `moz-phab patch D123456` in it:

```sh
moz-worktree review
cd ../review/comm      # or ../review for a Firefox patch
moz-phab patch D123456
```

A plain `moz-phab patch` in the checkout you are working in switches its branch: your uncommitted changes have to be stashed first, and running builds, tests or any other analysis of the code break, because the files change under them. In its own worktree, the revision gets its own checkout and your work is not touched.

## git setup

Recommended git settings and the `git wip` command: [jobisoft.github.io/moz-tools/git-setup.html](https://jobisoft.github.io/moz-tools/git-setup.html)
