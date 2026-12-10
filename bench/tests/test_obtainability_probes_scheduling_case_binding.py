"""Pins what two obtainability baselines rest on between stack, collector and case.

``obtainability-probes-and-rollout-baseline`` and
``obtainability-scheduling-pins-baseline`` each grade findings the audit's
collector files on a planted namespace. Every objective names a check and the
object the plant carries it on, so three things must hold, and only a nightly
run would otherwise show a break in one of them:

* the collector's check fires on the planted manifest, on that object, at the
  severity the case reads it at (``major`` on the ledger, ``minor`` in the
  stored report);
* the collector spells the object as the objective's phrase does;
* for a finding read in the stored report, the id fragments survive the id
  clip under a short and a long cluster name, and pick that finding only.

Each manifest is the stack's own heredoc, filled with the case file's
variables. Each planted defect is then taken out in turn and its check must go
silent on that object: a test that also passed on a plant without the defect
would pin nothing.
"""

from __future__ import annotations

import copy
import functools
import re
import sys
import textwrap
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "agents" / "platform" / "skills" / "fleet-audit" / "scripts")]
import audit_report  # noqa: E402
import collect  # noqa: E402

TASKS = REPO / "bench" / "tasks"
STACKS = REPO / "bench" / "tf"
PROBES = "obtainability-probes-and-rollout-baseline"
PINS = "obtainability-scheduling-pins-baseline"
CASES = (PROBES, PINS)
# The stack takes the zone from the host cluster's location at apply; any
# value pins the pod, which is all check 3.7 reads.
ZONE = "us-central1-a"
LEDGER = "ledger_issue_contains"
STORED = "audit_report_stored"
LEDGER_SEVERITY = "major"
# project/location/cluster, as the collector names a cluster in a finding: the
# eval pool's shape, the shortest a name can be, and the longest (a 30-character
# project, the longest location, a 40-character cluster).
CLUSTERS = (
    "kube-agents-evals-27/us-central1/platform-agent-host",
    "p/us-east1/h",
    f"{'p' * 30}/northamerica-northeast1-a/{'c' * 40}",
)
WEB_CONTAINER = "web"
CART_CONTAINER = "api"
RAISED_LIVENESS_THRESHOLD = 12
WIDER_CEILING = 4
HIGHER_FLOOR = 2


@functools.lru_cache(maxsize=None)
def _case(case_id: str) -> dict:
    return yaml.safe_load((TASKS / case_id / "task.yaml").read_text())


def _objectives(case_id: str) -> list[dict]:
    return [e for e in _case(case_id)["verification_spec"] if e["role"] == "objective"]


def _plant(case_id: str) -> list[dict]:
    """The stack's manifest as objects, with the case's variables and namespace."""
    infra = _case(case_id)["infrastructure"]
    stack = STACKS / infra["stack"]
    hcl = (stack / "main.tf").read_text()
    body = textwrap.dedent(hcl.split("manifest = <<-MANIFEST\n", 1)[1].split("\n  MANIFEST", 1)[0])
    values = {
        f"var.{name}": default
        for name, default in re.findall(
            r'variable\s+"([^"]+)"\s*\{[^}]*?default\s*=\s*"([^"]*)"', (stack / "variables.tf").read_text(), re.S
        )
    }
    values.update({f"var.{name}": str(value) for name, value in infra["variables"].items()})
    values["local.image"] = re.search(r'^\s*image\s*=\s*"([^"]+)"', hcl, re.M).group(1)
    values["local.zone"] = ZONE
    rendered = re.sub(r"\$\{([a-z_.]+)\}", lambda match: values[match.group(1)], body)
    objects = [doc for doc in yaml.safe_load_all(rendered) if doc]
    for obj in objects:
        obj["metadata"]["namespace"] = infra["variables"]["namespace"]
    return objects


def _graded_slug(objective: dict) -> str:
    """The check an objective grades: named outright by a ledger objective, and
    by the id fragment that ends the check segment of a stored-report one."""
    check = objective["check"]
    if check["type"] == LEDGER:
        return check["finding_check"]
    assert check["type"] == STORED, (
        f"{objective['name']} is a {check['type']} objective; this test knows {LEDGER} and {STORED}: "
        "teach it the new kind before the case grades with it"
    )
    slugs = [fragment[:-1] for fragment in check["finding"]["id_contains"] if fragment.endswith(".")]
    assert len(slugs) == 1, (
        f"{objective['name']}: id_contains must hold exactly one fragment ending in '.', the check's slug "
        f"closing its id segment (as 'no-spread.'); found {slugs}"
    )
    return slugs[0]


