# scripts usage

This directory provides a script that commits and pushes to GitHub automatically:

- `git-sync.ps1`

## 1. What the script does

`git-sync.ps1` performs the following steps:

1. Check that the current directory is inside a Git repository
2. `git add -A`
3. Check whether there are changes (exit if none)
4. Check the staging area for oversized files (blocks `>=100MB` by default)
5. `git commit -m "<your commit message>"`
6. `git push origin <current branch>`

## 2. Daily use (recommended)

From the project root:

```powershell
git sync
```

Notes:

- `git sync` is a preconfigured Git alias
- It calls `scripts/git-sync.ps1` to commit and push automatically
- It prompts for a "commit message"; press Enter after typing to continue

You can also pass the message directly (optional):

```powershell
git sync "update description"
```

## 3. Common parameters

- `-PullFirst`: run `git pull --rebase origin <current branch>` before committing
- `-NoPush`: commit only, do not push
- `-MaxFileSizeMB`: set the large-file block threshold (default `100`)

Examples:

```powershell
# Commit only, no push
git sync "temporary commit" -NoPush

# Pull once before committing
git sync "local changes" -PullFirst

# Raise the block threshold to 120MB (not recommended beyond GitHub's limit)
git sync "update" -MaxFileSizeMB 120
```

## 4. Calling without the alias

If you do not want to use the alias, run the script directly:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts/git-sync.ps1 "update description"
```

## 5. First clone on a new machine

When you clone the repository on a new computer, configure the alias once:

```powershell
git config alias.sync "!pwsh -NoProfile -ExecutionPolicy Bypass -File scripts/git-sync.ps1"
```

Then continue using:

```powershell
git sync "update description"
```

## 6. Common messages

- "Nothing to commit": no files changed, which is normal.
- Large-file block: move large files such as model weights out of the commit, or add them to `.gitignore`.
- Push authentication failure: make sure a working GitHub SSH key is configured on this machine.
