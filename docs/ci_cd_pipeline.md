# Public CI and release

The public workflow uses a read-only GitHub token, pinned setup actions, and a
CPU environment. It runs Ruff, the synthetic API and security regressions,
frontend lint, TypeScript, unit tests and build. It audits Python and npm
dependencies, scans tracked history for exposed credentials, builds the
allowlisted image, checks image exclusions, and runs the local container smoke.

CUDA and private research checks run only in the authorized local workstation.
The workflow uploads no research data. Publishing the Render preview requires
reviewing the GitHub run and manually applying the Free blueprint.
