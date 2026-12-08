# Main branch protection

The repository owner or an administrator should configure this rule in GitHub. It cannot be enabled from a workflow file.

1. Open the `campus-route` repository on GitHub.
2. Select **Settings** → **Branches** (or **Rules** → **Rulesets**, depending on the repository interface).
3. Add a rule or ruleset that targets the `main` branch.
4. Require a pull request before merging.
5. Require at least one approval if the team has enough active reviewers.
6. Require the CI status checks to pass before merging. Select the workflow check after it has completed successfully at least once; its displayed check name may differ from the job names.
7. Require conversation resolution before merging, if available.
8. Save the rule and verify that it applies to `main`.

Do not enable a required status check before the workflow has run successfully, because GitHub may not offer the check name until it has appeared on a commit. The team should use pull requests rather than pushing directly to `main` once protection is active.