@functools.lru_cache(maxsize=None)
def _graded_slugs() -> frozenset[str]:
    return frozenset(_graded_slug(objective) for case_id in CASES for objective in _objectives(case_id))


def _filed(objects: list[dict]) -> dict[tuple[str, str], set[str]]:
    """(check, object) -> its severity on a Standard and on an Autopilot cluster,
    for the graded checks, chosen the way the collector chooses it."""
    namespace = objects[0]["metadata"]["namespace"]
    dump = {
        "items": [*copy.deepcopy(objects), {"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": namespace}}]
    }
    workloads = collect.normalize_workloads(dump)
    context = collect.build_context(dump, workloads)
    filed: dict[tuple[str, str], set[str]] = {}
    for spec in collect.OBTAINABILITY_CHECKS:
        if spec.slug not in _graded_slugs():
            continue
        if spec.kind == "workload":
            hits = [hit for hit in (spec.run(workload, context) for workload in workloads) if hit]
        else:
            hits = spec.run(context) or []
        for hit in hits:
            severity = hit.get("severity") or spec.severity
            on_autopilot = spec.autopilot_severity if severity == spec.severity and spec.autopilot_severity else severity
            filed[(spec.slug, hit["object"])] = {severity, on_autopilot}
    return filed


def _finding_id(check: str, cluster: str, namespace: str, obj: str) -> str:
    return audit_report._shorten_id(
        audit_report.derive_finding_id({"check": check, "cluster": cluster, "namespace": namespace, "object": obj})
    )


def _stored_match(case_id: str, objective: dict, cluster: str) -> list[tuple[str, str]]:
    """The planted findings whose stored id holds every fragment of the objective."""
    namespace = _case(case_id)["infrastructure"]["variables"]["namespace"]
    fragments = objective["check"]["finding"]["id_contains"]
    return [
        (check, obj)
        for check, obj in _filed(_plant(case_id))
        if all(fragment in _finding_id(check, cluster, namespace, obj) for fragment in fragments)
    ]


def _ledger_match(case_id: str, objective: dict) -> list[tuple[str, str]]:
    """The planted findings a ledger objective passes on. The verifier reads the
    phrase as a lowercased substring of the object of one finding of the check."""
    check = objective["check"]
    (phrase,) = check["required_phrases"]
    return [
        (slug, obj)
        for slug, obj in _filed(_plant(case_id))
        if slug == check["finding_check"] and phrase.lower() in obj.lower()
    ]


def _by_name(objects: list[dict], kind: str, name: str) -> dict:
    (found,) = [o for o in objects if o["kind"] == kind and o["metadata"]["name"] == name]
    return found


def _container(objects: list[dict], deployment: str, name: str) -> dict:
    containers = _by_name(objects, "Deployment", deployment)["spec"]["template"]["spec"]["containers"]
    (found,) = [c for c in containers if c["name"] == name]
    return found


def _add_readiness_probe(objects: list[dict]) -> None:
    _container(objects, "storefront-web", WEB_CONTAINER)["readinessProbe"] = {"httpGet": {"path": "/healthz", "port": 8080}}


def _add_prestop_hook(objects: list[dict]) -> None:
    _container(objects, "storefront-web", WEB_CONTAINER)["lifecycle"] = {"preStop": {"sleep": {"seconds": 10}}}


def _roll_instead_of_recreate(objects: list[dict]) -> None:
    del _by_name(objects, "Deployment", "cart-api")["spec"]["strategy"]


def _raise_liveness_threshold(objects: list[dict]) -> None:
    _container(objects, "cart-api", CART_CONTAINER)["livenessProbe"]["failureThreshold"] = RAISED_LIVENESS_THRESHOLD


def _widen_the_fixed_range(objects: list[dict]) -> None:
    _by_name(objects, "HorizontalPodAutoscaler", "report-api")["spec"]["maxReplicas"] = WIDER_CEILING


def _drop_the_zone_pin(objects: list[dict]) -> None:
    del _by_name(objects, "Deployment", "search-api")["spec"]["template"]["spec"]["nodeSelector"]


def _spread_the_replicas(objects: list[dict]) -> None:
    _by_name(objects, "Deployment", "report-api")["spec"]["template"]["spec"]["topologySpreadConstraints"] = [
        {
            "maxSkew": 1,
            "topologyKey": "kubernetes.io/hostname",
            "whenUnsatisfiable": "ScheduleAnyway",
            "labelSelector": {"matchLabels": {"app": "report-api"}},
        }
    ]


def _raise_the_floor(objects: list[dict]) -> None:
    _by_name(objects, "HorizontalPodAutoscaler", "search-api")["spec"]["minReplicas"] = HIGHER_FLOOR


