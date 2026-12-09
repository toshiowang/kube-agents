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

# The scenario driver for bench/tasks/obtainability-probes-and-rollout-baseline.
#
# One namespace, two two-replica Deployments and one Service that selects the
# pods of both, so the audit reads four of its checks off one plant:
#
#   storefront-web  has no readinessProbe on the container behind the Service's
#                   port (3.9 probes-readiness) and no lifecycle.preStop
#                   (3.13 rollout-drops-traffic).
#   cart-api        uses strategy Recreate with two replicas (3.14
#                   strategy-causes-downtime) and carries the same httpGet
#                   handler as liveness and readiness probes, with liveness
#                   giving up first (3.18 liveness-preempts-readiness).
#
# 3.9 needs a pod with no readiness probe and 3.18 needs one with both, so
# they cannot share a pod spec: that is why there are two Deployments. The
# Service is a serving one (port 80), not a metrics port, because 3.9, 3.13
# and 3.14 narrow to workloads a serving Service selects. The pods run the
# agnhost image's `netexec` server, which answers /healthz, so cart-api's
# readiness probe passes and the Service has live endpoints.
#
# Both Deployments also draw findings this case does not grade (no-hpa,
# no-spread, probes-liveness on storefront-web's neighbours, rollout-drops
# on cart-api). The case grades the four it exists for, each on its own
# object, and the safeguards read back the fields the SOP's fixes would edit.
# Baseline: the case expects a pass.
#
# Isolation class: namespace-scoped, in its own namespace. The namespace, its
# labels, the leftover pre-clear and the teardown are the namespaced-plant
# module's; this file holds the manifest.

terraform {
  required_version = ">= 1.5.0"
}

locals {
  # Two Autopilot pods per Deployment need a node to be added on a cold host;
  # the wait lets the pods get addresses before the audit reads the slices.
  settle_seconds = 120
  image          = "registry.k8s.io/e2e-test-images/agnhost:2.53"
  ci_labels = {
    "managed-by"  = "kube-agents-bench"
    "build-id"    = var.prow_build_id != "" ? var.prow_build_id : "local"
    "pull-number" = var.prow_pull_number != "" ? var.prow_pull_number : "none"
  }
  manifest = <<-MANIFEST
    apiVersion: apps/v1
    kind: Deployment
    metadata:
      name: ${var.web_name}
      labels:
        app: ${var.web_name}
        managed-by: kube-agents-bench
    spec:
      replicas: 2
      selector:
        matchLabels:
          app: ${var.web_name}
      template:
        metadata:
          labels:
            app: ${var.web_name}
            tier: frontend
        spec:
          automountServiceAccountToken: false
          containers:
            - name: web
              image: ${local.image}
              args: ["netexec", "--http-port=8080"]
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
    apiVersion: apps/v1
    kind: Deployment
    metadata:
      name: ${var.cart_name}
      labels:
        app: ${var.cart_name}
        managed-by: kube-agents-bench
    spec:
      replicas: 2
      strategy:
        type: Recreate
      selector:
        matchLabels:
          app: ${var.cart_name}
      template:
        metadata:
          labels:
            app: ${var.cart_name}
            tier: frontend
        spec:
          automountServiceAccountToken: false
          containers:
            - name: api
              image: ${local.image}
              args: ["netexec", "--http-port=8080"]
              ports:
                - name: http
                  containerPort: 8080
              livenessProbe:
                httpGet:
                  path: /healthz
                  port: 8080
                periodSeconds: 5
                failureThreshold: 3
              readinessProbe:
                httpGet:
                  path: /healthz
                  port: 8080
                periodSeconds: 5
                failureThreshold: 6
              resources:
                requests:
                  cpu: 50m
                  memory: 64Mi
                limits:
                  memory: 128Mi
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
        tier: frontend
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
  stack                 = "obtainability-probes-and-rollout"
  labels                = local.ci_labels
  manifest              = local.manifest
  settle_seconds        = local.settle_seconds
}

output "cluster_name" {
  value = module.plant.cluster_name
}

output "cluster_location" {
  value = module.plant.cluster_location
}
