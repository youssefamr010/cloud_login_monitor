# Project status vs. the CET322 course project document

**Update 18 Dec 2026:** Stages 1 to 4 were run on the team VM and all four columns of Table 7 are measured (README section 9). Remaining: missing screenshots (S01, S02, S04, clean S18, S19), GitHub push, contribution statement, backup video, and the technical report (D4).

Legend: DONE = in the repo and checked. YOU = needs the team on the real VM / machine. EVIDENCE = needs screenshots or output files in `evidence/`.

## Requirements (Section 3 of the project document)

| Req. | What the document asks | Repo state | Remaining |
|---|---|---|---|
| Stage 1 | Ubuntu VM on VirtualBox, service through Nginx, opens in host browser, data store on same VM, written steps | DONE: `deploy/*`, `docs/vm-install.md` | YOU: confirm the VM is **Ubuntu Server** (the document says Ubuntu; the notes mention Kali/Debian). EVIDENCE: screenshots S01-S06 |
| Stage 2 | Dockerfile, app + data store as two containers on one Docker network, data in a volume | DONE: `Dockerfile`, commands in README | EVIDENCE: screenshots S07-S10 |
| Stage 3 | minikube, Deployment with 2 replicas + Service, self-healing, scaling 2 to 4 with one command, YAML in repo | DONE: `k8s/stage3/*` (validated as YAML) | YOU: run it. EVIDENCE: S11-S16 |
| Stage 4 | DB on VM, app on K8s using the VM IP, diagram + explanation, data survives Pod deletion | DONE: `k8s/stage4/app.yaml`, diagram in README | YOU: set VM IP, run it. EVIDENCE: S17-S20 |
| Table 7 | 5 measures x 4 models | VM and Containers columns filled | YOU: Kubernetes and Hybrid columns (`scripts/measure.sh`). Re-measure VM idle memory (see note below) |
| Conclusion | When each model fits | Placeholder in `docs/measurements.md` | Write after measurements (I will draft it from your numbers) |

## Deliverables (Section 7)

| No. | Deliverable | State |
|---|---|---|
| D1 | Proposal (1 page) | DONE: `docs/proposal.md` |
| D2 | Checkpoints 1-3 | Live with the TA (Weeks 10-12): use `docs/RUNBOOK.md` |
| D3 | Git repository + README | DONE once pushed; push after the final edits |
| D4 | Technical report, max 8 pages, structure in 7.2 | NOT STARTED: I will build it from your screenshots and numbers |
| D5 | Demo (10 min + 5 min questions) | Slides exist (`docs/presentation.*`); update with final numbers |
| D6 | Backup video, about 3 min | YOU: record, script in `docs/video-script.md` |
| D7 | Contribution statement + peer evaluation | `docs/contributions.md` is EMPTY: team must fill in honestly |

## Fixed in this review

1. `scripts/verify.sh` step 3 passed if the username appeared **anywhere** on `/admin` (even in the plain history), so it did not prove the flagging works. It now requires the user in the *Suspicious accounts* list. Tested against a real PostgreSQL.
2. Stage 4 database rule in the docs opened PostgreSQL to `0.0.0.0/0`. It now allows only the minikube and Docker subnets.
3. Added `scripts/measure.sh` (3 timed runs and the average), `scripts/collect-evidence.sh` (saves command output as text evidence) and the `evidence/` folder.

## Checked and working

Tested the app against a real PostgreSQL 16: `/health` returns 200; 5 failures in a row flag an account; 4 failures do not; a successful login resets the streak; the demo login works.

Not tested here (no Docker daemon, VM or cluster in my environment): the Docker build, the VM install, minikube. These are the steps in the runbook.

## Things to be aware of

- **VM idle memory (2330 MiB) is not comparable** with the container figure (42 MiB): it is the whole guest OS, while the container figure is only app + db. The report must say so, or measure the VM's app processes too (command in the runbook, Phase 5).
- **Report and README must declare AI use** (Section 9 of the document), and every member must be able to explain the project.
- The demo password `postgres` is a course placeholder; keep it out of any real system.
- If the cluster runs **inside the VM**, agree this with the teaching assistant (Section 3, accepted alternative).
