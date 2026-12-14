# Advisor

## Live advisor package

`apps/advisor-live/` is the standing advisor: daemon + prompt plugin + targets config + tests, MIT. It ships with its own installer (`apps/advisor-live/install.sh`) and is wired into bootstrap via `deploy/bin/advisor_ensure.sh` and cron. Cores: state-gated (no change, no call), UNCHANGED never wipes last advice, pre_sync keeps gates fresh.
