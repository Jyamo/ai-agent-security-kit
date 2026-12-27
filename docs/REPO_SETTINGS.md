# Repository settings

These settings belong to GitHub, not to the files in this repository. **CI can't check them**, so this page says
what they should be. Someone with admin access has to switch them on.

On GitHub Free, the ruleset is only available for public repositories.

## Ruleset for `main`

**Settings → Rules → Rulesets**

| Setting | Value | Why |
|---|---|---|
| Enforcement | Active | A ruleset that is disabled protects nothing |
| Target | The default branch | |
| Bypass list | Empty | The rules apply to the owner too |
| Require a pull request | On, with **0 approvals** | Every change goes through CI. There is one maintainer, and nobody can approve their own pull request |
| Require status checks | `all-green`, from GitHub Actions | It fails unless every other job succeeded, so it is the only one to require |
| Block force pushes | On | The history can't be rewritten |
| Restrict deletions | On | The branch can't be deleted |

**What this doesn't do:** with 0 approvals, nothing makes sure that a second person reads a change. When there is a
second maintainer, require one approval and a review from code owners.

## Security features

| Setting | Value | Why |
|---|---|---|
| Private vulnerability reporting | On | [`SECURITY.md`](../SECURITY.md) sends people there |
| Secret scanning, with push protection | On | It can stop a known kind of secret before it is pushed. Gitleaks in CI only finds it afterwards |
| CodeQL, default setup | On | It looks for common mistakes in the code. The tests here only cover the threats on the list |

## Actions

| Setting | Value | Why |
|---|---|---|
| Approval for workflow runs from forks | Required for all outside contributors | Nobody can use the runners without being looked at first |
| Workflow permissions | Read repository contents | The default for a workflow that forgets to ask for less |

## Key for the real-model evaluation

Only needed to run the [evaluation](testing-limits.md#on-github).

- Keep the key as a secret of the environment `real-model-evals`, and let only the branch `main` use it.
- **Never save it as a repository secret.** A workflow on any branch could read it there.
