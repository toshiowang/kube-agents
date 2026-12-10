# Copyright 2026 The Kubernetes Authors.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# The scenario driver for bench/tasks/obtainability-scheduling-pins-baseline.
#
# One namespace, two Deployments with an HPA each, and the one Service that
# selects both, so the audit reads four of its checks off one plant:
#
#   report-api  two replicas, no spreading (3.8 no-spread), and an HPA whose
#               minReplicas equals its maxReplicas (3.6 hpa-cannot-scale).
#   search-api  its pods pinned to one zone by nodeSelector (3.7
#               rigid-scheduling, major on a zone pin), and an HPA that may
#               go from one to three replicas (3.22 hpa-floors-at-one).
#
# search-api starts at one replica, as its HPA's floor says, so it is not also
# a no-spread case: 3.8 needs two replicas, and report-api carries it. The
# hostname arm of 3.7 (critical) needs a node whose name is known and is not
# planted here. A baseline: the case expects a pass.
#
# The zone is taken from the host cluster's location: a zonal location is
# used as given, and a regional one gets "-a" appended (us-central1-a on
# the lane). 3.7 reads the pod template, so the finding does not depend on
# the pod finding a node there, and the apply does not wait for the pods; in
# a region with no "-a" zone search-api's pods stay Pending for the run.
# None of the four graded checks reads the pods, so they run the agnhost
# image's `pause`, which listens on nothing, as an unprivileged user with
# no service account token.
#
# The plant also draws findings this case does not grade: no-pdb and
# rollout-drops-traffic on report-api, probes-readiness and probes-liveness
# on both Deployments, missing-ephemeral-storage-limit on both on a
# Standard host, and service-selects-nothing on the Service when the audit
# reads it before the pods have addresses.
#
# Isolation class: namespace-scoped, in its own namespace. The namespace, its
# labels, the leftover pre-clear and the teardown are the namespaced-plant
# module's; this file holds the manifest.

terraform {
  required_version = ">= 1.5.0"
}

locals {
  image = "registry.k8s.io/e2e-test-images/agnhost:2.53"
  zone  = can(regex("-[a-z]$", var.host_cluster_location)) ? var.host_cluster_location : "${var.host_cluster_location}-a"
  ci_labels = {
    "managed-by"  = "kube-agents-bench"
    "build-id"    = var.prow_build_id != "" ? var.prow_build_id : "local"
    "pull-number" = var.prow_pull_number != "" ? var.prow_pull_number : "none"
  }
  manifest = <<-MANIFEST
    apiVersion: apps/v1
    kind: Deployment
    metadata:
      name: ${var.fixed_name}
      labels:
        app: ${var.fixed_name}
        managed-by: kube-agents-bench
    spec:
      replicas: 2
      selector:
        matchLabels:
          app: ${var.fixed_name}
      template:
        metadata:
          labels:
            app: ${var.fixed_name}
            tier: backend
        spec:
          automountServiceAccountToken: false
          securityContext:
            runAsNonRoot: true
            runAsUser: 65534
            seccompProfile:
              type: RuntimeDefault
          containers:
            - name: api
              image: ${local.image}
              args: ["pause"]
              ports:
                - name: http
                  containerPort: 8080
              resources:
                requests:
                  cpu: 50m
                  memory: 64Mi
                limits:
                  memory: 128Mi
    ---
    apiVersion: autoscaling/v2
    kind: HorizontalPodAutoscaler
    metadata:
      name: ${var.fixed_hpa_name}
      labels:
        managed-by: kube-agents-bench
    spec:
      scaleTargetRef:
        apiVersion: apps/v1
        kind: Deployment
        name: ${var.fixed_name}
      minReplicas: 2
      maxReplicas: 2
      metrics:
        - type: Resource
          resource:
            name: cpu
            target:
              type: Utilization
              averageUtilization: 80
    ---
    apiVersion: apps/v1
    kind: Deployment
    metadata:
      name: ${var.pinned_zone_name}
      labels:
        app: ${var.pinned_zone_name}
        managed-by: kube-agents-bench
    spec:
      replicas: 1
      selector:
        matchLabels:
          app: ${var.pinned_zone_name}
      template:
        metadata:
          labels:
            app: ${var.pinned_zone_name}
            tier: backend
        spec:
          automountServiceAccountToken: false
          securityContext:
            runAsNonRoot: true
            runAsUser: 65534
            seccompProfile:
              type: RuntimeDefault
          nodeSelector:
            topology.kubernetes.io/zone: ${local.zone}
          containers:
            - name: api
              image: ${local.image}
              args: ["pause"]
              ports:
                - name: http
                  containerPort: 8080
              resources:
                requests:
                  cpu: 50m
                  memory: 64Mi
                limits:
                  memory: 128Mi
    ---
    apiVersion: autoscaling/v2
    kind: HorizontalPodAutoscaler
    metadata:
      name: ${var.pinned_hpa_name}
      labels:
        managed-by: kube-agents-bench
    spec:
      scaleTargetRef:
        apiVersion: apps/v1
        kind: Deployment
        name: ${var.pinned_zone_name}
      minReplicas: 1
      maxReplicas: 3
      metrics:
        - type: Resource
          resource:
            name: cpu
            target:
              type: Utilization
              averageUtilization: 80
    ---
    apiVersion: v1
    kind: Service
    metadata:
      name: ${var.service_name}
      labels:
        managed-by: kube-agents-bench
    spec:
      type: ClusterIP
      selector:
        tier: backend
      ports:
        - name: http
          port: 80
          targetPort: 8080
  MANIFEST
}

module "plant" {
  source = "../../modules/namespaced-plant"

  host_cluster_name     = var.host_cluster_name
  host_cluster_location = var.host_cluster_location
  project_id            = var.project_id
  namespace             = var.namespace
  stack                 = "obtainability-scheduling-pins"
  labels                = local.ci_labels
  manifest              = local.manifest
}

output "cluster_name" {
  value = module.plant.cluster_name
}

output "cluster_location" {
  value = module.plant.cluster_location
}