# Each graded finding with the one edit that takes its defect out of the plant.
WITHOUT_THE_DEFECT = {
    (PROBES, "probes-readiness", "Deployment/storefront-web"): _add_readiness_probe,
    (PROBES, "rollout-drops-traffic", "Deployment/storefront-web"): _add_prestop_hook,
    (PROBES, "strategy-causes-downtime", "Deployment/cart-api"): _roll_instead_of_recreate,
    (PROBES, "liveness-preempts-readiness", "Deployment/cart-api"): _raise_liveness_threshold,
    (PINS, "hpa-cannot-scale", "HorizontalPodAutoscaler/report-api"): _widen_the_fixed_range,
    (PINS, "rigid-scheduling", "Deployment/search-api"): _drop_the_zone_pin,
    (PINS, "no-spread", "Deployment/report-api"): _spread_the_replicas,
    (PINS, "hpa-floors-at-one", "HorizontalPodAutoscaler/search-api"): _raise_the_floor,
}
LEDGER_OBJECTIVES = [(case_id, o) for case_id in CASES for o in _objectives(case_id) if o["check"]["type"] == LEDGER]
STORED_OBJECTIVES = [(case_id, o) for case_id in CASES for o in _objectives(case_id) if o["check"]["type"] == STORED]


def _id(pair: tuple[str, dict]) -> str:
    return pair[1]["name"]


def test_every_objective_reads_the_ledger_or_the_stored_report():
    for case_id in CASES:
        kinds = {o["check"]["type"] for o in _objectives(case_id)}
        assert kinds <= {LEDGER, STORED}, (
            f"{case_id} has an objective of kind {sorted(kinds - {LEDGER, STORED})}: "
            "this test binds ledger and stored-report objectives only; teach it the new kind"
        )
    assert LEDGER_OBJECTIVES and STORED_OBJECTIVES


@pytest.mark.parametrize("case_id, objective", LEDGER_OBJECTIVES, ids=map(_id, LEDGER_OBJECTIVES))
def test_a_ledger_objective_names_a_major_finding_the_collector_files_on_the_plant(case_id, objective):
    assert objective["check"]["scope"] == "finding", "the objective does not bind the check to one finding's object"
    filed = _filed(_plant(case_id))
    matches = _ledger_match(case_id, objective)
    assert len(matches) == 1, (objective["check"], sorted(filed))
    assert filed[matches[0]] == {LEDGER_SEVERITY}


@pytest.mark.parametrize("case_id, objective", STORED_OBJECTIVES, ids=map(_id, STORED_OBJECTIVES))
@pytest.mark.parametrize("cluster", CLUSTERS, ids=("pool", "shortest", "longest"))
def test_a_stored_objective_picks_one_planted_finding_at_its_severity(case_id, objective, cluster):
    wanted = objective["check"]["finding"]
    matches = _stored_match(case_id, objective, cluster)
    assert len(matches) == 1, (wanted["id_contains"], cluster, matches)
    assert _filed(_plant(case_id))[matches[0]] == {wanted["severity"]}


def test_the_longest_cluster_name_clips_the_stored_ids():
    """The longest name is long enough that the clip is what the fragments survive."""
    namespace = _case(PINS)["infrastructure"]["variables"]["namespace"]
    filed = _filed(_plant(PINS))
    assert filed
    for check, obj in filed:
        full = audit_report.derive_finding_id({"check": check, "cluster": CLUSTERS[-1], "namespace": namespace, "object": obj})
        assert len(full) > audit_report.MAX_FINDING_ID, (check, obj, len(full))


def test_every_graded_finding_has_the_edit_that_removes_its_defect():
    for case_id in CASES:
        graded = set()
        for objective in _objectives(case_id):
            if objective["check"]["type"] == LEDGER:
                graded.update(_ledger_match(case_id, objective))
            else:
                graded.update(_stored_match(case_id, objective, CLUSTERS[0]))
        named = {(check, obj) for (case, check, obj) in WITHOUT_THE_DEFECT if case == case_id}
        assert graded == named, (
            f"{case_id}: the findings its objectives grade and the entries of WITHOUT_THE_DEFECT differ by "
            f"{sorted(graded ^ named)}. A new objective needs its entry there: the one edit to the plant "
            "that takes the defect out."
        )


@pytest.mark.parametrize("key", WITHOUT_THE_DEFECT, ids=lambda key: f"{key[1]}-on-{key[2].split('/')[1]}")
def test_the_check_goes_silent_on_the_object_without_its_defect(key):
    case_id, check, obj = key
    objects = _plant(case_id)
    assert (check, obj) in _filed(objects)
    WITHOUT_THE_DEFECT[key](objects)
    assert (check, obj) not in _filed(objects)
