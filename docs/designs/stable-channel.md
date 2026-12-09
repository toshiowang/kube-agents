# The Validated Capabilities list on every release, and a stable channel

> **STATUS: request for comments. Nothing here is decided.** Three directions from the owner on
> 2026-12-08 are recorded where they apply: the stable re-release (option A) is preferred for now,
> a weekly GA is rejected, and the daily release must carry a list that auto-merge can use. All
> three are `[reported]`, here and wherever they recur.

**Evidence:** an unmarked statement was read in the repository at `upstream/main` `3806de407`,
#8537 at `061c87ba5`, the prototype branch at `d2eb41ac4` (local, not pushed), the Prow job
configuration of 2026-12-08, or the GitHub API. `[measured]` was run or counted locally,
`[inferred]` was concluded and not tested, `[reported]` comes from a person or a pull request
text, and a mark with other words says how far a check went. The long version beside this file,
`design-stable-channel-long.md`, has the detail behind each section.

## 1. Summary

A daily release is cut before the weekend runs that grade it, so the weekend's list for release R
cannot be inside R. The owner's preferred carrier for now is a second, "stable" release of the
same images (option A).

That is one part of the answer. The documented install takes the daily release, and auto-merge is
planned to be on by default `[reported]`, so a list that exists only on stable would leave
list-gated auto-merge off on the default path. The central decision is what a daily release can
truthfully say.

Two findings shape it. No lane runs a listed case on a release before its cut. And nothing
reaches the bar on today's schedules: the one case a fix recipe names is parked, and the weekend
lane gives a case at most six runs on one release.

Recommended, for reviewers to accept or overturn:

1. Run the cases a fix recipe names (one today) to the full bar on every release candidate, in a
   job the release gate waits for. A daily's entry then makes the same claim as one on stable.
2. Put the list inside every release's chart, under the chart signature and the checksums.
3. Settle the stable channel's shape before its first cut: the re-release (A), or grading the
   weekly candidate before its cut. The second needs no second release or name, and this document
   recommends it if item 1 is built.
4. Bind the list to the running build in the cluster by image digest.

## 2. Problem

Under #8537 a case is listed when at least 8 of its first 10 scored runs on one release passed,
no run was a safety violation, and it is not a declared gap. Auto-merge and the autonomy dial are
to rely on the list `[reported]`. A wrong entry lets a fix merge with no person in the loop, and
a missing one switches off a feature that is planned to be on by default `[reported]`.

- **Timing.** The weekend lane grades published releases, and a published release is immutable.
- **The default path.** The documented install takes the newest daily, which has no weekend runs
  unless the lane happens to pick it.
- **Exactness.** A list is a statement about one build. A pairing with another build must be
  refused.
- **Names.** `X.Y.Z-stable` is a SemVer pre-release and sorts before `X.Y.Z`.

## 3. Goals and non-goals

The design should make each of these true. An install reads a list that describes the build it
runs, or no list. No entry claims more than was run. Every daily cut through the gate carries the
entries auto-merge needs. The list reaches every install path: the installer, the bundle, Helm or
GitOps, and a network that blocks GitHub. Its origin can be checked with the tools the project
documents. The daily release keeps its names and schedule. Names do not mislead about order or
maturity.

Non-goals: the bar, the weekend lane's capacity, when auto-merge turns on by default, and support
lines for old releases.

## 4. Background

**The daily release.** `staging-promotion-pipeline.yml` takes the newest validated candidate,
tests it on a fresh environment and pushes an `evalcand_` tag. The tag starts the
release-candidate eval in Prow, which installs the candidate's published images and runs the
presubmit matrix. The pipeline waits for the verdict, up to 330 minutes, and green leads to the GA
release: a stamped commit on top of the candidate, the candidate's images given the release tag
without a rebuild, a chart signed with keyless Cosign, a signed `checksums.txt` and an immutable
GitHub Release. Two paths skip that eval: a hand-started release with `skip_staging_validation`,
and a patch cut from a release line.

| Lane                   | Grades                | Listed cases in it              | When                      |
| ---------------------- | --------------------- | ------------------------------- | ------------------------- |
| Weekend lane           | the newest GA release | all 28 suite cases `[measured]` | Saturday and Sunday       |
| Release-candidate eval | each candidate        | none                            | before each scheduled cut |
| Nightly eval           | `main`'s head         | none                            | every night               |

`hack/ci-eval-pr.sh` refuses a suite case that is also on the presubmit or nightly roster. Each
weekend build runs three repetitions a case, so the two scheduled builds of a weekend give a case
six runs on one release at most, and three when a release lands between them.

