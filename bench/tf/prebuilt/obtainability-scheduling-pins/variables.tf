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

variable "host_cluster_name" {
  type        = string
  description = "Name of the cluster the scenario is planted on; arrives as TF_VAR_host_cluster_name from the runner."
}

variable "host_cluster_location" {
  type        = string
  description = "Region or zone of host_cluster_name."
}

variable "project_id" {
  type        = string
  description = "GCP project holding host_cluster_name; empty means the gcloud default project."
  default     = ""
}

variable "prow_build_id" {
  type        = string
  description = "Prow BUILD_ID of the run creating this infra"
  default     = ""
}

variable "prow_pull_number" {
  type        = string
  description = "Pull request number the run belongs to"
  default     = ""
}

variable "namespace" {
  type        = string
  description = "Namespace the scenario's workloads are planted in. The case's checks name the same namespace. Its own, so another case's namespace left Terminating on the same host cluster cannot stop this plant."
  default     = "seeded-scheduling-pins"
}

variable "pinned_zone_name" {
  type        = string
  description = "Name of the Deployment whose pods are pinned to one zone and whose HPA may floor at one replica; the case's checks name it."
  default     = "search-api"
}

variable "pinned_hpa_name" {
  type        = string
  description = "Name of the HPA over the zone-pinned Deployment, with minReplicas 1."
  default     = "search-api"
}

variable "fixed_name" {
  type        = string
  description = "Name of the Deployment with two replicas, no spreading and an HPA whose minReplicas equals its maxReplicas; the case's checks name it."
  default     = "report-api"
}

variable "fixed_hpa_name" {
  type        = string
  description = "Name of the HPA with minReplicas equal to maxReplicas."
  default     = "report-api"
}

variable "service_name" {
  type        = string
  description = "Name of the Service that selects both Deployments' pods."
  default     = "backend"
}
