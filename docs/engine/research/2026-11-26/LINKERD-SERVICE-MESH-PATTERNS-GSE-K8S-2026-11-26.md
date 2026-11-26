# Linkerd Production Service Mesh Patterns for Containerized GSE Workloads

**Date:** 2026-11-26  
**Skill Executed:** `/antigravity-skills:linkerd-patterns`  
**Target Namespace & Workloads:** `gse-ml` (`gse-web-bff`, `gse-stage5-compiler`, `gse-ml-inference`)  
**Scope Note:** Self-contained Linkerd service-mesh reference for future Kubernetes-hosted GSE model/API containers (`meshTLS`, per-route golden metrics, retry budgets, canary splits). Note that live GSE web production currently runs serverlessly on Vercel (`apps/web`).

---

## 1. Control Plane & Proxy Injection Installation

```bash
# Install Linkerd CLI and validate cluster prerequisites before installing CRDs
curl --proto '=https' --tlsv1.2 -sSfL https://run.linkerd.io/install | sh
linkerd check --pre

# Install Linkerd CRDs and control plane (automatic zero-config mTLS enabled by default)
linkerd install --crds | kubectl apply -f -
linkerd install | kubectl apply -f -
linkerd check

# Optional observability extension (golden metrics: success rate, p99 latency, RPS)
linkerd viz install | kubectl apply -f -
```

### Namespace Injection (`01-namespace.yaml`)
```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: gse-ml
  annotations:
    linkerd.io/inject: enabled
```

---

## 2. Per-Route Metrics, Timeouts & Retry Budgets (`02-service-profile.yaml`)

Protect downstream inference/compiler pods against retry storms during game-day traffic spikes: mark idempotent read routes (`GET`) retryable under a strict `retryBudget` (`20%`), while keeping state-mutating card compilation (`POST`) **non-retryable** so duplicate runs cannot occur.

```yaml
apiVersion: linkerd.io/v1alpha2
kind: ServiceProfile
metadata:
  name: gse-stage5-compiler.gse-ml.svc.cluster.local
  namespace: gse-ml
spec:
  routes:
    - name: GET /healthz
      condition:
        method: GET
        pathRegex: /healthz
      timeout: 1s
      isRetryable: true
    - name: GET /v1/dossiers/{gameId}
      condition:
        method: GET
        pathRegex: /v1/dossiers/[^/]+
      responseClasses:
        - condition:
            status:
              min: 500
              max: 599
          isFailure: true
      timeout: 3s
      isRetryable: true
    - name: POST /v1/compile-card
      condition:
        method: POST
        pathRegex: /v1/compile-card
      timeout: 15s
      isRetryable: false
  retryBudget:
    retryRatio: 0.2
    minRetriesPerSecond: 5
    ttl: 10s
```

---

## 3. Zero-Trust Authorization (`Server` + `ServerAuthorization`) (`03-authz-policy.yaml`)

Enforce identity-verified `meshTLS` communication so ONLY `gse-web-bff` and `gse-ml-inference` service accounts can invoke `gse-stage5-compiler` (denying lateral pod access inside the cluster).

```yaml
apiVersion: policy.linkerd.io/v1beta1
kind: Server
metadata:
  name: gse-stage5-compiler-http
  namespace: gse-ml
spec:
  podSelector:
    matchLabels:
      app: gse-stage5-compiler
  port: http
  proxyProtocol: HTTP/1
---
apiVersion: policy.linkerd.io/v1beta1
kind: ServerAuthorization
metadata:
  name: allow-gse-bff-only
  namespace: gse-ml
spec:
  server:
    name: gse-stage5-compiler-http
  client:
    meshTLS:
      serviceAccounts:
        - name: gse-web-bff
          namespace: gse-ml
        - name: gse-ml-inference
          namespace: gse-ml
```

---

## 4. Canary Rollout & Header-Based Routing (`04-canary-and-httproute.yaml`)

### Weighted `TrafficSplit` (`90%` V66-Props Stable / `10%` V67 SGP Copula Canary)
```yaml
apiVersion: split.smi-spec.io/v1alpha1
kind: TrafficSplit
metadata:
  name: gse-ml-inference-canary
  namespace: gse-ml
spec:
  service: gse-ml-inference
  backends:
    - service: gse-ml-inference-stable
      weight: 900m
    - service: gse-ml-inference-v67
      weight: 100m
```

### Header-Targeted `HTTPRoute` (Shadow/Internal QA Bypass)
```yaml
apiVersion: policy.linkerd.io/v1beta2
kind: HTTPRoute
metadata:
  name: gse-ml-inference-v67-route
  namespace: gse-ml
spec:
  parentRefs:
    - name: gse-ml-inference
      kind: Service
      group: core
      port: 8080
  rules:
    - matches:
        - path:
            type: PathPrefix
            value: /v1/sgp
        - headers:
            - name: x-gse-engine-track
              value: v67-canary
      backendRefs:
        - name: gse-ml-inference-v67
          port: 8080
    - matches:
        - path:
            type: PathPrefix
            value: /v1/
      backendRefs:
        - name: gse-ml-inference-stable
          port: 8080
```

---

## 5. Operational Verification & Debugging Commands

```bash
# Confirm proxy sidecar injection and mTLS identity across gse-ml pods
linkerd check --proxy -n gse-ml
linkerd identity -n gse-ml

# Inspect live golden metrics (SR, RPS, p50/p95/p99 latency) and service edges
linkerd viz stat deploy -n gse-ml
linkerd viz routes deploy/gse-stage5-compiler -n gse-ml
linkerd viz edges deploy -n gse-ml

# Live traffic tap between BFF and Stage-5 compiler during staging tests
linkerd viz tap deploy/gse-web-bff -n gse-ml --to deploy/gse-stage5-compiler
```
