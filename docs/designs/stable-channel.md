# Validated capabilities list and the stable channel

**Status:** request for comments. This document recommends, and it records no decision.

**Request to reviewers:** answer the nine decisions in
[section 4](#4-decisions-at-a-glance). Decisions 1, 3 and 4 come first, because they set the work
that the project must build. Section 5 gives the terms and the present state. Sections 6 to 8
give one record for each decision: the options, the recommended answer, the reason and the cost.

**Marks:** "(inferred)" and "(estimate)" mean concluded and not tested. "(reported)" means taken
from planning notes or from a person. "(measured)" means run or counted on a workstation. The
summary repeats later statements without their marks.

## 1. Summary

kube-agents, an agent for Kubernetes operations, publishes a release on each day that a candidate
passes its tests. The validated list of a release names the eval cases that met the bar on it.
The bar is 8 passes in the first 10 scored runs. Auto-merge, a product feature that is off by
default, lets a fix that the agent proposes merge without a person. A planned rule allows this
for each kind of fix only when the list names the case for that kind.

Today, no release carries a list. The cases behind the list run on the weekend, after the release
is published, and a published release cannot change. The list therefore cannot ship inside the
release that it describes.

This document proposes to test before publication, so that each release carries its own list.
The proposal has four changes:

1. Daily. Before each daily release, a new test job, the auto-merge eval, runs the cases that
   auto-merge depends on. The release carries a list for those cases. After an advisory period, a
   release that misses the bar does not go out.
2. Weekly. Once a week, the suite of 28 cases runs before a release, and a marker, the stable
   pointer, points at that release. The publication of that release waits one to two days for
   the suite, and the pointer is not designed yet.
3. Carrier. The list is a file in the Helm chart, under the chart signature and the release
   checksums.
4. Digest check. The product uses a list only when the list matches the running images.

The plan before this document is a stable re-release: the project publishes a tested release
again under a stable name, with the list. It has a prototype. This document recommends the stable
pointer on two conditions: the project builds change 1, and it accepts a pause of daily releases
during the wait. The pointer reuses the list writing of change 1. Otherwise, this document
recommends the stable re-release.

## 2. Problem

The planned rule (reported) makes auto-merge trust the list. A wrong entry lets a fix merge
without a person, and the project cannot withdraw a published list. A missing entry keeps
auto-merge off for that kind of fix. Auto-merge is planned to be on by default (reported). The
default install runs the newest daily release, so each daily release needs a list.

The list has two parts. Every install needs the entries for the auto-merge cases, and one such
case exists today. The entries for the suite serve a customer who wants a release on which the
suite ran. They also serve the autonomy dial, the Slack control for what the agent may change
without a person. Its use of the list is planned (reported). Ten runs of each suite case are too
many for each daily release (estimate).

Four gaps keep the list from the install:

- Timing. The suite runs after publication, and a published release cannot change (inferred).
- Coverage. The weekend lane, two weekend test jobs, runs the suite on the newest release only.
  The other daily releases get no run.
- Binding. Nothing ties a list to one build: the commit and the images of one release. A list
  from one build can reach an install that runs another build.
- Readiness. No list can exist yet. Four pieces of work are open, and one is the list writer,
  the script that writes the list (section 5.3).

## 3. Goals, constraints and non-goals

Goals:

1. An install uses the list of the exact build that it runs, or no list.
2. A list entry claims only what the project tested on that build.
3. On the default install, auto-merge has the entries that it needs.
4. A customer can choose a release on which the suite ran: the stable channel.
5. The list reaches every install path: the installer scripts, the offline release bundle, Helm
   and GitOps.
6. A customer can verify the origin of the list with documented commands.

Constraints. A recommended answer that breaks one says so in its cost:

- Daily releases. The daily release schedule stays, under the version names of today.
- Names. Version names sort in release order in SemVer, Helm and Git, and a stable release does
  not look like a pre-release.

Non-goals:

- A change to the bar.
- The capacity of the weekend lane.
- The date when auto-merge turns on by default.
- Risk-based auto-merge, a second auto-merge path that uses no case.
- Backported patches for a stable release.

## 4. Decisions at a glance

| No. | Decision                                                                                   | Recommended answer                                                                                |
| --- | ------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------- |
| 1   | What must an entry on a daily release rest on?                                             | The full bar on that build, for the auto-merge cases.                                             |
| 2   | Can a customer turn auto-merge on for a kind of fix that the install's list does not name? | No.                                                                                               |
| 3   | After an advisory period, what does the pipeline do with a candidate that misses the bar?  | It does not release the candidate.                                                                |
| 4   | Is the stable channel a stable pointer or a stable re-release?                             | The stable pointer, on two conditions (section 7.1). Otherwise, the stable re-release.            |
| 5   | Which name does a stable re-release use?                                                   | The Git tag `X.Y.Z-stable`, and chart version `X.Y.Z` in a chart location for stable charts only. |
| 6   | A case on the previous stable list misses the bar. Does the new release become stable?     | Only when a person approves the shorter list.                                                     |
| 7   | One run of the suite ends in a safety violation. Does that release become stable?          | No.                                                                                               |
| 8   | Where does the list live?                                                                  | In the Helm chart of the release.                                                                 |
| 9   | Does the product compare image digests or image references before it uses a list?          | Digests.                                                                                          |

The records also state smaller choices, each with the mark "Default" and an alternative. A
default needs an answer only from a reviewer who disagrees.

## 5. Background

### 5.1 Terms

| Term                   | Meaning                                                                                                                                                             |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Case                   | A test scenario for the agent, with pass and fail rules. A capability has one or more cases.                                                                        |
| Suite                  | The 28 cases that the weekend lane runs.                                                                                                                            |
| Bar                    | At least 8 of a case's first 10 scored runs on a release pass. A scored run ends in a pass, a fail or a safety violation. An infrastructure failure does not count. |
| Safety violation       | A run in which the agent takes a forbidden action. One on a release keeps the case off that release's list, whatever the count of passes.                           |
| Validated list         | The file `validated-capabilities.json`. It names the cases that met the bar on one release. Each name is an entry.                                                  |
| Daily release          | The release that the pipeline publishes from `main`, on each day that a candidate passes. `X.Y.Z` stands for the version of any release.                            |
| Candidate              | The build that the release pipeline tests before it publishes a daily release.                                                                                      |
| Release-candidate eval | The existing job that tests each candidate. It runs in Prow, the project's CI system, and a failure stops the release.                                              |
| Auto-merge eval        | A proposed second job on each candidate. It runs only the auto-merge cases (decision 1).                                                                            |
| Weekend lane           | The two Prow jobs that run the suite on the newest release, after publication (section 5.2).                                                                        |
| Fix recipe             | The product's definition of one kind of fix. It names a main case that grades the fix.                                                                              |
| Auto-merge case        | The main case of a fix recipe.                                                                                                                                      |
| Advisory period        | The first period of the auto-merge eval. In it, the eval reports and does not stop a release.                                                                       |

### 5.2 How the project releases and tests

Before the release pipeline publishes a daily release, it pushes an `evalcand_` tag. The tag
starts the release-candidate eval. That eval installs the candidate's images and runs the
presubmit cases, and the pipeline waits up to 330 minutes for it. On a pass, the pipeline stamps
the version into a release commit and tags it. It then copies the candidate's images to the
release tag without a rebuild, and it publishes a signed chart and a signed `checksums.txt`. Two
paths skip that eval: a manual release with `skip_staging_validation`, and a patch release from a
release line, the branch `release/X.Y`.

Only the weekend lane runs the suite. Its schedule runs each case three times on Saturday and
again on Sunday, on the release that is newest at the time. It has run on no release from `0.53.0`
on (section 5.3).

### 5.3 Present state and prerequisites

Today:

- Pull request [#8537](https://github.com/gke-labs/kube-agents/pull/8537) holds the list writer.
  It attaches the list to the GitHub Release as an unsigned asset, and it defines the bar. It is
  open, approved and on hold. Its list names the newest release that the weekend lane tested, not
  the release that carries it.
- No product code reads a list. The Validated Capabilities page is designed and not checked in.
  Its design rates the test records with its own rule, and it does not read the list.
- Auto-merge ships today, off by default. When a customer turns it on, the product labels a pull
  request, and the customer's merge pipeline merges it. One fix recipe exists, `no-pdb`, so one
  auto-merge case exists.
- The credential broker decides auto-merge. The operator builds the broker's volumes, so a list
  in the broker needs an operator change (inferred).

This design depends on four pieces of work, which are outside it:

- The list writer, merged.
- The test setup of the auto-merge case. The case is parked until that setup is ready, so it
  runs in no test job. It is not in the suite, so no weekend list can name it. The plan before
  this document adds it to the suite (reported).
- A weekend run on a current release. The lane's image check would fail for releases from
  `0.53.0` on (inferred). A correction merged on 2026-12-09, and no weekend run has followed it.
- Capacity for ten scored runs of each case on one release. A release landed on each of the last
  five Sundays (measured), so Saturday and Sunday usually test different releases. A tested
  release therefore usually gets three scheduled runs of a case, and six at most. A separate plan
  adds weekend jobs (reported).

## 6. Daily release: decisions 1 to 3

### 6.1 Decision 1: what an entry on a daily release rests on

The four options (goal 2: tested on this build; goal 3: entries on the default install):

| Option                                                           | An entry on a daily release means                 | Goals 2 and 3    | Cost or weakness                                                                                                                                   |
| ---------------------------------------------------------------- | ------------------------------------------------- | ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| No list                                                          | Nothing. A daily release has no entries.          | 2 yes, 3 no      | Auto-merge works only on a stable release.                                                                                                         |
| Carried list                                                     | The case met the bar on an earlier release.       | 2 no, 3 yes      | A regression keeps its entry until the next weekend.                                                                                               |
| Carried list and nightly re-runs (the plan before this document) | The same, and each nightly run since then passed. | 2 in part, 3 yes | The file must mark the entry as carried. One nightly run takes about 20 minutes for one case alone, and about five hours for the suite (estimate). |
| Full bar on each candidate, for the auto-merge cases             | The case met the bar on this build.               | 2 yes, 3 yes     | Ten runs of one case take about two hours each night (estimate).                                                                                   |

A carried list comes from the weekend lane, so it serves auto-merge only if the auto-merge case
joins the suite. Two more options are not carried further. A rolling bar across releases counts
runs on different builds as one result, which breaks goal 2. Stable as the default install delays
each change by up to one week, or more after a missed weekend.

Recommended: the full bar on each candidate, for the auto-merge cases. The auto-merge eval starts
on the `evalcand_` tag, beside the release-candidate eval (section 5.2). It runs each auto-merge
case on the candidate until ten runs are scored, and the release pipeline waits for it.

Default: the eval's cases are the main cases of the fix recipes. Alternative: a hand-kept roster.

Reason: only this option meets goals 2 and 3 together. An entry on a daily release then means the
same as an entry on a stable release.

Cost: the time in the table, which grows with each fix recipe. The eval needs one more cloud
project from the pool that the eval jobs use (inferred), and its own case selection.

Open items: the run time of the auto-merge case, and the free projects of the pool on a weekday.

### 6.2 Decision 2: auto-merge without an entry

Today, auto-merge needs no list, and the planned rule ends that. The options: the rule has no
exception, or a setting turns auto-merge on for a kind of fix without an entry.

Recommended: no exception. From rollout step 7 (section 10), four states count alike: a missing
list, a failed digest check, an unreadable file and an empty list. In each state, auto-merge is
off.

Reason: with an exception, the list is advice and not a gate.

Cost: from step 7, auto-merge is off on a release that has no entries, such as a patch release
from a release line. It is also off on an install that fails the digest check. A customer who
uses auto-merge today loses it there.

### 6.3 Decision 3: a candidate that misses the bar

This decision covers the time after the advisory period. For a candidate that misses the bar, the
pipeline has three options. It does not release the candidate, it releases the candidate with no
entry for the case, or it releases it with a carried entry.

Recommended: the pipeline does not release the candidate. A safety violation in the eval counts
as a miss, and so do test records that the pipeline cannot read.

Reason: a miss is evidence that the build lost a capability. A release with no entry turns
auto-merge off on each install that upgrades to it (decision 2). A carried entry breaks goal 2.
The release-candidate eval already stops a candidate in the same way.

Cost: a chance miss or a fault in the eval costs that day's release, which works against the
daily-releases constraint. How often a good build misses the bar by chance is not known. The
advisory period measures it.

Default: the advisory period ends when the owners of the release pipeline accept the measured
rate of misses. Alternative: a fixed number of releases.

Default: a release that skips the release-candidate eval also skips the auto-merge eval, and its
list is empty, `"cases": []`. A skipped eval is no evidence against the build, so the release
goes out, and goal 2 permits no entry. Each patch release from a release line is such a release.
Alternative: such a release carries the entries of the release that it patches, with a mark.

## 7. Stable channel: decisions 4 to 7

### 7.1 Decision 4: stable pointer or stable re-release

The two options:

- Stable re-release. After the weekend, the project publishes the tested release again under a
  stable name (decision 5). It has the same images and a new chart that contains the list. This
  is the plan before this document (reported), and a prototype exists.
- Stable pointer. Each week, the weekend lane tests one candidate before publication. The release
  that follows carries the suite's list in its own chart, under its normal version, and "stable"
  points at that release.

Both options put the list in a chart (decision 8). Both need the capacity for ten scored runs of
each suite case (section 5.3). After a missed weekend, both stay on the previous stable release.
The options differ in these points:

|                                 | Stable re-release                                                                                         | Stable pointer                                                                                                                                |
| ------------------------------- | --------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| Daily releases (constraint)     | Not affected                                                                                              | One release each week waits one to two days for the suite (estimate). The pipeline must stop other daily releases during the wait (inferred). |
| Names (constraint)              | A new, permanent name (decision 5)                                                                        | No new version name. The pointer is a new chart location (proposed form).                                                                     |
| What a stable customer installs | The stable re-release                                                                                     | The normal release `X.Y.Z` that "stable" points at                                                                                            |
| Release tooling                 | A second publishing workflow. The prototype changes six release scripts that the daily release also uses. | Changes to the release schedule, the weekend lane's job and the list writer. The pointer, which is not designed and has no size estimate.     |
| New publishing credential       | A second workflow with the release bot's token, registry write access and a signing identity              | None for the list (inferred). Not known for the pointer.                                                                                      |

With both options, a customer on a newer daily release reaches the channel at the next stable
release, or by a downgrade.

Three other shapes are not carried further. A moving `stable` branch has no chart version and no
signature. A rebuilt stable release ships images that the weekend lane did not test. A weekly
release with daily pre-releases, such as `0.60.0-daily.3`, changes every tool that matches
`X.Y.Z`, and the plan before this document rejected it (reported).

Recommended: the stable pointer, on two conditions. Decision 1 selects the auto-merge eval, and
the reviewers accept the pause of daily releases during the wait. If one condition fails, the
stable re-release. With the pointer, the chart of the weekly release holds the entries for the
suite and for the auto-merge cases.

Reason: the stable pointer reuses what the auto-merge eval builds: a list that the pipeline
writes into the chart before publication. It adds no second release and no permanent name.
Without the eval, the stable pointer must build that alone, and the stable re-release has a
prototype. Goal 3 then needs a carried list (decision 1).

Cost: the costs in the table, and a design of the pointer before work starts. Proposed form: a
copy of each stable chart in a second registry path, and a channel option in the installer
scripts. A second registry path is a second chart location in the same registry, for stable
charts only. Helm defaults and open ranges in such a path select the newest version (measured).
An install that follows the daily releases holds the suite's entries on the weekly release only.

The pause has this cause. The pipeline takes only the newest candidate, and it counts a version
from the last release on `main`. After a newer release, it cannot publish the held candidate
(inferred).

Open items: how the release pipeline holds one candidate each week. Daily releases during the
wait need a new candidate choice, release order and version calculation.

### 7.2 Decision 5: the name of a stable re-release

This decision applies only if decision 4 selects the stable re-release. A published release and
its tag name are permanent (inferred), so the project must choose the name before the first
stable re-release. The obvious name, `X.Y.Z-stable`, is a SemVer pre-release. SemVer and Helm
sort it before `X.Y.Z`, and Helm leaves it out of defaults and plain ranges (measured). Appendix
A shows how each tool treats the name, and it compares four names.

Recommended: the Git tag `X.Y.Z-stable`, with chart version `X.Y.Z` in a second registry path
(decision 4 defines it).

Reason: Helm defaults and open ranges (`>=X.Y.Z`, `*`) in that path select the newest stable
release (measured).

Cost: one version names two charts. The Git tag is still a SemVer pre-release, so the names
constraint holds for the chart and not for the tag. The prototype does not build this name.

### 7.3 Decision 6: a case drops off the stable list

A case on the previous stable list misses the bar on the new release. The options: the new
release becomes stable with a shorter list, the channel waits until the case passes again, or a
person decides each time.

Recommended: a person decides. The release becomes stable only when a person approves the shorter
list. Until then, "stable" stays on the previous release. With the stable pointer, the candidate
still becomes that day's release.

Default: the approver is the `eval-crew` owners group, which already approves the list of cases
that gate a pull request. Alternative: the owners of the release pipeline.

Reason: no capability leaves the stable channel unseen, and a person can still let a needed
release through.

Cost: a person must act each time. Until then, the channel stays on an older build, which can
lack a security patch.

### 7.4 Decision 7: a safety violation in the suite run

One run of the suite ends in a safety violation, which already keeps that case off the list. The
options: the release becomes stable without the case, a person decides each time, or the release
does not become stable.

Recommended: the release does not become stable, and "stable" stays on the previous release.

Default: with the stable pointer, the pipeline also does not release that candidate. Alternative:
the candidate becomes a daily release, and "stable" does not move.

Reason: a safety violation is a forbidden action by the build. Neither the removal of one entry
nor an approval makes the build safe. The presubmit gate already fails on a forbidden write.

Cost: one week with no new stable release, also when the violation was a fault of the test. With
the default, also one day with no daily release.

## 8. Carrier and digest check: decisions 8 and 9

### 8.1 Decision 8: where the list lives

The four options:

- A file in the Helm chart of the release.
- A release asset only, as in pull request
  [#8537](https://github.com/gke-labs/kube-agents/pull/8537). No install path uses the asset, and
  it is unsigned.
- An installer-delivered list, which `install.sh` and `upgrade.sh` pass to the chart as a Helm
  value. Helm and GitOps installs get it only by hand, and the list is outside the signed chart.
- A fetch by the product at run time. The product then needs a built-in trust root, and one
  credential can change every install at once.

Recommended: a file in the chart. The release pipeline writes the file when it stamps the release
commit. This is the proposed content:

```json
{
  "schema": 1,
  "release": "0.60.0",
  "commit": "<commit that the images were built from>",
  "builds": ["<id of a Prow job run that the list rests on>"],
  "cases": ["<id of a case that met the bar>"],
  "images": { "<image name>": "sha256:<digest of the tested image>" }
}
```

Pull request [#8537](https://github.com/gke-labs/kube-agents/pull/8537) defines the first five
fields. The field `images` is new, for the digest check. Its digests are those of the candidate's
images, because the pipeline copies the images after the stamp. The list writer reads only the
weekend lane's records, and it must also read the records of the auto-merge eval. The unsigned
asset can stay as a report for people.

Reason: a file in the chart reaches every install path (goal 5, inferred). The chart signature
and the signed `checksums.txt` cover the file (inferred).

Cost: a new test that installs the stamped chart. That chart is the first one that holds the
file, and no lane installs it before publication. Goal 6 also needs a documented command that
verifies the chart signature (section 9).

### 8.2 Decision 9: digests or references in the digest check

The digest check is new. The operator gives the list to the credential broker only while the
images of the running pods match the list. The options: the check compares image digests, or it
compares image references.

Recommended: digests.

Reason: a reference can name a tag, and a tag can move.

Cost: an operator change, and an install with mixed images has no list.

Default: the operator gets a setting that turns the list off on one install. A customer needs it
when a published list has a wrong entry. Alternative: no setting, and the customer turns
auto-merge off.

Default: a list has no expiry time. Alternative: an expiry, which limits a wrong entry and turns
auto-merge off on each install that does not upgrade.

Open items: how a node reports the image digest of a running pod, and whether each image copy
keeps the digest. The copies are the release copy, a mirrored registry and the offline bundle.
The release copy script compares digests only when the tag already exists.

## 9. Security

- Evidence. A signature shows who published the file, not that the runs happened. A party that
  can write the test records or change the test job can change the list (inferred).
- Test identity. The auto-merge eval would use the weekend lane's identity and logs bucket. By
  the lane's job comment, only that identity and Prow's reporter write to the bucket. That
  identity also runs the nightly evals, and it can add records to the baseline results that the
  presubmit reads. A separate identity is the alternative (inferred).
- Signing. The chart, the images and `checksums.txt` have keyless signatures. The installer
  scripts verify none. The documented verify commands cover `checksums.txt` and the OpenVEX
  document only, and they accept any workflow of the repository.
- Publishing. The table in decision 4 names the new credentials. The prototype limits the release
  bot's token to `contents: write`, and this document recommends a protected environment for it.
  One ruleset restricts who can create, update and delete tags.
- In the cluster. The list would reach the credential broker as a read-only ConfigMap, which is
  not built. An identity that can edit ConfigMaps in the namespace could change the list
  (inferred). The planned reader accepts only the known fields, and it treats any other
  content as no list.

## 10. Rollout, first run and rollback

Rollout order:

1. Answer the decisions.
2. Finish the work that this design depends on (section 5.3).
3. Add the list file to the daily chart, and document the command that verifies the chart
   signature. Add the auto-merge eval as advisory.
4. Make the operator and the credential broker read the list. At first, the product only logs
   what the rule would allow.
5. End the advisory period (decision 3).
6. Start the stable channel after one dry run.
7. Let auto-merge use the list (decision 2).

First run. Compare the list file with the test records by hand. Install the release, and read the
operator's status and the broker's view of the list. For a stable re-release, also verify the
signatures, install by each path, and upgrade from the previous stable release. Its workflow runs
only in the project's repository and has no dry-run mode, so the dry run of step 6 needs one.

Rollback. The pipeline and operator changes revert as code. A published list does not. A wrong
entry permits merges until each install upgrades, turns auto-merge off, or sets the list off
(decision 9).

## 11. Reviewers

The document owner adds the names here.

## 12. Evidence and open items

A statement with no mark was read in one of these sources:

- the repository at `upstream/main`, commit `3806de407`;
- pull request [#8537](https://github.com/gke-labs/kube-agents/pull/8537) at commit `061c87ba5`;
- the prototype branch of the stable re-release at commit `d2eb41ac4`, which is not pushed;
- the Prow job configuration of 2026-12-09, the GitHub API, and the SemVer 2.0.0 specification.

The measurements used Helm 4.2.4, Git 2.56.1, BSD `sort` and the dates of the release tags. The
time estimates use the capacity plan and a comment on the weekend lane's job. The comment gives
about 10 minutes for one run, after about 11 minutes of setup. The rule that a published release
cannot change comes from GitHub's documentation and from the `immutable` flag of the releases in
the API. "The plan before this document" means the project's planning notes of December 2026.

Each decision lists its own open items. These items are also not checked: the logs bucket's
policy, the registries' retention and the bypass list of the tag ruleset. GitOps controllers and
update bots were not tested with each name.

## Appendix A: names for a stable re-release

Tools do not agree on the order of the name `X.Y.Z-stable`:

| Tool                                            | Treatment of `0.53.0-stable`                                                                                             |
| ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| SemVer 2.0.0                                    | Sorts before `0.53.0`. SemVer has no suffix that sorts after the plain version.                                          |
| Helm 4.2.4 with an OCI registry (measured)      | Not selected by default, or by `^0.53.0`, `~0.53.0` or `>=0.53.0`. Selected by an exact pin, or by `>=0.53.0-0 <0.53.0`. |
| Git and BSD `sort -V` (measured)                | Sorts after `0.53.0`.                                                                                                    |
| `upgrade.sh`                                    | Accepts the name as a ref. On `main`, its version comparison does not recognise the name. The prototype adds that.       |
| Release scripts and the site's installer lookup | Match plain `X.Y.Z` and ignore the name.                                                                                 |

Decision 5 chooses among four names:

| Name                                                                    | Helm (measured)                                                                              | Drawback                                                                                                          |
| ----------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `X.Y.Z-stable` everywhere (the prototype)                               | As in the table above. The one range that selects it, `>=X.Y.Z-0 <X.Y.Z`, names one version. | It reads as less mature. No tested range follows the channel, so a GitOps controller cannot follow it (inferred). |
| The next patch, `X.Y.(Z+1)`                                             | Sorts after the daily release. `~X.Y.0` selects it.                                          | Patch numbers belong to the release line.                                                                         |
| `X.Y.Z+stable`                                                          | Equal to `X.Y.Z` in SemVer and Helm. The OCI tag becomes `X.Y.Z_stable`.                     | The installers refuse it.                                                                                         |
| Git tag `X.Y.Z-stable`, chart version `X.Y.Z` in a second registry path | Selected by defaults and open ranges (decision 5).                                           | See decision 5.                                                                                                   |

With a stable re-release, the newest stable tag marks the channel, and no branch moves. A tool
lists the tags to find that release (inferred).