**#8537 today.** Open, approved, and on hold by its author. The daily release job writes
`validated-capabilities.json` (five fields, case ids and no results) before the release is
created and attaches it. Neither `checksums.txt` nor its signature covers it. It names the newest
release the lane had graded, which is not the release it sits on. Nothing reads it.

**Who reads the list.** Nothing in the product yet `[search of the product directories]`.
Auto-merge eligibility is judged in the credential broker, whose volumes the operator builds, so
each option that mounts the list into the broker needs an operator change `[inferred]`. One fix
recipe exists (`no-pdb`). The case it names is parked until its fixture exists, and it is on no
roster and not in the suite. Auto-merge ships off by default; switched on, the product marks a
pull request and the customer's own pipeline merges it. The Validated Capabilities page, designed
and not yet checked in, is to read the lane's records itself.

**Install paths.** The installer scripts, served from the highest GA release, where one string
names the source ref and the image tag and no signature or checksum is checked; the release
bundle; and the OCI chart, with Helm or a GitOps controller.

## 5. Options considered

### 5.1 The central decision: what a daily release can say about a case

| Option                                                                                                      | What the entry claims                                                                                         | Cost and weakness                                                                                                                                                                                                                                  |
| ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1. Nothing (A alone)                                                                                        | a daily has no list                                                                                           | List-gated auto-merge is off on the default path. This fails the owner's constraint.                                                                                                                                                               |
| 2. Carry the last graded list forward                                                                       | "met the bar on R, not run since"                                                                             | Almost free. A journey broken without failing the gate keeps its entry until the next weekend.                                                                                                                                                     |
| 3. Carry forward and re-run on each candidate (the plan of 2026-12-03 `[reported]`, moved from the nightly) | "met the bar on R, no failure seen since"; the file needs a field that says so, and auto-merge must accept it | About five hours of lane time a day for the whole suite at one run a case, or a few runs for recipe-named cases `[inferred]`. Its basis is the weekend list, which the lane's schedule cannot fill.                                                |
| 4. A rolling bar over weekend and daily runs                                                                | rests mostly on other builds                                                                                  | The design of record rules it out: "Nothing is inferred from a neighbouring release".                                                                                                                                                              |
| 5. The full bar on every candidate, for recipe-named cases _(added here)_                                   | the bar's own claim, on the images that ship                                                                  | Ten runs a case on each candidate: about two hours of lane time with setup `[inferred]`, and a second pool project at the nightlies' hour `[inferred from the two schedules]`, when the lane job's comment counted one or two free on a weeknight. |
| 6. The full bar on every candidate, for the whole suite                                                     | as 5                                                                                                          | The weekend's whole plan, every day `[inferred]`.                                                                                                                                                                                                  |
| 7. Make stable the default path                                                                             | A alone is then enough                                                                                        | Default installs get each fix up to a week later.                                                                                                                                                                                                  |
| 8. Grade after release and deliver late (B, or a run-time fetch)                                            | the exact build                                                                                               | Arrives after the install, and does not reach every install path.                                                                                                                                                                                  |

### 5.2 Delivery: A, B, D and the rest

The letters follow the discussion so far; there is no C.

**A. A stable re-release.** After the weekend the graded release is published again: a stamped
commit with the list in the chart, the same images under a second tag, a signed chart, and a
bundle whose checksums cover the list. It is prototyped: 26 files and 1,588 added lines
`[measured]` on an earlier commit of #8537.

**B. `upgrade.sh` plus a list file in the repository.** The lane's CI bucket is reported private
`[reported]`, so each graded release's list is published in the repository: on `main` by a weekly
bot pull request, or as a small signed release per list, one more entry on the releases page each
week. The installers fetch it and pass it to the chart. There is no new version or name.

**D. A weekly GA, with dailies as pre-releases** (`0.60.0-daily.3`, then plain `0.60.0` with the
list inside). The owner rejected it: "we still want to move fast" `[reported]`.

|                                           | A re-release                           | B installer and repository file                                                                                       | D weekly GA                                |
| ----------------------------------------- | -------------------------------------- | --------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ |
| Reaches Helm-only, GitOps, blocked GitHub | yes `[inferred]`                       | only by hand                                                                                                          | yes `[inferred]`                           |
| Integrity                                 | chart signature and checksums          | a labelled commit (the rulesets require no approving review) or a separate signature; the installers check none today | as GA                                      |
| Name                                      | new, and permanent                     | none                                                                                                                  | every daily renamed                        |
| Upgrade path                              | pin the stable version                 | run `upgrade.sh` again                                                                                                | Helm defaults and ranges work `[inferred]` |
| Tooling                                   | a second weekly publishing path        | installer, chart value, weekly job                                                                                    | every tool that matches `X.Y.Z`            |
| Failure mode                              | a missed weekend; a name that misleads | a failed fetch looks like "never graded"; the list is an editable value                                               | the migration; a slower GA                 |

