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
# 3.9 needs a container with no readiness probe and 3.18 one that carries
# both probes; the plant gives each its own Deployment. The Service is a
# serving one (its port is named `http`), not a metrics port: 3.13 reads
# only a workload a serving Service selects, 3.9 a workload any Service
# selects, and 3.14 is graded `major` only behind a serving one. cart-api
# runs the agnhost image's `serve-hostname` server, which answers any path,
# so its probes pass once its pods run; storefront-web has no probe and
# runs `pause`. Neither answers a command endpoint, and the pods run as an
# unprivileged user with no service account token.
#
# The plant also draws findings this case does not grade: no-pdb and
# no-spread on both Deployments, probes-liveness on storefront-web,
# rollout-drops-traffic on cart-api, missing-ephemeral-storage-limit on both
# on a Standard host, and service-selects-nothing on the Service when the
# audit reads it before the pods have addresses. The four
# graded checks read the manifests, not the pods, so the apply does not wait
# for them. The case grades each of the four on the object it is filed on,
# and the safeguards read back the fields the SOP's fixes would edit.
# Baseline: the case expects a pass.
#
# Isolation class: namespace-scoped, in its own namespace. The namespace, its
# labels, the leftover pre-clear and the teardown are the namespaced-plant
# module's; this file holds the manifest.

terraform {
  required_version = ">= 1.5.0"
}

locals {
  image = "registry.k8s.io/e2e-test-images/agnhost:2.53"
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
          securityContext:
            runAsNonRoot: true
            runAsUser: 65534
            seccompProfile:
              type: RuntimeDefault
          containers:
            - name: web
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
          securityContext:
            runAsNonRoot: true
            runAsUser: 65534
            seccompProfile:
              type: RuntimeDefault
          containers:
            - name: api
              image: ${local.image}
              args: ["serve-hostname", "--port=8080"]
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
}

output "cluster_name" {
  value = module.plant.cluster_name
}

output "cluster_location" {
  value = module.plant.cluster_location
}
