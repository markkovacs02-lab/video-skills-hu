#!/usr/bin/env bash
# Admission gate for heavy jobs: one at a time, memory floor, cgroup cap.
# Thin wrapper; the logic and the full usage text live in heavy-job-gate.py,
# the guide in docs/heavy-job-gate.md. Ported from upstream Marveen (f1e95e76).
#   heavy-job-gate.sh [--min-mb N] [--max-mem 2G] [--swap-max 256M] [--wait-sec S] [--label TEXT] [--allow-uncapped] [--require-cap] [--max-sec N] [--agent NAME] -- <command...>
# Gate exit codes: 64 usage, 73 lock busy / older jobs still queued, 74 lock file
# or FIFO queue unusable, 75 memory floor not met or unreadable, 76 job stopped
# after --max-sec, 77 no verified capped scope (only with --require-cap or
# HEAVY_JOB_ALLOW_UNCAPPED=0), 128+signo if signalled while queued or waiting
# for memory;
# otherwise the command's own code.
#
# Nexus defaults (each only when the variable is unset; a flag still wins):
#   HEAVY_JOB_MIN_GB=8           free-RAM floor in GB -> HEAVY_JOB_MIN_MB=8192
#                                (HEAVY_JOB_MIN_MB, if set, wins over it)
#   HEAVY_JOB_MAX_MEM=7G         per-job memory cap (7G + 500M reserve stays
#                                under the 8 GB floor; pass --max-mem for more)
#   HEAVY_JOB_ALLOW_UNCAPPED=1   no verified systemd --user memory cap -> run
#                                plain (logged + warned) instead of refusing 77
# HEAVY_JOB_NEXUS_DEFAULTS=0 skips all three (upstream behaviour; the ported
# upstream test suite runs that way).
if [ "${HEAVY_JOB_NEXUS_DEFAULTS:-1}" != "0" ]; then
  if [ -z "${HEAVY_JOB_MIN_MB:-}" ]; then
    _gb="${HEAVY_JOB_MIN_GB:-8}"
    case "$_gb" in
      ''|*[!0-9]*) echo "heavy-job-gate: HEAVY_JOB_MIN_GB must be a whole number of GB" >&2; exit 64 ;;
    esac
    export HEAVY_JOB_MIN_MB=$((_gb * 1024))
  fi
  export HEAVY_JOB_MAX_MEM="${HEAVY_JOB_MAX_MEM:-7G}"
  export HEAVY_JOB_ALLOW_UNCAPPED="${HEAVY_JOB_ALLOW_UNCAPPED:-1}"
fi
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/heavy-job-gate.py" "$@"
