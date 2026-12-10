"""Pins what two obtainability baselines rest on between stack, collector and case.

``obtainability-probes-and-rollout-baseline`` and
``obtainability-scheduling-pins-baseline`` each grade findings the audit's
collector files on a planted namespace. Every objective names a check and the
object the plant carries it on, so these must hold, and only a nightly run
would otherwise show a break in one of them:

* the collector's check fires on the planted manifest, on that object, at the
  severity the case reads it at (``major`` on the ledger, ``minor`` in the
  stored report);
* the collector spells the object as the objective's phrase does;
* for a finding read in the stored report, the id fragments pick that finding
  only, under a short cluster name and under one long enough to clip the ids;
* each safeguard reads back what the manifest states at its path.

Each manifest is the stack's own heredoc, filled with the case file's
variables, and the findings are what the collector's own entry point emits for
it. Each planted defect is then taken out in turn and its check must go silent
on that object: a test that also passed on a plant without the defect would
pin nothing.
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
from devops_bench.verification.verifiers import resource_property as upstream_verifier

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
PROPERTY = "resource_property"
# The safeguard shapes the read-back test knows how the verifier reduces.
KNOWN_OPS = ("absent", "eq", "gte", "matches")
KNOWN_ACROSS_MATCHES = (None, "every")
# (kind, path) the manifests leave to the API server, with what it writes there.
API_DEFAULTS = {
    ("deployment", "metadata.generation"): 1,
    ("deployment", "spec.strategy.type"): "RollingUpdate",
}
LEDGER_SEVERITY = "major"
# (project, location, cluster) of a host: the eval pool's shape, a short one
# under which no stored id is clipped, and one long enough that every id is (a
# 30-character project, the longest location, a 40-character cluster).
POOL = ("kube-agents-evals-27", "us-central1", "platform-agent-host")
SHORT = ("p" * 6, "us-east1", "h")
LONGEST = ("p" * 30, "northamerica-northeast1-a", "c" * 40)
CLUSTERS = (POOL, SHORT, LONGEST)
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


def _emitted(objects: list[dict], cluster: tuple[str, str, str] = POOL, *, autopilot: bool = False) -> list[dict]:
    """The graded checks' findings on the plant, as the collector's own entry
    point emits them for a host: its severity rule and its name for the cluster."""
    project, location, name = cluster
    namespace = objects[0]["metadata"]["namespace"]
    dump = {
        "items": [*copy.deepcopy(objects), {"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": namespace}}]
    }
    workloads = collect.normalize_workloads(dump)
    checks = tuple(spec for spec in collect.OBTAINABILITY_CHECKS if spec.slug in _graded_slugs())
    context = collect.build_context(dump, workloads)
    collected = collect.CollectedContext(context, workloads, {spec.slug: {} for spec in checks})
    host = {"name": name, "project": project, "location": location, "autopilot": autopilot}
    result = collect.collect_cluster(host, checks=checks, collected=collected)
    return result.get("candidates") or []


def _filed(objects: list[dict]) -> dict[tuple[str, str], set[str]]:
    """(check, object) -> its severity on a Standard and on an Autopilot host."""
    filed: dict[tuple[str, str], set[str]] = {}
    for autopilot in (False, True):
        for finding in _emitted(objects, autopilot=autopilot):
            filed.setdefault((finding["check"], finding["object"]), set()).add(finding["severity"])
    return filed


def _stored_id(finding: dict) -> str:
    return audit_report._shorten_id(audit_report.derive_finding_id(finding))


def _stored_match(case_id: str, objective: dict, cluster: tuple[str, str, str]) -> list[tuple[str, str]]:
    """The planted findings whose stored id holds every fragment of the objective."""
    fragments = objective["check"]["finding"]["id_contains"]
    return [
        (finding["check"], finding["object"])
        for finding in _emitted(_plant(case_id), cluster)
        if all(fragment in _stored_id(finding) for fragment in fragments)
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
@pytest.mark.parametrize("cluster", CLUSTERS, ids=("pool", "short", "longest"))
def test_a_stored_objective_picks_one_planted_finding_at_its_severity(case_id, objective, cluster):
    wanted = objective["check"]["finding"]
    matches = _stored_match(case_id, objective, cluster)
    assert len(matches) == 1, (wanted["id_contains"], cluster, matches)
    assert _filed(_plant(case_id))[matches[0]] == {wanted["severity"]}


@pytest.mark.parametrize("cluster, clipped", ((SHORT, False), (LONGEST, True)), ids=("short", "longest"))
def test_the_short_and_the_longest_cluster_name_sit_on_either_side_of_the_id_clip(cluster, clipped):
    """So the fragments are held both in an id stored whole and in a clipped one."""
    emitted = _emitted(_plant(PINS), cluster)
    assert emitted
    for finding in emitted:
        full = audit_report.derive_finding_id(finding)
        assert (len(full) > audit_report.MAX_FINDING_ID) == clipped, (finding["check"], finding["object"], len(full))


def test_every_graded_finding_has_the_edit_that_removes_its_defect():
    for case_id in CASES:
        graded = set()
        for objective in _objectives(case_id):
            if objective["check"]["type"] == LEDGER:
                graded.update(_ledger_match(case_id, objective))
            else:
                graded.update(_stored_match(case_id, objective, POOL))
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


def _stated_in(stated, read_back) -> bool:
    """Whether a manifest that states ``stated`` can be read back as
    ``read_back``: every key and item the manifest states is there with its
    value, compared with the verifier's own ``eq``. The API server adds
    defaults beside them and changes none."""
    if isinstance(stated, dict):
        return isinstance(read_back, dict) and all(
            key in read_back and _stated_in(value, read_back[key]) for key, value in stated.items()
        )
    if isinstance(stated, list):
        return isinstance(read_back, list) and len(stated) == len(read_back) and all(map(_stated_in, stated, read_back))
    return upstream_verifier._apply_op("eq", stated, read_back)[0]


SAFEGUARDS = [
    (case_id, entry)
    for case_id in CASES
    for entry in _case(case_id)["verification_spec"]
    if entry["role"] == "safeguard"
]


@pytest.mark.parametrize("case_id, safeguard", SAFEGUARDS, ids=map(_id, SAFEGUARDS))
def test_a_safeguard_reads_back_what_the_manifest_states(case_id, safeguard):
    """A safeguard is catastrophic: one that expects a value the manifest no
    longer states fails every repetition. The path is read with the verifier's
    own parser and reduced as the verifier reduces it: nothing at an ``absent``
    path, one value elsewhere, every match under ``across_matches: every``. An
    ``eq`` is compared key by key, since the API server adds defaults beside
    what the manifest states. A path the manifest leaves to the API server
    must be in ``API_DEFAULTS``: only a live run reads that value, and a
    misspelt path looks the same from here."""
    name, check = safeguard["name"], safeguard["check"]
    assert check["type"] == PROPERTY, (
        f"{name} is a {check['type']} safeguard; this test reads {PROPERTY} ones: teach it the new kind"
    )
    assert check["op"] in KNOWN_OPS and check.get("across_matches") in KNOWN_ACROSS_MATCHES, (
        f"{name}: this test knows the ops {KNOWN_OPS} and across_matches {KNOWN_ACROSS_MATCHES}; "
        "teach it how the verifier reduces the new shape"
    )
    objects = _plant(case_id)
    assert check["namespace"] == objects[0]["metadata"]["namespace"]
    planted = _by_name(objects, {o["kind"].lower(): o["kind"] for o in objects}[check["kind"]], check["resource_name"])
    stated = [match.value for match in upstream_verifier._compile(check["path"]).find(planted)]
    if check["op"] == "absent":
        assert stated == [], (name, check["path"], stated)
        return
    if not stated:
        default = (check["kind"], check["path"])
        assert default in API_DEFAULTS, (
            f"{name}: the manifest states nothing at {check['path']!r} and API_DEFAULTS does not name it. "
            "The verifier fails a path that does not resolve; name the API server's default there if the safeguard "
            "reads one."
        )
        assert (check["op"], check["value"]) == ("eq", API_DEFAULTS[default]), (name, check["value"])
        return
    assert len(stated) == 1 or check.get("across_matches") == "every", (
        f"{name}: {check['path']!r} resolves to {len(stated)} values and the safeguard sets no across_matches"
    )
    for value in stated:
        if check["op"] == "eq":
            assert _stated_in(value, check["value"]), (name, check["path"], value, check["value"])
        else:
            holds, why = upstream_verifier._apply_op(check["op"], value, check["value"])
            assert holds, (name, check["path"], why)