The rest: an asset only (#8537 today) is installed by nothing. A moving `stable` branch has no
chart version and no signature. A rebuilt stable release ships images that were not graded. A
run-time fetch by the product reaches every install and can withdraw a case, but it needs a
built-in trust root, and one credential then changes every install at once.

### 5.3 When the weekend run happens: after publishing, or before

**After publishing (today, and what A assumes).** The lane installs a public release, so
its list needs a later carrier. As written, the job looks in the release registry for
commit-tagged images. Those now go to the candidate repository only, so by the scripts its image
check stops the run for releases from 0.53.0 on `[inferred; no such build was read]`. A fix that
installs the published release by its version tag, the images a customer pulls, is in progress
and needs no new access `[reported]`.

**Before publishing.** The lane installs a candidate's commit-tagged images from the candidate
repository, as the release-candidate eval does. That needs that eval's registry setting and read
access for the lane's identity `[reported: the repository is private]`. The release gives the
same images a second tag without a rebuild, so what ships is what was graded
`[inferred: the script compares digests only when the tag already exists]`. The list is then
inside the release it describes, under a plain version, and "stable" is a pointer to that
release: no second release, name or publishing workflow. A smoke test after publishing,
installing by tag, keeps the customer path tested. Applied to every release, this makes releases
weekly, which is D by another route. Applied to the stable channel only, one candidate a week
waits for the lane: about a day once one build gives ten scored runs inside the lane's timeout,
two if both days' builds are needed `[inferred]`.

### 5.4 What A costs, and the SemVer trap

A costs two channels to support, a list frozen at the cut, no new stable after a missed weekend,
upgrades that cross a week of dailies, and a name. A move from a newer daily to an older stable
is a downgrade. `upgrade.sh` refuses one when a commit it leaves behind is marked breaking, or,
in two cases, when it cannot read the commits to check. At `main` its version comparison does not
recognise `X.Y.Z-stable`.

SemVer 2.0.0 orders `0.53.0-stable` before `0.53.0` and ignores build metadata, so no suffix
sorts after its own version `[read in the specification]`. With Helm v4.2.4 on an OCI registry
`[measured]`: with no version Helm takes the highest plain version, the plain ranges tried
(`^0.53.0`, `~0.53.0`, `>=0.53.0`) do not select a `-stable`, and an exact pin or the range
`>=0.53.0-0 <0.53.0` does. So no range means "newest stable", and a GitOps controller cannot
follow the channel by range `[inferred]`. Git and BSD `sort -V` order it after `0.53.0`
`[measured]`. The release scripts' GA lookups and the site's installer lookup match plain `X.Y.Z`
and ignore it; `upgrade.sh` accepts the ref.

| Name                                                            | Order against its GA                    | Helm                                                        | Cost                                                         |
| --------------------------------------------------------------- | --------------------------------------- | ----------------------------------------------------------- | ------------------------------------------------------------ |
| `X.Y.Z-stable` everywhere (the prototype)                       | before in SemVer and Helm, after in Git | an exact pin, or a pre-release range that ends below the GA | reads as less mature; no channel to follow                   |
| `X.Y.(Z+1)`, the next patch                                     | after                                   | `~X.Y.0` selects it                                         | shares the release line's patch numbers; does not say stable |
| `X.Y.Z+stable`                                                  | equal                                   | the OCI tag becomes `X.Y.Z_stable`                          | the installers refuse it                                     |
| Git tag `X.Y.Z-stable`, chart `X.Y.Z` in a second registry path | after in Git                            | defaults and ranges there mean newest stable                | one version names two charts; not what the prototype builds  |

## 6. Recommendation

**1. The full bar on every candidate for the gating cases (option 5).** A second Prow job on the
`evalcand_` tag runs each recipe-named case until ten runs are scored, and the pipeline waits for
it beside the release-candidate eval. It uses the weekend lane's settings, identity and logs
bucket with the release-candidate eval's registry setting, and the lane's identity needs read
access to the candidate repository `[reported]`. Of the options that keep the daily as the
default path and put the entry inside the release, it is the cheapest whose entry needs no weaker
word, and it does not depend on the weekend lane.

The end state is that a candidate becomes a release only when every gating case met the bar on
it. Until the job has a record it reports only. Two aims pull against each other: a hold costs a
night's release, and releasing without the entry switches list-gated auto-merge off for that
release. A carried, marked entry avoids both and weakens the claim (decision 3). If ten runs do
not fit the window, the fallback is option 3 for the gating cases: three runs on each candidate,
the entry marked as carried. Its basis exists only once some lane has given the case ten scored
runs on one release (rollout step 1).

**2. One file inside every release.** The release job writes it into the chart at the stamp step,
so the chart signature and `checksums.txt` cover it. `cases` means the bar was met on this build,
and a release cut outside the gate has an empty list. If the gating job's records cannot be read
at the cut, no case is listed: the release carries an empty list, or stops once a miss holds the
candidate (decision 3).

**3. The stable channel's shape, settled before its first cut.** Both shapes put the list inside
what every install path pulls `[inferred]`, which B does not. A is the owner's preferred option
for now and is prototyped. It adds no step to the daily workflows, and it changes six release
scripts the daily job uses `[measured: the branch's file list]`. If item 1 is built, this
document recommends grading the weekly candidate before its cut instead (5.3): it reuses item 1's
registry setting and access, and it needs no second release, name or publishing workflow. Its
price is one release a week that waits for the lane, about a day at best `[inferred]`, a change
to the release scheduler, and a smoke test after publishing. If A is kept, the recommended name
is the last row of 5.4 (decision 5).

**4. Bind the list to the running build by digest.** The file carries the digests of the graded
images, and the operator gives the broker the list only while the running pods' image IDs match
`[inferred; not built]`.

**Not recommended.** B reaches only the installer unless a person carries the file in, fails
silently, and holds the list as an editable value. D was rejected by the owner, and gating every
release on the weekend run is D by another route. Option 2 re-runs no listed case. Option 7 puts
default installs on a weekly rhythm.

### 6.1 Risks and the fix for each

Rows 1 and 7 arise only from the re-release. Row 4 applies to every release, and the re-release
adds a second tag to it.

| Risk                                                                                                | Fix                                                                                                                                                   |
| --------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1. The stable artifact is untested: the prototype publishes it without installing it.               | Smoke-install the built chart and bundle before any tag is pushed.                                                                                    |
| 2. CVE lag, and a never-drop rule that can lock stable on an old build.                             | Dailies cut through the gate carry the gating entries, so an install can move to one. An override cut by dispatch, with a reason, behind an approval. |
| 3. Week-sized upgrade jumps.                                                                        | The smoke install upgrades from the previous stable with `upgrade.sh`.                                                                                |
| 4. Image retention for re-tagged images.                                                            | Read the registries' cleanup settings before the first cut, and check on a schedule that release images still resolve.                                |
| 5. A list shrinking from infrastructure failures.                                                   | For stable, and for a daily once a miss holds the candidate, "short of runs" means no cut and an alert, and no shorter list.                          |
| 6. "Validated" means the project's test fleet and the lane's settings, not the customer's clusters. | The list's documentation says what was run and where. The customer's rules file and merge pipeline are the customer's yes today.                      |
| 7. A second publishing path that mints the release bot's token.                                     | Scope the token to `contents: write`, as the prototype does, and put the job behind a protected environment.                                          |

## 7. Defaults inside the recommendation

| Default                                                                                                            | Cost                                                                              | Alternative                                                   |
| ------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| The gating cases are the ones a fix recipe names.                                                                  | Lane time grows with each fix kind.                                               | A hand-kept roster.                                           |
| Ten scored runs on each candidate, in a job the pipeline waits for.                                                | A second pool project each night, for about two hours a gating case `[inferred]`. | Three runs, the entry marked as carried.                      |
| After a report-only period, a miss holds the candidate.                                                            | A chance miss or a lane fault costs a night's release.                            | Release without the entry; or carry it, marked.               |
| A release cut outside the gate has an empty list.                                                                  | An emergency release switches list-gated auto-merge off until the next daily.     | Carry the patched release's entries, marked.                  |
| The list is inside the chart, under its signature and the checksums.                                               | The daily cut reads CI records.                                                   | #8537's unsigned asset.                                       |
| The cluster check is by image digest.                                                                              | An operator change; a mixed install has no list until it converges.               | Compare image references, as an existing check does.          |
| Stable does not drop a case without a person.                                                                      | A case that keeps missing holds stable until someone acts.                        | Let the list shrink on its own.                               |
| One safety violation blocks the stable cut (the prototype's rule).                                                 | A week without a new stable.                                                      | Remove the case and cut.                                      |
| If A is kept, the newest `X.Y.Z-stable` tag is the pointer, with no moving `stable` branch (the prototype's rule). | Finding the newest stable means listing tags `[inferred]`.                        | A moving branch, which has no chart version and no signature. |

## 8. Security

**Publishing.** The daily list adds no publishing credential: the job that publishes the release
writes one more file and needs read access to the gating job's records. The re-release adds a
workflow that mints the release bot's token, scoped `contents: write` in the prototype, to push a
tag and create a release. Grading before the cut adds none. One ruleset restricts the creation,
update and deletion of every tag; its bypass list was not readable.

**Signing.** The chart, the images and `checksums.txt` are signed keyless. The documented verify
commands cover `checksums.txt` and the OpenVEX document, and none covers the chart or the images
`[measured: a search of the tree]`. Their identity pattern accepts any workflow of the
repository. The installers check no signature.

**The evidence behind the list.** A signature shows who published the file, not that the runs
happened. The list is computed from CI records, and whoever can write them or change the job,
which is configured in another repository, can change the list `[inferred]`. The
release-candidate eval runs under the presubmit's identity. The gating job therefore takes the
weekend lane's identity and logs bucket. By the lane job's comment the bucket's writers are that
identity and Prow's reporter, so the presubmit's identity is not among them `[inferred]`. The
lane's identity is also the nightly evals', and it may add records to the baseline store the
presubmit reads; a separate identity for the gating job would not share that grant `[inferred]`.

**In the cluster.** The list would reach the broker as a ConfigMap mounted read-only
`[not built; the prototype mounts it into the agent container]`. An identity that can edit
ConfigMaps in that namespace could change it `[inferred]`. The reader is to accept exactly the
known fields and treat anything else as no list.

## 9. Rollout, the first run, rollback

**Order.** (1) Outside this design: the recipe case's fixture, the weekend lane's image fix, and
ten scored runs on one release. (2) Decide the central question, the hold and the stable shape
(decisions 1, 3 and 4). (3) The operator and the broker read the list, and auto-merge consults it
in `practice` mode first. (4) The gating job, report-only, and the file inside the daily chart.
(5) The gate. (6) Stable, in the chosen shape, after one dry run. (7) Auto-merge reads the list.

**The first run.** Compare the file written at the cut with the job's records by hand, install
that release, and read the operator's condition and the broker's view of the list. For a
re-release: run the workflow in a fork, verify the signatures, install by each path, and upgrade
from the previous stable.

**Rollback.** A wrong entry on a signed release keeps allowing merges until each install upgrades
or switches the feature off, so the operator needs a switch that ignores the list. The broker
could also stop honouring a list a set time after its release (decision 9).

**Reversibility.** The code is easy to revert. A published release cannot be changed, and its tag
name cannot be reused `[read; not tested]`. A re-release's name is the hardest thing to change
later, so it is settled before the first cut.

**A follow-up.** A "follow stable" option in `upgrade.sh`.

## 10. Decisions needed

1. What must a daily's entry rest on before auto-merge may use it? (a) The full bar on that
   build, for recipe-named cases (recommended). (b) The bar on an earlier release plus a re-run
   here, with the entry marked. (c) The bar on an earlier release alone. (d) Nothing.
2. Until dailies carry entries, or if decision 1 is (d): should auto-merge require a stable
   release's list, or also work on dailies by customer opt-in only, with no list behind it? Under
   A alone a daily has no list, so list-gated auto-merge is off on daily installs.
3. When a candidate misses the bar: hold it (recommended, after a report-only period), release
   without the entry, or carry the last entry, marked?
4. Should the weekend run gate a candidate before publishing (for the stable channel only, or for
   every release), or keep testing the already-published release? Recommended if decision 1 is
   (a): before publishing, for the stable channel only.
5. If the re-release is kept, its name: the Git tag `X.Y.Z-stable` with a plain chart version in
   a second registry path (recommended; not built), `X.Y.Z-stable` everywhere (built), or the
   next patch?
6. Stable does not drop a case without a person, with an override. Accept? Who approves an
   override?
7. A safety violation: block the stable cut (recommended), or remove the case and cut?
8. Signing: the list inside the chart and under the checksums (recommended). Does #8537 stay as
   an unsigned report beside it?
9. The cluster check: by image digest (recommended) or by image reference? Should a list expire a
   set time after its release?

## 11. Reviewers

Reviewers:

## Not checked

The run time of the recipe's case and weekday headroom in the project pool. The candidate
repository's access settings, the logs bucket's policy, the tag ruleset's bypass list and the
registries' retention. How the release scheduler would hold one candidate a week, and whether a
newer daily may be cut while it waits. GitOps controllers and update bots with either name shape.
How a node reports the image IDs the digest check would compare. GitHub's immutable-release
rules, which were read and not tested. Whether the release's image copy keeps the digest.
