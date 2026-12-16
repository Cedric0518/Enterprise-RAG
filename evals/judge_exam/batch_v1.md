# Judge exam, batch v1

For each answer, replace `?` after **Verdict:** with `correct` or `incorrect`, judging as the
benchmark does: correct if the answer is broadly aligned with the gold answer, with no
factual conflict or wrong number. Add a short note when the case is not obvious.

---

## 1. qst_0053 (basic)

**Question:** What metric label allowlist and caps did the SRE team decide for v1 shadow traffic metrics to prevent high-cardinality issues (including limits for route and experiment labels)?

**Gold answer:** For v1 shadow traffic *metrics* (time-series), the team set this metric-label allowlist:

**A) Always allowed (low-cardinality):** deployment_mode, region, model_id, quant_profile, rubric_version, metric_name (from a fixed bundle), variant (control|shadow), outcome_class.

**B) Allowed only with guardrails (capped/bucketed):**
- route_id: only top **50 routes per tenant per day**, otherwise route_id="__other__" (and can be dropped entirely under cardinality protection mode)
- rollout_id: limited to active rollouts
- experiment_id: max **10 active experiments per tenant**, otherwise experiment_id="__inactive__"
- prompt_tokens_bucket: coarse buckets.

**C) Explicitly forbidden as metric labels (event-only):** tenant/customer identifiers, request_fingerprint/request_id/trace_id, prompt_id/prompt_hash, headers/custom tags, raw error strings, and model_version/build IDs.

**Gold facts:**
- For v1 shadow traffic time-series metrics, the SRE team defined a metric-label allowlist to prevent high-cardinality issues.
- Always-allowed low-cardinality labels were: deployment_mode, region, model_id, quant_profile, rubric_version, metric_name (from a fixed bundle), variant (control or shadow), and outcome_class.
- route_id was allowed only with guardrails: keep only the top 50 routes per tenant per day, otherwise set route_id to __other__ (and route_id can be dropped entirely under cardinality protection mode).
- rollout_id was allowed only with guardrails: limited to active rollouts.
- experiment_id was allowed only with guardrails: maximum 10 active experiments per tenant, otherwise set experiment_id to __inactive__.
- prompt_tokens_bucket was allowed only with guardrails: use coarse buckets.
- Explicitly forbidden as metric labels (event-only) were: tenant or customer identifiers, request_fingerprint/request_id/trace_id, prompt_id/prompt_hash, headers or custom tags, raw error strings, and model_version/build IDs.

**Answer to grade:**

> The SRE/eng-sre thread (Document 3) settled the v1 metric label list as follows.
> 
> **A) Always allowed**
> - deployment_mode
> - region
> - model_id (Redwood catalog ID)
> - quant_profile
> - rubric_version
> - metric_name (from the fixed v1 bundle)
> - variant (control|shadow)
> - outcome_class
> 
> **B) Allowed with guardrails (caps/bucketing)**
> - route_id: only the top 50 routes per tenant per day are emitted. All other routes become `route_id="__other__"`. Exact route_id stays in sampled events.
> - experiment_id: at most 10 active experiments per tenant. Everything else becomes `experiment_id="__inactive__"`.
> - rollout_id: bounded by the number of active rollouts.
> - prompt_tokens_bucket: coarse buckets only.
> 
> **C) Event-only, forbidden as metric labels**
> - tenant_id/customer_id
> - request_fingerprint, request_id, trace_id
> - prompt_id, prompt_hash
> - headers and custom tags
> - raw errors
> - model_version/build id
> 
> **Additional decisions**
> - If the route count exceeds the cap while the system is in "cardinality protection mode", route_id is dropped entirely.
> - The emitter implements a global cap and emits `shadow_cardinality_dropped_total{reason=...}` when protection trips.
> - CI lint/tests fail the build if the metric label set doesn't match the allowlist.

**Verdict:** correct

**Note:**

---

## 2. qst_0347 (project_related)

**Question:** For an air-gapped on-prem restore into a brand new cluster, what do we need to install before running restore apply, and what will the installer check and report if those prerequisites are missing?

**Gold answer:** For an air-gapped on-prem restore into a brand new cluster, install the prerequisite CRDs/operators from the offline bundle before running restore apply: cert-manager (with installCRDs=true), external-secrets, and the Redwood control-plane CRDs (via the Redwood control-plane/CRD chart) so CustomResources like Certificate, ExternalSecret, and RedwoodTenant are recognized. If these prerequisites are missing, the installer's restore apply preflight will stop before applying anything, check cluster connectivity plus CRD/GVK readiness (and other preflight items like version compatibility, artifact integrity, and key/storage access), and it will print the exact missing CRDs/GVKs with remediation hints and write a redacted restore report marked as a preflight failure.

**Gold facts:**
- Before running restore apply on an air-gapped on-prem restore into a brand new cluster, install prerequisite CRDs/operators from the offline bundle: cert-manager (with installCRDs=true), external-secrets, and the Redwood control-plane CRDs (via the Redwood control-plane/CRD chart).
- These prerequisites are needed so CustomResources like Certificate, ExternalSecret, and RedwoodTenant are recognized by the cluster before restore apply.
- If prerequisites are missing, restore apply preflight will stop before applying anything.
- If prerequisites are missing, the preflight will check cluster connectivity and CRD/GVK readiness.
- If prerequisites are missing, the installer will report the exact missing CRDs/GVKs and include remediation hints.
- If prerequisites are missing, the installer will write a redacted restore report marked as a preflight failure.

**Answer to grade:**

> **What to install before `restore apply` (fresh air-gapped cluster)**
> 
> Everything comes from the offline bundle. Nothing can be fetched at restore time, and the installer does not fetch charts or images either. Verify the bundle's signature and checksums first. The sequence below is the workaround Redwood SRE gave MedData Systems (SUP-18421).
> 
> 1. Confirm the CRDs are missing: `kubectl get crd | egrep '(cert-manager|external-secrets|platform.redwood.ai)'`.
> 2. Install cert-manager from the bundle with CRDs enabled: `helm upgrade --install cert-manager ./charts/cert-manager -n cert-manager --create-namespace --set installCRDs=true`. Do not use `--skip-crds`.
> 3. Install external-secrets from the bundle: `helm upgrade --install external-secrets ./charts/external-secrets -n external-secrets --create-namespace`.
> 4. Install the Redwood control-plane chart, which lays down the Redwood CRDs (e.g. `platform.redwood.ai`): `helm upgrade --install redwood-control-plane ./charts/redwood-control-plane -n redwood-system --create-namespace`.
> 5. Confirm the CRDs exist: `kubectl get crd | egrep '(cert-manager.io|external-secrets.io|platform.redwood.ai)'`.
> 6. Run `restore apply`.
> 
> If CRs were partially applied by an earlier failed run, delete them before re-running to avoid immutable-field conflicts.
> 
> The generic runbook does the same in Step 2: install the Redwood CRDs (`redwood-crds`) and the minimal control-plane chart (`restore.enabled=true`) before restoring. Also have the internal registry or preloaded images, backup storage access, and decryption key access (local KMS/HSM or offline unwrap) ready.
> 
> Secret material is not restored, only references. The secrets must be available from your secret manager after restore.
> 
> **What the installer checks and reports**
> 
> - **Observed behavior in 1.9.3-private:** The restore failed at the "Apply Kubernetes objects" stage. The errors were "no matches for kind … ensure CRDs are installed first" for `RedwoodTenant`, `ExternalSecret` and `Certificate`. The summary read `stage=apply_k8s_objects status=failed applied=214 failed=17` with the hint "install required CRDs and re-run restore". The customer called this message generic.
> - **Newer `restore apply` workflow (PR-489 / ENG-9822):**
>   - Preflight covers cluster connectivity, namespace/CRD readiness, version compatibility, storage access and artifact integrity. It also checks KMS reachability and key access.
>   - The CRD check is a hard stop by default. It checks the required GVKs, prints the exact missing resources, and adds remediation hints with a link to the runbook.
>   - Failures are categorized as preflight, artifact, restore or validation, with exit codes 2, 3, 4 and 5 respectively.
>   - A JSON validation report is produced.
> - **Compatibility gates:** Version compatibility runs before any destructive action. Errors include `RWBI-RESTORE-0007` (format too old) and `RWBI-RESTORE-0008` (format too new). The CRD check suggests `kubectl get crd | grep redwood`.
> - **Status:** Explicit CRD preflight listing and bootstrap improvements were logged as follow-ups for the next installer and docs release (SUP-18421; ENG-9822).

**Verdict:** correct

**Note:**

---

## 3. qst_0199 (semantic)

**Question:** After a recent refactor to request grouping and the per request memoization layer, what is the specific risk if the cache key canonicalization now treats a trailing slash differently between callers, especially in a multi customer environment?

**Gold answer:** If cache key canonicalization strips vs. preserves a trailing slash inconsistently, two different callers (or even different tenants) can end up mapping distinct requests to the same KV-cache entry. In a multi-customer environment this can cause cross-tenant cache collisions/cache poisoning, leading to incorrect or leaked responses and silent correctness issues.

**Gold facts:**
- If cache key canonicalization inconsistently strips versus preserves a trailing slash, distinct requests can map to the same KV-cache entry
- In a multi-customer environment, this can cause cross-tenant cache collisions or cache poisoning
- Such cross-tenant cache collisions can lead to incorrect responses or leaked responses and silent correctness issues

**Answer to grade:**

> The documents don't describe a "request grouping / per-request memoization" refactor specifically, but they show the risks of trailing-slash handling that differs between callers or code paths:
> 
> - **Duplicate keys and cache thrash:** "/a/b" and "/a/b/" produce different keys for the same logical prefix. This fragments cache entries, drops hit rate (miss rate ~0.82 in one incident) and causes eviction churn and p95/p99 latency spikes (~120ms → 700-900ms) (Doc 1).
> - **Wrong cached data served:** If write and read paths normalize the slash differently, a lookup can match the wrong entry. In one incident a 768-d vector from a compact model was returned for a 1536-d request, with mismatched TTLs (Doc 3). Batch and single paths that canonicalize the prefix differently (one strips the slash, one hashes the raw string) also gave inconsistent hits and misses, and dimension mismatches (Doc 4).
> - **Multi-customer risk:** Inconsistent or weakened canonicalization without a per-tenant salt or namespace can make different logical prefixes map to the same key across tenants. A canonicalization regression plus no tenant salt caused cross-tenant cache hits (~1.3% of requests), which served incorrect or stale completions (Doc 10). Keeping customer_id in the key and testing for cross-customer collisions is the safeguard (Docs 9, 10).
> 
> Mitigations in the documents: normalize the prefix at both ingress and the key writer, make normalization idempotent across read and write, include the model and a tenant namespace or salt in the key, and add fuzz and unit tests for slash edge cases.

**Verdict:** correct

**Note:**

---

## 4. qst_0058 (basic)

**Question:** In the email thread about renewing the feature flag vendor for Redwood, what peak burst capacity was proposed in the multi year renewal option SLA?

**Gold answer:** The 24-month (multi-year) renewal option proposed a peak throughput SLA supporting bursts up to 4 million evaluations per minute.

**Gold facts:**
- The 24-month multi-year renewal option proposed a peak throughput SLA supporting bursts up to 4 million evaluations per minute.

**Answer to grade:**

> Option B (24-month) in the LaunchDarkly renewal thread proposed a peak throughput SLA for bursts of up to 4M evaluations/min.

**Verdict:** correct

**Note:**

---

## 5. qst_0328 (intra_document_reasoning)

**Question:** In the recent Performance Management and PIP handbook overhaul, what passing score do managers need on the quiz and what is the due date for completing the required microlearning assignment?

**Gold answer:** Managers must score at least 80% on the quiz, and the required microlearning assignment is due by 2026-06-05.

**Gold facts:**
- Managers must score at least 80% on the quiz.
- The required microlearning assignment is due by 2026-06-05.

**Answer to grade:**

> Managers need to score at least 80% on the 6-question quiz. The required microlearning, "PIP Documentation & Calibration (Managers)", is due 2026-06-05.

**Verdict:** correct

**Note:**

---

## 6. qst_0045 (basic)

**Question:** What is the estimated compressed size for the customers requested 12 month structured audit log export for their SIEM privacy scan?

**Gold answer:** SRE estimated the 12-month structured audit export for prod-us-east to be about 120GB compressed (depending on the event retention window).

**Gold facts:**
- SRE estimated the 12-month structured audit log export for prod-us-east to be about 120GB compressed
- The estimate depends on the event retention window

**Answer to grade:**

> Approximately 120 GB compressed (SRE estimate for the 12-month prod-us-east export, which depends on the event retention window and was extrapolated from a 7-day sample).

**Verdict:** correct

**Note:**

---

## 7. qst_0217 (semantic)

**Question:** In a customer owned cloud network peered to our control plane, why would big model artifact downloads over long lived encrypted multiplexed streams start hanging after a transit vendor policy change, then immediately work again when the node packet size limit is lowered?

**Gold answer:** The transit provider's policy change caused ICMP "Fragmentation Needed" (Type 3, Code 4) messages to be filtered or rate-limited, so Path MTU Discovery failed and larger TCP/TLS/HTTP2 packets for big shard range downloads blackholed, leaving long-lived multiplexed streams stalled until timeout. Lowering the worker node MTU (e.g., to 1400) reduced packet sizes so they no longer exceeded the path MTU, avoiding the need for those ICMP messages and allowing streaming to complete normally.

**Gold facts:**
- A transit provider policy change caused ICMP Fragmentation Needed (Type 3 Code 4) messages to be filtered or rate-limited on the path.
- Because those ICMP messages were blocked, Path MTU Discovery failed and larger TCP/TLS/HTTP2 packets for big artifact downloads exceeded the path MTU and were blackholed, causing long-lived multiplexed streams to hang until timeout.
- Lowering the worker node MTU (for example to 1400) reduced packet sizes so they no longer exceeded the path MTU, avoiding reliance on ICMP Fragmentation Needed and allowing downloads to complete normally.

**Answer to grade:**

> The most likely cause is a Path MTU Discovery (PMTUD) blackhole. The transit vendor's policy change filters or rate-limits the ICMP "Fragmentation Needed" messages (Type 3, Code 4) that PMTUD depends on (Docs 1, 4, 6, 8).
> 
> **How it happens**
> - Packets are sent with DF (Don't Fragment) set. Large TLS records and HTTP/2 or gRPC DATA frames, such as range fetches of big model shards, produce segments larger than the real path MTU. Tunnel overhead from IPsec, GRE or an MSS clamp lowers that MTU below the node's 1500 (Docs 1, 3, 6, 8).
> - An intermediate router drops the oversized segment and generates the ICMP message. The provider, firewall or NAT drops, rate-limits or rewrites it before it reaches the sender (Docs 1, 3, 4).
> - The sender never learns to shrink its segments. It keeps retransmitting the same oversized packets and the connection stalls. The HTTP/2 stream is left half-open, and the client eventually times out with errors such as UNAVAILABLE or ECONNRESET (Doc 1).
> - Small requests still work because their packets fit within the path MTU. Large sequential or ranged downloads and large TLS records hit the blackhole (Docs 1, 6).
> - Long-lived multiplexed HTTP/2 connections push large frames, which makes the failure more visible (Doc 1).
> 
> **Why lowering the node MTU or MSS fixes it immediately**
> A lower MTU or MSS, for example 1350–1400, keeps every packet under the path MTU. Nothing needs fragmentation, so the connection no longer depends on the missing ICMP messages (Docs 1, 3, 4, 8).
> 
> **Other mitigations**
> - Allow ICMP Type 3 Code 4 through the transit path.
> - Clamp MSS on the NAT or tunnel endpoint.
> - Cap TLS record size or use smaller range sizes (Docs 1, 6, 8).

**Verdict:** correct

**Note:**

---

## 8. qst_0367 (project_related)

**Question:** For an enterprise ticket like SUP-1842 where streaming disconnects happen in us-east, when should we escalate from a Support bridge to a formal incident and post a status page update, and what customer update cadence and credits wording should we use?

**Gold answer:** Escalate from a Support bridge to a formal incident (#incidents) and open a status page incident when the issue is no longer customer-specific triage and meets any of the comms-alignment criteria (default to YES unless explicitly waived by IC + CS leadership). Concretely, move to #incidents and treat as incident-worthy if any are true: (1) suspected or confirmed multi-customer impact (2+ customers with the same symptom in the same region/model within 60 minutes, or duplicate inbound volume), (2) evidence or strong suspicion of regional/service degradation even if only one enterprise customer reported first, based on telemetry such as streaming resets/truncations >= 0.5% of streams for 10 minutes, 5xx >= 2% for 10 minutes, timeouts >= 1% for 10 minutes, or p95 latency >= 2x baseline for 15 minutes (do not wait for perfect metrics if impact is credible), (3) mitigation requires coordinated on-call action that changes production behavior (rollback, traffic shift, routing/fallback changes, capacity moves) or you need cross-team coordination/comms roles, (4) tier-critical impact (Enterprise/Dedicated/Private) where SLA or credits concerns are expected, or (5) impact persists beyond ~15 minutes without quick mitigation (if uncertain, open a cautious "Investigating" status incident). Once in #incidents, keep the Support bridge only for customer-specific coordination and mirror the IC as the source of truth.

Customer update cadence for Enterprise: if P0, first response within 15 minutes (24/7) and meaningful updates every 30 minutes while active; if P1, first response within 30 minutes (24/7) and updates every 60 minutes while actively mitigating. For any declared incident, mirror the IC/comms lead cadence and always include the next update time; if you are blocked or there is no change, still send a time-based "still investigating/monitoring, next update at X" update.

Credits wording: do not promise credits and do not write "SLA breach" or any admission of fault. Use: "If youd like to request service credits per your agreement, were reviewing the incident timeline and observed impact against the applicable SLA terms and can confirm any applicable credits once the impact assessment is finalized." For SUP-1842 specifically, if pressed, commit only to a decision timeline: "Well get back to you by Wednesday, Feb 11." Any goodwill credit or credit amount requires CS leadership approval (Jasmine Liu; coordinate via Rachel Kim) and route any contract interpretation to Legal (Sofia Mendes); default credit application is a billing adjustment on the next invoice unless CS leadership explicitly approves mid-cycle.

**Gold facts:**
- Escalate from a Support bridge to a formal incident in #incidents and open a status page incident when the issue is no longer customer specific triage and meets comms alignment criteria, defaulting to escalating unless explicitly waived by the Incident Commander and Customer Success leadership.
- Treat the issue as incident worthy if there is suspected or confirmed multi customer impact, such as two or more customers with the same symptom in the same region or model within 60 minutes or a spike in duplicate inbound reports.
- Treat the issue as incident worthy if there is evidence or strong suspicion of regional or service degradation even if only one enterprise customer reported first, based on telemetry.
- Example telemetry thresholds that justify incident escalation include streaming resets or truncations at or above 0.5 percent of streams for 10 minutes, 5xx errors at or above 2 percent for 10 minutes, timeouts at or above 1 percent for 10 minutes, or p95 latency at or above 2x baseline for 15 minutes.
- Do not wait for perfect metrics to escalate if customer impact is credible.
- Treat the issue as incident worthy if mitigation requires coordinated on call action that changes production behavior, such as rollback, traffic shift, routing or fallback changes, or capacity moves, or if cross team coordination and comms roles are needed.
- Treat the issue as incident worthy if the impact is tier critical for Enterprise or Dedicated or Private customers where SLA or credits concerns are expected.
- Treat the issue as incident worthy if impact persists beyond about 15 minutes without quick mitigation, and if uncertain open a cautious Investigating status incident.
- Once in #incidents, keep the Support bridge only for customer specific coordination and use the Incident Commander as the source of truth for updates.
- For Enterprise customer communications, if severity is P0, provide the first response within 15 minutes (24/7) and meaningful updates every 30 minutes while active.
- For Enterprise customer communications, if severity is P1, provide the first response within 30 minutes (24/7) and updates every 60 minutes while actively mitigating.
- For any declared incident, mirror the Incident Commander or comms lead cadence and always include the next update time, even if there is no new information.
- Credits wording should not promise credits and should not state an SLA breach or include admissions of fault.
- Use credits language like: If youd like to request service credits per your agreement, were reviewing the incident timeline and observed impact against the applicable SLA terms and can confirm any applicable credits once the impact assessment is finalized.
- If pressed on credits for a specific ticket, commit only to a decision timeline rather than a credit outcome.
- Any goodwill credit or credit amount requires Customer Success leadership approval.
- Default credit application is a billing adjustment on the next invoice unless Customer Success leadership explicitly approves mid cycle.

**Answer to grade:**

> **Escalate from a Support bridge to #incidents (formal incident)**
> - Move when any of these is true: multi-customer or multi-region impact; error rate or latency suggesting service degradation; a coordinated rollback or mitigation is needed; a status page update is anticipated; or you need an IC and comms lead (Doc 1).
> - Don't wait for a second customer if dashboards show a problem (Doc 5).
> - For streaming, the telemetry trigger is stream resets or truncations ≥0.5% of streams for 10 minutes, or a sudden step increase. Other triggers are 2+ customers reporting the same symptom in the same region/model within 60 minutes, and enterprise contract risk (Doc 4).
> - The Bridge Lead proposes escalation and on-call SRE/Eng confirms. When in doubt, escalate (Doc 1).
> - When moving, post "Escalating to #incidents due to <reason>", hand off the context, and link the incident channel in the SUP ticket (Doc 1).
> 
> **Status page**
> - Post one if two or more customers are affected with platform-level symptoms, or if a critical tier (Enterprise/Dedicated/Private) is affected where SLA concerns are expected, even if the blast radius is limited (Doc 6).
> - Post one if impact persists beyond 15 minutes with no quick mitigation, or if traffic shifts, fallbacks or rollbacks are underway. Use judgment on these (Doc 6).
> - The IC and Support Lead decide within 10 minutes of confirmation. If uncertain, default to opening a status incident with cautious "Investigating" language (Doc 6).
> - The IC must approve the first public update. Support must not post unilaterally (Docs 1, 6).
> - Use the Streaming — US East component name, state the symptom and scope, and give a next-update time. Don't name customers or promise resolution times (Doc 10).
> 
> **Customer update cadence**
> - Enterprise P0: a target of every 30 minutes during active mitigation, with a "checkpoint" or holding update if nothing has changed. Phrase it as a target, not a promise. P1 is hourly (Doc 3).
> - Docs 7 and 2 describe hourly updates once stable, and a 30–60 minute target during active mitigation.
> - Don't promise ETAs unless the IC approves them (Doc 6).
> 
> **Credits wording**
> - Never write "SLA breach" in Support comms unless Legal has approved it and the contract calculation is done (Docs 2, 8).
> - Don't proactively offer credits in the incident email. If asked, say: "We take this seriously and will evaluate service credits per your agreement once we finalize the incident timeline and impact assessment" (Doc 9).
> - Legal-approved phrasing: "We experienced a service degradation impacting streaming stability in us-east" and "We're reviewing your request under our service credit policy" (Doc 2).
> - A goodwill credit must be documented as goodwill, not as an SLA admission. It requires VP CS approval (Docs 2, 9).

**Verdict:** correct

**Note:**

---

## 9. qst_0128 (basic)

**Question:** When are production changes normally allowed to be deployed, and what are the default business hours change window?

**Gold answer:** Production changes are normally deployed during the default change window and are not allowed during declared change freezes. The default business-hours change window is weekdays 09:00-16:00 local time for the primary owning team.

**Gold facts:**
- Production changes are normally deployed during the default change window.
- Production changes are not allowed during declared change freezes.
- The default business-hours change window is weekdays 09:00 to 16:00 local time for the primary owning team.

**Answer to grade:**

> Documents give different windows, so there is no single company-wide answer. The most directly relevant one is the Production Change Management Standard (Hosted API and Console), which sets the default window at **weekdays 09:00–16:00 local time for the primary owning team**. Changes are prohibited during declared change freezes, and additional restrictions apply when error budgets are low.
> 
> Other documents state different defaults:
> - Model-version/runtime changes (Hosted and Dedicated): preferred Tue–Thu, 09:00–14:00 PT. Private deployments must follow the customer's change window.
> - Operational safeguards doc: 09:00–17:00 PT on weekdays.
> - Operations Toolkit: Mon–Thu 02:00–05:00 PT for low-latency services.
> - Cross-domain workbook: standard deploys 07:00–22:00 local business time on weekdays.
> - Cross-company operating guides: 02:00–04:00 UTC.
> - Permission and Procurement Guidance Hub: 02:00–05:00 PT.
> - Request Flows blueprint: routine non-disruptive changes Mon–Fri 03:00–06:00 UTC.
> - Operational Catalog: low-risk infra Mon–Thu 10:00–18:00 PT.

**Verdict:** correct

**Note:**

---

## 10. qst_0441 (completeness)

**Question:** For an enterprise Redwood Private deployment upgrade, what is the complete go/no-go gate (required validations, required approvals, and required customer communications) mandated by Redwood's internal standards?

**Gold answer:** Redwood's internal go/no-go gate for an enterprise Redwood Private production deployment upgrade requires that, at least 24h before the maintenance window, there is a change record created from the Private Upgrade Change Request template with a single named Change Owner and confirmed customer-side Change Approver and Operator contacts who will be present. The change record must document current and target versions (installer, operator/controller, runtime images, charts), the exact supported upgrade path (default N-1 to N; no unsupported major skips), and any model/runtime compatibility notes for pinned models. Rollback readiness must be demonstrated with recent backups (control-plane config state such as values/helm releases/operator CRs, any Redwood-managed PVs if present, and documentation of customer external dependencies like DB/SSO/KMS), locally available rollback artifacts (previous installer bundle, prior image tags, prior values files), a written rollback plan with commands and a time-to-rollback/time-to-restore estimate, and an explicit rollback decision point in the window plan. Preflight validations must be run and attached as evidence (standard preflight output) covering cluster capacity and node readiness, storage class/PV health, DNS and egress reachability for image pulls (or offline bundle availability where applicable), TLS/certificate status, and required Kubernetes API versions present (no deprecated APIs that will break charts). Observability readiness must be confirmed: Redwood has dashboard/alert visibility during the window (temporary access if needed) and the watch signals are available at minimum for control plane API error rate, inference 5xx, P95 latency on primary routes, and GPU utilization plus OOM/restart rates.

At window start, the Change Owner may record GO in the change record only after all required sign-offs are linked and complete: Change Management approvals per risk level (Private production upgrades are at least High), SRE SLO/error budget impact review is completed with evidence (30-day error budget remaining and explicit risk acceptance if below 25%, capacity/headroom check, monitoring watch list and alert routing to active on-call, rollback feasibility and the decision point, and confirmation of no overlapping high-risk changes), Security and Compliance sign-off is completed if triggered (auth/SSO/JWT/mTLS, RBAC/privileged accounts, TLS/cert management/trust stores, audit logging pipeline/retention/integrity, new third-party images/dependencies with digests and scan summary, or network boundary changes), and Customer Success acknowledges customer readiness and the comms plan. Final technical readiness at T=0 must be reconfirmed: preflight has no red blockers (and any yellow warnings have an owner and mitigation), there are no open Redwood-side P0/P1 incidents that would reduce ability to respond or rollback, and any change-freeze exception is approved and linked.

Customer communications must also be ready at GO time per the Planned Maintenance Comms SOP: a Customer Success-approved maintenance notice has been sent via the agreed channel with the required lead time (minimum 48h for enterprise; longer lead times may apply per risk tier), including the window in the customers timezone, expected impact, rollback posture/thresholds, required customer participation, and escalation contacts; internal heads-up has been posted at least 48h prior in #eng-oncall and #customer-success with customer name, window, change owner, link to the change record, and whether security sign-off is required (and per Private release gating, internal comms also go to #eng-releases); the window-start message is prepared to confirm backout plan and next update time; progress updates are planned at a 30-minute cadence with immediate updates for rollback or risk escalation; and an all-clear message is drafted for after the post-upgrade verification window. For Private upgrades, customer-specific maintenance is communicated directly to the customer and not posted to the public status page unless contractually required.

**Gold facts:**
- At least 24 hours before the maintenance window, a change record must be created using the Private Upgrade Change Request template.
- The change record must name a single Change Owner.
- The change record must include confirmed customer-side Change Approver and Operator contacts who will be present during the window.
- The change record must document current and target versions for installer, operator/controller, runtime images, and charts.
- The change record must document the exact supported upgrade path (default N-1 to N) and disallow unsupported major version skips.
- The change record must document any model/runtime compatibility notes for pinned models.
- Rollback readiness must include recent backups of control-plane config state (such as values, helm releases, and operator CRs).
- Rollback readiness must include backups of any Redwood-managed persistent volumes if present.
- Rollback readiness must include documentation of customer external dependencies such as DB, SSO, and KMS.
- Rollback readiness must include locally available rollback artifacts such as the previous installer bundle, prior image tags, and prior values files.
- Rollback readiness must include a written rollback plan with commands and an estimate for time to rollback or restore.
- Rollback readiness must include an explicit rollback decision point in the window plan.
- Preflight validations must be run and attached as evidence (standard preflight output).
- Preflight validations must cover cluster capacity and node readiness.
- Preflight validations must cover storage class and PV health.
- Preflight validations must cover DNS and egress reachability for image pulls or confirm offline bundle availability where applicable.
- Preflight validations must cover TLS and certificate status.
- Preflight validations must confirm required Kubernetes API versions are present and that no deprecated APIs will break charts.
- Observability readiness must be confirmed such that Redwood has dashboard and alert visibility during the window (including temporary access if needed).
- At minimum, watch signals must be available for control plane API error rate, inference 5xx rate, P95 latency on primary routes, and GPU utilization plus OOM and restart rates.
- At window start, GO can be recorded by the Change Owner only after all required sign-offs are linked and complete.
- Change Management approvals per risk level are required and Private production upgrades are at least High risk.
- An SRE SLO and error budget impact review must be completed with evidence before GO.
- The SRE review must include the 30-day error budget remaining and explicit risk acceptance if it is below 25 percent.
- The SRE review must include a capacity and headroom check.
- The SRE review must confirm monitoring watch list and alert routing to active on-call.
- The SRE review must cover rollback feasibility and the rollback decision point.
- The SRE review must confirm there are no overlapping high-risk changes.
- Security and Compliance sign-off is required if triggered by relevant scope changes.
- Security and Compliance triggers include changes involving auth/SSO/JWT/mTLS, RBAC or privileged accounts, TLS/cert management or trust stores, audit logging pipeline/retention/integrity, new third-party images/dependencies (with digests and scan summary), or network boundary changes.
- Customer Success must acknowledge customer readiness and the communications plan before GO.
- At T=0, final technical readiness must reconfirm that preflight has no red blockers and that any yellow warnings have an owner and mitigation.
- At T=0, it must be confirmed there are no open Redwood-side P0 or P1 incidents that would reduce the ability to respond or roll back.
- Any required change-freeze exception must be approved and linked before GO.
- Before GO time, a Customer Success-approved maintenance notice must be sent via the agreed channel with the required lead time (minimum 48 hours for enterprise).
- The customer maintenance notice must include the maintenance window in the customers timezone, expected impact, rollback posture/thresholds, required customer participation, and escalation contacts.
- At least 48 hours prior, an internal heads-up must be posted in #eng-oncall and #customer-success with customer name, window, change owner, link to the change record, and whether security sign-off is required.
- Internal communications for Private release gating must also go to #eng-releases.
- A window-start message must be prepared that confirms the backout plan and the next update time.
- Progress updates must be planned at a 30-minute cadence with immediate updates for rollback or risk escalation.
- An all-clear message must be drafted for after the post-upgrade verification window.
- For Private upgrades, customer-specific maintenance is communicated directly to the customer and is not posted to the public status page unless contractually required.
- An SRE SLO and error-budget impact review must be attached, including 30-day error budget status with explicit risk acceptance if below 25 percent, capacity headroom, alert routing and on-call coverage, rollback feasibility and decision point, and confirmation of no overlapping high-risk changes.
- Before declaring GO, the Change Owner must confirm there are no Redwood-side P0 or P1 incidents that would impair response or rollback.
- At least 24 hours before the maintenance window, preflight validations must be completed with evidence, covering cluster or node capacity and readiness, PV or storage health, DNS or egress for image pulls, TLS or certificate expiry, and required Kubernetes APIs or lack of breaking deprecations.

**Answer to grade:**

> **Go/No-Go gate for an enterprise Redwood Private upgrade**
> 
> **1. Required validations (technical gates)**
> - **Supported upgrade path:** the compatibility policy must pass (default N-1 → N). Unsupported paths are blocked.
> - **Upgrade plan:** generate and store `plan.json` plus a human summary. Imperative-only upgrades are not allowed.
> - **Risk score and tier:** record Impact + Complexity + Environment sensitivity (Low 3–4, Medium 5–6, High 7–9) in the change record.
> - **Blocking prechecks must pass:**
>   - Kubernetes health.
>   - Control-plane connectivity.
>   - RBAC/auth, including OIDC reachability.
>   - Storage headroom: ≥20% free and ≥10 GiB free (whichever is larger), plus snapshot space.
>   - DB connectivity and privileges, with a bounded lock timeout.
>   - Version compatibility.
>   - Artifact availability (offline bundle checksum/signature verified).
>   - TLS/DNS: certificates not expiring within 14 days.
> - **Warning prechecks:** acknowledge them in the change record, with an owner and mitigation.
> - **Backup:** must complete successfully before any irreversible step. It must be encrypted, have a documented restore procedure, and meet retention (7 days standard, 30 days regulated). Attach `backup-report.json`.
> - **Rollback readiness:**
>   - Rollback command, hooks and post-rollback checks are defined.
>   - Previous installer bundle, image tags and values files are available.
>   - A rollback decision point is stated in the window plan.
> - **Observability readiness:**
>   - Dashboards and alerts are visible during the window.
>   - Signals available: control plane error rate, inference 5xx, P95 latency, GPU/OOM/restarts.
> - **Final readiness:**
>   - No red blockers.
>   - No open P0/P1 incidents on the Redwood side.
>   - Any active change freeze has an approved, linked exception.
> - **Auditability:** retain the plan, precheck report, backup report, upgrade/rollback reports, installer logs and audit events. The support bundle must include upgrade traces.
> - **Release-level CI evidence:** N-1→N happy path, precheck failure injection, migration lock timeout simulation, and a rollback run after a mid-upgrade failure.
> 
> **2. Required approvals (recorded with name and timestamp before "apply")**
> - **Release Engineering (required):** artifacts match the manifest, the CI baseline is met, and offline bundle verification is done where applicable.
> - **SRE (required):** prechecks are clean or warnings acknowledged, monitoring is in place, and the rollback path is viable.
> - **SRE SLO/error budget review:** completed, or a documented risk acceptance.
> - **Security/Compliance (conditional):** required for the High tier, regulated environments, and changes to auth/RBAC/audit/TLS/dependencies, backup handling, encryption, or secrets/KMS.
> - **Infrastructure (conditional):** required for changes to storage, networking or cluster requirements.
> - **Customer Success:** owner acknowledges the comms plan and customer readiness.
> - **Change Management:** approvals completed per the change management policy. Upgrades to customer production Private clusters are High risk, so they need the team lead, a named SRE approver, a Customer Success approver, and Security if triggered.
> - **Go/No-Go record:** the Change Owner explicitly records "GO" in the change ticket at window start, confirming approvals, rollback readiness, monitoring and comms.
> - **Exceptions:** require Release Engineering lead + SRE lead, plus Security for regulated or high-tier customers.
> 
> **3. Required customer communications**
> - **Notice timing:**
>   - Low risk: at least 48 hours before, and confirm the window.
>   - Medium: 5 business days before, including operator actions and a verification checklist.
>   - High: 10 business days before, with a readiness call and agreed evidence expectations.
>   - The Comms SOP recommends T-5 business days and a minimum of T-48h for enterprise.
> - **Notice content:**
>   - Window in the customer's timezone.
>   - Expected impact.
>   - Rollback posture and trigger criteria.
>   - Success criteria.
>   - Required customer participation.
>   - Redwood escalation contacts.
> - **Approval:** Customer Success must approve the enterprise customer-facing notice.
> - **Customer contacts:** confirm the customer Change Approver and Operator.
> - **Internal comms:** post to #eng-releases and #eng-oncall at T-24h for Medium/High and T-2h for Low. The Comms SOP also calls for an internal heads-up at T-48h in #eng-oncall and #customer-success.
> - **During the window:**
>   - Send a "starting now" message.
>   - Give progress updates every 30 minutes, with immediate updates on any rollback.
>   - Confirm the escalation path.
> - **After the window:** an all-clear message is drafted and sent after the verification window.
> - **Status page:** do not post Private maintenance on the public status page.
> 
> **4. In-window stop points and rollback triggers**
> - **Gate A (within 10 minutes of the control plane upgrade):**
>   - Operator/controller pods are Ready.
>   - Control plane API is healthy.
>   - No restart loops.
> - **Gate B (within 15 minutes of the data plane rollout):**
>   - Runtime pods are stable.
>   - A synthetic inference request completes.
>   - The customer smoke test passes.
> - **Gate C:** hold for 30 minutes of steady state.
> - **Rollback triggers:**
>   - Inference 5xx above the customer baseline +5% for more than 5 minutes.
>   - P95 latency regression over 30% for more than 10 minutes.
>   - Auth/RBAC failures.
>   - Audit pipeline break, if contractually required.
>   - Control plane cannot reconcile.

**Verdict:** incorrect

**Note:**

---

## 11. qst_0447 (completeness)

**Question:** What is Redwood Inference's complete end-to-end process for shipping an emergency serving-runtime hotfix to production (Hosted + Dedicated), including required approvals, checklists, rollout/rollback steps, and mandatory customer communications?

**Gold answer:** To ship an emergency **serving-runtime hotfix** to production (Hosted + Dedicated), Redwood Inference follows this end-to-end process:

1) **Open the emergency change + record the minimum checklist** (in a Linear/Jira ticket and the incident timeline/thread): state the fix hypothesis, what's changing (code/config/infra), blast radius (Hosted regions, Dedicated clusters/customers, model families), risk assessment (security/data/perf), a **rollback plan with explicit triggers**, and who owns post-change monitoring; ensure an incident channel/thread exists with an identified IC.

2) **Get required approvals (no exceptions):** two-person approval from **(a) IC (or SRE on-call)** and **(b) the serving-runtime Service Owner (or delegate)**, recorded in PR review/incident thread/change record. Add scenario-based approvals as applicable: **Security on-call** (security/exploit), **Product on-call/PM** (customer-visible behavior changes), and **Customer Success Escalation Manager (CSEM)** when Dedicated/customer maintenance coordination is required.

3) **Prepare the hotfix PR (Serving Runtime Hotfix Runbook):** cut `hotfix/runtime-<YYYYMMDD>-<short-issue>`, cherry-pick only the minimal fix, update the Runtime Hotfixes changelog, open a PR (prefer release branch), and obtain emergency reviews from **runtime on-call + SRE on-call (or IC)**; include incident link, risk, rollback, and rollout owners.

4) **Build + supply-chain sign artifacts (mandatory):** run the approved hotfix build pipeline to produce the new runtime image in the production registry plus **SBOM** and **provenance attestation**, and **verify cosign signatures/attestations before rollout**; image signing cannot be skipped (SBOM delay is only allowed with Security on-call approval and must be attached within 4 hours).

5) **Validate before rollout (minimum required even in Sev-1):** run unit tests for the affected module, one perf canary for a representative model, and a stress test matching the incident pattern; record results in the PR confirming error-rate improvement, **no >10% p95 regression** (same workload), and no increase in OOM/GPU reset counters.

6) **Post rollout notes to the incident channel:** new runtime image tag, expected rollout impact (restarts/brief resets), the **canary target**, and **rollback criteria** (metrics + customer symptom). A canary is required unless explicitly waived by IC (with rationale recorded).

7) **Roll out to Hosted (Platform/SRE; Hosted Rollout + Rollback Procedure):** announce rollout start + tag; set `runtime_image_tag=<new-tag>` and sync via ArgoCD (`hosted-runtime`). Roll out in order **us-west-2a canary (10%) → us-west-2 (50%) → us-east-1 (50%) → eu-central-1 (50%) → global**, monitoring each step for at least 15 minutes (success rate, p95 for top routes, GPU OOM, router fallback, error-budget burn). **Rollback immediately** by reverting to the last-known-good tag and ArgoCD syncing if 5xx/stream aborts persist >5 min, OOM spikes >2× baseline, p95 regresses >20% for >10 min, crash loops appear, or customer reports correlate with rollout start; announce rollback and next steps in the incident channel.

8) **Roll out to Dedicated (Infra + CSEM; Dedicated Cluster Hotfix Rollout Notes):** collect required inputs (customer/cluster ID, current/target tags, expected restart impact, rollback tag, scope), obtain approvals (**IC/SRE + Dedicated service owner + CSEM sign-off on messaging**), and **communicate to customers** (unless IC explicitly waives due to active outage): state brief interruption risk, provide a rollout window, and describe rollback criteria in plain language. Canary one Dedicated cluster first (prefer internal dogfood/lowest-traffic with CSEM approval) and validate ~30 minutes (success rate, p95, OOM, restart frequency, customer health checks); then schedule remaining clusters, rolling **no more than 3 in parallel unless IC approves**. Per cluster: confirm comms sent, update Helm `runtime_image_tag`, ArgoCD sync `dedicated-<cluster-id>-runtime`, watch for CrashLoopBackOff, run customer smoke checks (chat/embeddings/streaming). If rollback triggers hit, revert the tag, restart if needed, and **notify the customer immediately** (CSEM).

9) **Mandatory Sev-1 customer communications (Status Page + Customer Notifications):** IC owns accuracy/cadence; CSEM owns direct enterprise/Dedicated outreach; initial acknowledgment **within 10 minutes**, updates **every 30 minutes** while impact continues, and a resolution message **within 15 minutes** of confirmed mitigation. Each update must include customer symptoms, affected surfaces (regions/clusters/models), mitigation steps, ETA with confidence level, and any workarounds; provide a post-incident summary within **1 business day** (required for enterprise).

10) **Post-change closeout:** update the incident timeline with start/change/outcome, record cluster/region outcomes, and within **2 business days** complete incident follow-up (what changed and why it worked), document any release-process deviations/corrective actions, remove temporary flags/throttles (with owner + deadline), and create a task to promote the hotfix into the next regular release.

**Gold facts:**
- An emergency serving-runtime hotfix requires opening an emergency change ticket and recording a minimum checklist: fix hypothesis, what is changing (code/config/infra), blast radius (Hosted regions and Dedicated clusters/customers), risk assessment (security/data/perf), an explicit rollback plan with triggers, and a named owner for post-change monitoring, with an incident channel/thread and identified incident commander (IC).
- Required approvals for an emergency serving-runtime hotfix are two-person approval from (a) the IC or SRE on-call and (b) the serving-runtime Service Owner (or delegate), recorded in the PR review or incident thread/change record.
- Additional scenario-based approvals apply: Security on-call for security or exploit risk, Product on-call or PM for customer-visible behavior changes, and a Customer Success Escalation Manager (CSEM) when Dedicated or customer maintenance coordination is required.
- The hotfix PR process includes cutting a hotfix branch, cherry-picking only the minimal fix, updating the runtime hotfixes changelog, and opening a PR (prefer the release branch) that includes incident link, risk, rollback plan, and rollout owners, with emergency reviews from runtime on-call and SRE on-call (or IC).
- Before rollout, the hotfix build must produce a new runtime image in the production registry along with SBOM and provenance attestation, and cosign signatures/attestations must be verified; image signing cannot be skipped, and any SBOM delay requires Security on-call approval and must be attached within 4 hours.
- Minimum pre-rollout validation is required even in Sev-1: unit tests for the affected module, a performance canary for a representative model, and a stress test matching the incident pattern, with results recorded (including error-rate improvement, no more than 10 percent p95 regression on the same workload, and no increase in OOM/GPU reset counters).
- Before executing rollout steps, the incident channel must be updated with the new runtime image tag, expected rollout impact (restarts/brief resets), the canary target, and rollback criteria; a canary is required unless explicitly waived by the IC with rationale recorded.
- Hosted rollout is executed by Platform/SRE by setting runtime_image_tag to the new tag and syncing via ArgoCD for hosted-runtime, with rollout in order: us-west-2a canary (10 percent), then us-west-2 (50 percent), us-east-1 (50 percent), eu-central-1 (50 percent), then global.
- Hosted rollout requires monitoring each step for at least 15 minutes using metrics including success rate, p95 for top routes, GPU OOM, router fallback, and error-budget burn.
- Hosted rollback is performed by reverting to the last-known-good tag and ArgoCD syncing if any rollback trigger occurs, and the rollback plus next steps must be announced in the incident channel.
- Hosted rollback triggers include: 5xx or stream aborts persisting more than 5 minutes, OOM spikes more than 2x baseline, p95 latency regressing more than 20 percent for more than 10 minutes, crash loops, or customer reports correlating with rollout start.
- Dedicated rollout is executed by Infra with CSEM involvement, after collecting required inputs (customer/cluster ID, current/target tags, expected restart impact, rollback tag, and scope) and obtaining approvals from IC/SRE, the Dedicated service owner, and CSEM sign-off on customer messaging.
- For Dedicated, customers must be communicated to (unless the IC explicitly waives due to active outage), including brief interruption risk, a rollout window, and rollback criteria in plain language.
- Dedicated rollout must canary one cluster first (prefer internal dogfood or lowest-traffic with CSEM approval) and validate for about 30 minutes using metrics including success rate, p95, OOM, restart frequency, and customer health checks.
- After Dedicated canary validation, remaining clusters are scheduled with no more than 3 clusters in parallel unless the IC approves more.
- Per Dedicated cluster, execution includes confirming customer communications were sent, updating Helm runtime_image_tag, ArgoCD syncing dedicated-<cluster-id>-runtime, monitoring for CrashLoopBackOff, and running customer smoke checks (chat/embeddings/streaming).
- If Dedicated rollback triggers are hit, the tag is reverted (and restarted if needed) and the customer must be notified immediately by CSEM.
- Mandatory Sev-1 customer communications include use of a Status Page and customer notifications, with the IC owning accuracy and cadence and the CSEM owning direct enterprise/Dedicated outreach.
- Sev-1 communications timing requirements are: initial acknowledgment within 10 minutes, updates every 30 minutes while impact continues, and a resolution message within 15 minutes of confirmed mitigation.
- Each Sev-1 customer update must include customer symptoms, affected surfaces (regions/clusters/models), mitigation steps, ETA with confidence level, and any workarounds.
- A post-incident summary is required within 1 business day for enterprise customers.
- Post-change closeout includes updating the incident timeline with start/change/outcome and recording region/cluster outcomes, completing incident follow-up within 2 business days (what changed and why it worked), documenting release-process deviations and corrective actions, removing temporary flags/throttles with an owner and deadline, and creating a task to promote the hotfix into the next regular release.

**Answer to grade:**

> **Emergency serving-runtime hotfix: Hosted + Dedicated (compiled from the documents)**
> 
> **1. When it applies and the approvals required**
> - Use an emergency change when there is a Sev-1/Sev-2 incident, imminent outage, security exploit, or data-loss risk (Docs 4, 5, 9).
> - Two-person approval is required before production impact (Docs 4, 5).
>   - Approver 1: the Incident Commander (IC) or Primary/On-call SRE.
>   - Approver 2: the Serving Runtime Eng on-call or Runtime EM, or the Service Owner.
>   - Security on-call is added for security fixes.
>   - Product on-call or the PM is added for customer-visible behavior changes.
>   - The Customer Success escalation manager (CSEM) is added for Dedicated/Private changes needing customer coordination.
> - Slack approvals are allowed but must be copied into the EPC record afterwards (Doc 5).
> 
> **2. Prechecks and checklist**
> - Record the hypothesis, blast radius (Hosted regions, Dedicated clusters/customers, model families), rollback plan with an explicit trigger, risk assessment, what is changing (code, config or infra), and the post-change monitoring owner (Doc 4).
> - Confirm customer impact, a rollback path (previous build/tag), monitoring (success rate, p95 latency, crash-loop/health), and the customer comms plan (Doc 5).
> - Create or link a ticket and a GitHub PR, record approvals, and update the incident timeline (Doc 4).
> 
> **3. Build the hotfix (Doc 9)**
> 1. Cut the branch `hotfix/runtime-<YYYYMMDD>-<short-issue>`.
>    - Cherry-pick only the minimum fix commits.
>    - Update the CHANGELOG.
> 2. Open a PR against the release branch.
>    - Reviewers are runtime on-call plus SRE on-call (or the IC).
>    - The PR description includes the incident link, hypothesis, risk, rollback and rollout owners.
> 3. Build and sign artifacts per hotfix-build-and-signing: the runtime image, an SBOM (CycloneDX) and a provenance attestation. Unsigned artifacts or a missing SBOM must not ship.
> 4. Validate the fix, recording results in the PR:
>    - Unit tests for the affected module.
>    - One perf-canary run.
>    - One stress test at the incident-triggering pattern.
>    - Error rate improves, p95 latency regresses by no more than 10%, and there is no increase in OOM or GPU resets.
> 5. Post rollout notes in the incident channel: the new image tag, expected impact, canary target, and rollback criteria.
> 6. Hand off to the rollout owners.
>    - Hosted goes to Platform/SRE.
>    - Dedicated goes to Infra plus the CSEM.
> 
> **4. Rollout constraints**
> - Use a canary (one Hosted region or one Dedicated cluster) wherever possible. If none is possible, document why and get IC sign-off (Doc 4).
> - Do not bundle unrelated changes into one emergency change record (Doc 4).
> 
> **5. Dedicated rollout (Doc 8)**
> - Gather the customer name and cluster ID, current, target and rollback image tags, the impact statement, and whether the issue is customer-specific or global.
> - Approvals are IC or SRE on-call, the Dedicated service owner, and CSEM sign-off on messaging.
> - Canary on one cluster first, preferably internal dogfood or the lowest-traffic customer, with CSEM approval.
>   - Validate for 30 minutes: success rate, p95 latency, GPU OOM, restart frequency, and customer health checks.
>   - Do not roll more than 3 clusters in parallel unless the IC approves.
> - Per cluster:
>   1. Confirm comms were sent (the IC may waive this during an active outage).
>   2. Set `runtime_image_tag` in the helm values.
>   3. Apply via the ArgoCD app `dedicated-<cluster-id>-runtime`.
>   4. Watch for CrashLoopBackOff.
>   5. Run smoke checks on the chat, embeddings and streaming completion routes.
> 
> **6. Rollback**
> - Roll back immediately when the triggers are met, without waiting for the update cadence (Doc 9).
>   - Announce the rollback in the incident channel and update the status page.
> - Example Doc 6 triggers: TTFT p95 regression above 30% in 2 or more regions for 10+ minutes, or error rate above 2%.
> - Hosted:
>   1. Pause the rollout.
>   2. Pin the previous tag via the CI/CD rollback, in the order non-critical or canary regions first, then the rest.
>   3. Verify 5xx rate, GPU utilization, TTFT and tokens/s after each region.
> - Dedicated:
>   1. Revert `runtime_image_tag` to the previous tag.
>   2. Restart the runtime deployment if needed.
>   3. Notify the customer immediately via the CSEM.
> - Keep the incident open until metrics are stable for 30 minutes (Hosted) or 60 minutes (Dedicated) (Doc 6).
> 
> **7. Mandatory customer communications**
> - For user-visible impact, post to the status page and notify Support and Customer Success with the impact summary, the mitigation being deployed, and the next update time (Doc 5).
> - Sev-1 follows the sev1-communication-requirements page (Docs 4, 8).
> - Dedicated customers must also receive (Doc 8):
>   - A note that brief interruptions may occur if runtime pods restart.
>   - A time window, even an approximate one.
>   - Rollback criteria in plain language, for example "if errors increase after deployment, we will revert within 15 minutes".
> 
> **8. Post-change requirements**
> - Within 24 hours, produce the EPC record (what changed, why, approvals, start/stop times, links), the incident link, the deployment identifier, and verification evidence (Doc 5).
> - Document the final runtime version, configuration, and any flags left enabled (Doc 5).
> - Within 2 business days, create the incident-review follow-up (root cause, change made, why it worked), document deviations from normal procedure, and remove temporary flags with an owner and deadline (Doc 4).
> - Record the cluster-by-cluster outcome in the incident timeline, and promote the hotfix into the regular release (Doc 8).
> - Open a follow-up work item for a proper fix and regression tests if the EPC skipped tests, changed behavior, or was a partial rollout (Doc 5).

**Verdict:** incorrect

**Note:**

---

## 12. qst_0017 (basic)

**Question:** What service credit percentages were proposed in the tiered uptime SLA counteroffer for the maritime logistics SaaS customer using dedicated GPU capacity?

**Gold answer:** In Redwood's tiered uptime SLA counteroffer, the proposed service credits were 10% for 99.9-99.95% uptime, 30% for 99.5-99.9%, and 60% for uptime below 99.5%.

**Gold facts:**
- The tiered uptime SLA counteroffer proposed a 10% service credit for 99.9 to 99.95% uptime.
- The tiered uptime SLA counteroffer proposed a 30% service credit for 99.5 to 99.9% uptime.
- The tiered uptime SLA counteroffer proposed a 60% service credit for uptime below 99.5%.

**Answer to grade:**

> For Horizon Quay (the maritime logistics SaaS customer), Redwood's counterproposal was a baseline 99.95% SLA with quarterly reconciliation and this tiered credit schedule:
> - 99.9–99.95% uptime: 10% service credit
> - 99.5–99.9% uptime: 30% service credit
> - Below 99.5% uptime: 60% service credit
> 
> Redwood also wants a maximum cap of 6 months' fee. This proposal was sent to legal.

**Verdict:** correct

**Note:**

---

## 13. qst_0360 (project_related)

**Question:** Customers behind strict corporate proxies are seeing 4xx failures when the quickstart templates add telemetry tags. What tagging approach and opt-out setting should we use, and how will that affect TTFS and activation KPI measurement?

**Gold answer:** Use proxy-safe, best-effort tagging: don't send new custom X-* telemetry headers by default; if you need attribution, prefer appending a fixed template name+version token to User-Agent (no install_id), and only send the full template tag header when explicitly enabled. Provide an explicit opt-out/disable switch (REDWOOD_TEMPLATE_TELEMETRY_ENABLED=false as the default; when false, send no telemetry headers). With tagging disabled (or if headers are blocked), API-derived per-install TTFS and activation (first_success tied to install_id) will be missing/partial; Analytics can only rely on CLI init/doctor funnel signals and cannot reliably compute TTFS/activation from first tagged request → first_success for those installs.

**Gold facts:**
- Do not send new custom X-* telemetry headers by default; use proxy-safe best-effort tagging.
- If attribution is needed, append a fixed template name+version token to the User-Agent and do not include install_id in that token.
- Only send the full template tag header when telemetry tagging is explicitly enabled.
- Provide an explicit opt-out switch such as REDWOOD_TEMPLATE_TELEMETRY_ENABLED, with the default set to false.
- When REDWOOD_TEMPLATE_TELEMETRY_ENABLED is false, send no telemetry headers.
- If tagging is disabled or headers are blocked by proxies, API-derived per-install TTFS and activation metrics tied to install_id will be missing or partial.
- Without tagged requests, analytics must rely on CLI init/doctor funnel signals and cannot reliably compute TTFS or activation from first tagged request to first_success for those installs.

**Answer to grade:**

> The documents disagree on some details, so I note the conflicts below.
> 
> **Tagging approach**
> - Make header-based tagging opt-in and default OFF. Enable it only with `REDWOOD_TEMPLATE_TELEMETRY=1` (or `true`). Templates must work normally and send no telemetry headers when it is off. Docs 3, 5, 6, 7 and 9 agree on this.
> - Keep the tag low-cardinality and fixed. Values come from template constants, with no user-supplied content and no PII.
> - The gateway allowlists and validates the headers (PR #18421). This only helps once traffic reaches Redwood, so it cannot fix a proxy that rejects the header first.
> - The header formats in the documents differ:
>   - Doc 1: a single `x-redwood-template-tags` header.
>   - Doc 3: `X-Redwood-Template: <id>@<version>`.
>   - Docs 6 and 8: `X-Redwood-Template` plus `X-Redwood-Template-Version`.
>   - Doc 9: several `x-redwood-template-*` headers.
>   - This needs reconciling before launch.
> - The incident thread (Doc 4) proposed `User-Agent` tagging as a follow-up, since the edge forwards it unchanged. Doc 8 argued against it because it is messy and gets rewritten. Treat it as an unresolved alternative.
> - Optionally, the template can retry once without telemetry headers if a header-related 4xx occurs, and log a warning (Doc 6).
> 
> **Opt-out setting**
> - Customers affected today should disable tagging and redeploy, or upgrade to the patched template.
> - The disable variable has inconsistent names in the documents:
>   - `REDWOOD_TEMPLATE_TELEMETRY=0` or `off` (Docs 1, 4, 6).
>   - `REDWOOD_TEMPLATE_TELEMETRY_ENABLED=false` (the final name in the incident thread, Doc 4).
> - Pick one name and make sure the docs and the CLI doctor output match.
> - Add a troubleshooting entry: "Corporate proxy rejects unknown headers".
> 
> **Impact on TTFS and activation**
> - Header tags are best-effort, not required for success metrics.
> - Where CLI telemetry is enabled, TTFS starts at `template_init` and activation is measured from there. The API-derived `first_success` still depends on tagged requests.
> - If headers are disabled, TTFS falls back to CLI init events and funnel metrics. The first tagged API request is only a start fallback when tags are present.
> - Retention and weekly active apps need tagged traffic, so they will be undercounted for proxy-restricted enterprise users.
> - Enterprise adoption metrics may be undercounted by design (Doc 5). Self-serve KPIs should still be measurable.

**Verdict:** incorrect

**Note:**

---

## 14. qst_0112 (basic)

**Question:** In the proposed small business token pricing tiers, what is the monthly included token allowance for the plan priced at $25 per month?

**Gold answer:** The $25/month plan (Builder) includes 10 million tokens per month.

**Gold facts:**
- The $25 per month plan includes 10 million tokens per month.

**Answer to grade:**

> The plan priced at $25 per month is the "Builder" tier in the nano-tiering scratchpad, and it includes 10M tokens per month (10 million).

**Verdict:** correct

**Note:**

---

## 15. qst_0016 (basic)

**Question:** What is the company policy for how long contractor access should last by default before it expires, according to the access and permissions playbook?

**Gold answer:** Contractor access is enforced to expire by default after 30 days unless it is renewed.

**Gold facts:**
- Contractor access is set to expire by default after 30 days unless it is renewed.

**Answer to grade:**

> The documents give different default contractor access durations, and none is labeled as *the* "access and permissions playbook":
> 
> - **Access & Ops Playbook (Doc 1):** the default maximum is 90 days for contractors (365 days for employees). Extensions require reapproval.
> - **Vendor Access Provisioning Playbook (Doc 2):** the default is 7 days for contractors unless extended.
> - **Companywide Authorization Manual (Doc 3):** contractor access needs an explicit expiry date, maximum 180 days.
> - **Operations governance (Doc 5):** contractors get a maximum of 30 days without renewal for production systems and data.
> 
> The document that most directly matches the question is Doc 1, the Access & Ops Playbook, which covers the access and permissions lifecycle. It sets contractor access at a default maximum of 90 days, with extensions requiring reapproval.

**Verdict:** incorrect

**Note:**

---

## 16. qst_0259 (semantic)

**Question:** In the disconnected installer package for the on prem product, what are the mandatory items that must exist at the top level of the extracted folder before the installer will accept it (including the signed inventory files and the human instructions file)?

**Gold answer:** At the bundle root (the single directory you extract to), the installer expects these top-level files: `manifest.json` (required), `manifest.sig` (required for signed/normal bundles; only optional for explicitly approved break-glass bundles), and `README.txt` (required).

**Gold facts:**
- The installer checks the bundle root (the single top-level directory you extract to) for required items before accepting the package.
- manifest.json must exist at the top level of the extracted bundle and is required.
- manifest.sig must exist at the top level for signed or normal bundles, and is only optional for explicitly approved break-glass bundles.
- README.txt must exist at the top level of the extracted bundle and is required.

**Answer to grade:**

> The extracted bundle root must contain these top-level items (per the offline bundle format spec, Document 1):
> 
> - `manifest.json` (required): the inventory of the bundle's contents, with hashes.
> - `manifest.sig` (required): the signature over the manifest. It may be omitted only for explicitly approved break-glass bundles.
> - `README.txt` (required): short human instructions, including version and support pointers.
> 
> The five required directories under the bundle root are:
> 
> - `install/`
> - `charts/`
> - `images/`
> - `artifacts/`
> - `config/`
> 
> `images/` must also contain `images.lock`, and the manifest must list it.
> 
> The validation checklist (Document 1) requires `manifest.json`, `manifest.sig`, and `README.txt` to exist. The installer must be pointed at the extracted bundle root directory, not at an archive.
> 
> `manifest.certchain.pem` and `SBOM/` are optional at the top level.

**Verdict:** correct

**Note:**

---

## 17. qst_0353 (project_related)

**Question:** Before we re-enable paging and hook perf-canary into rollout gates, what exact baseline key, min-sample requirements, and incident-bot dedupe key should we enforce to avoid another false-positive alert storm?

**Gold answer:** Baseline comparisons must use the fixed/immutable baseline keyed like-for-like on: model_id + model_version + runtime_build_id + kernel_set_id (kernel selection/version identifier) + hardware_sku, with region and/or capacity_tier only if we explicitly maintain separate baselines for them; explicitly do not include prompt bucket/shape, run_id, route, or other transient labels. Min-samples gate: per key per evaluation window require >=200 successful requests for latency; for tokens/sec require >=200 successful requests AND >=50,000 total generated tokens; if not met, do not change alert state. Incident-bot dedupe key must include: model_id + model_version + runtime_build_id + kernel_set_id + hardware_sku (+ region if present) + metric_type/alert_type + severity.

**Gold facts:**
- Baseline comparisons must use a fixed or immutable baseline keyed on model_id, model_version, runtime_build_id, kernel_set_id, and hardware_sku.
- Region and or capacity_tier should be included in the baseline key only if separate baselines are explicitly maintained for them.
- Prompt bucket or shape, run_id, route, and other transient labels must not be included in the baseline key.
- Min-samples gating: for latency, require at least 200 successful requests per key per evaluation window; otherwise do not change alert state.
- Min-samples gating: for tokens per second, require at least 200 successful requests and at least 50,000 total generated tokens per key per evaluation window; otherwise do not change alert state.
- Incident-bot dedupe key must include model_id, model_version, runtime_build_id, kernel_set_id, hardware_sku, metric_type or alert_type, and severity.
- Region should be included in the incident-bot dedupe key if region is present in the baseline key.

**Answer to grade:**

> Note: the documents are not fully consistent (several are drafts or in-progress discussions). The answer below uses the most authoritative, latest sources: the postmortem's implemented CPAs, ADR-0142 and the final eng-sre decisions.
> 
> **Baseline key**
> - Postmortem (implemented): `model_id`, `model_version`, `runtime_build_id`, `hardware_sku`, `region`. It explicitly excludes prompt bucket, run IDs and other high-cardinality labels.
> - ADR-0142 differs slightly. Its required fields are `model_id`, `model_version`, `runtime_build_id`, `kernel_set_id` and `hardware_sku`. `region` is optional and `capacity_tier` is an optional override.
> - Never key on `prompt_bucket`, `prompt_template_id`, `workload_run_id`, `request_id`, `kernel_id` or the full route.
> - Set `baseline_key_labels` explicitly in canary config.
> - A missing baseline must be treated as "canary unhealthy" (warn once) and regression evaluation for that grouping must stop. It must not fall back to default thresholds.
> - Fixed, versioned baselines are used for paging and gating. Rolling baselines are calibration only. Freeze the baseline during a rollout, and block rolling updates during rollout expansion or schema changes.
> 
> **Min-sample requirements**
> - The sample count is completed or successful canary requests only. Use `sum(increase(perf_canary_observation_total{status="ok"}[window]))` or an equivalent explicit counter, not histogram bucket counts.
> - The min-sample gate must be computed over the same grouping the evaluator uses. This mismatch was a root cause of the storm.
> - ADR-0142 default: at least 200 successful requests per 10m window for latency. For tokens/sec, at least 200 requests AND 50k generated tokens per window.
> - SRE's final decision for the paging rules:
>   - Normal paging path: at least 400 samples over 15m, condition held `for: 3m`, 30m cooldown.
>   - Fast-path (top models only): regression over 35%, at least 120 samples, `for: 2m`.
>   - Warning: at least 120 samples over 10m, `for: 3m`.
> - If samples are insufficient, no alert state change is allowed.
> - If the runtime build tag is missing, warn only (fail closed).
> - Page only on top models, using the control-plane allowlist. Keep tokens/sec warn-only initially.
> - Suppress pages if telemetry lag is high or the baseline is stale after a runtime change.
> 
> **Incident-bot dedupe key**
> - Postmortem (implemented): `model_id`, `model_version`, `region`, `hardware_sku`, `runtime_build_id`, `alert_type`.
> - Other threads argue for a coarser key, such as service, metric, model, region and tier, with severity excluded. This is so that escalation stays in the same thread and the key does not explode during rollouts. They also want `runtime_build_id` and `kernel` shown in the payload, not in the key.
> - Never hash the full payload.
> - Whichever you choose, the key must use only stable, bounded labels. Also:
>   - Use a time-bucketed key.
>   - Apply a cooldown (30–120 min depending on the doc) unless severity escalates.
>   - Post updates and escalations in the same thread.
>   - Aggregate with `sum by (...)` over the identity labels before evaluating.
> 
> **Before re-enabling paging**
> - Run a 7-day warning-only bake (the SRE chat agreed to at least 24h), with baseline hit rate above 99.5% and no unexpected label growth.
> - Re-enable paging for one top model in one region first.
> - Only after that, enable rollout gates, in advisory mode before blocking mode.

**Verdict:** incorrect

**Note:**

---

## 18. qst_0102 (basic)

**Question:** What are the default significance threshold and minimum sample size guidelines for deciding whether a model regression is actionable in the causal regression investigation handbook?

**Gold answer:** The handbook's default significance threshold is a two-sided p-value < 0.01 for primary SLOs. Minimum sample size guidance is 500 requests per slice for high-variance tasks (e.g., chat/long-context) and 100 requests for low-variance tasks (e.g., embeddings or deterministic reranks).

**Gold facts:**
- The causal regression investigation handbook default significance threshold is a two-sided p-value less than 0.01 for primary SLOs.
- The handbook minimum sample size guideline is 500 requests per slice for high-variance tasks (for example, chat or long-context).
- The handbook minimum sample size guideline is 100 requests per slice for low-variance tasks (for example, embeddings or deterministic reranks).

**Answer to grade:**

> Per the Causal Regression Investigation Handbook (Document 1):
> 
> **Significance threshold**
> - Two-sided p < 0.01 for primary SLOs.
> - Use bootstrap CIs for non-normal metrics (BLEU-like or token-level fidelity).
> - The default effect-size threshold for "actionable" is an absolute quality drop ≥ 2% or a relative latency increase ≥ 20%. This can be adjusted per SLO tier.
> 
> **Minimum sample size**
> - 500 requests per slice for high-variance tasks (chat/long-context).
> - 100 requests per slice for low-variance embeddings or deterministic reranks.

**Verdict:** correct

**Note:**

---

## 19. qst_0115 (basic)

**Question:** Why would a tenant start getting rate limit 429 errors on real time chat or streaming endpoints a few minutes after being upgraded to a higher tier, apparently because background catch up jobs consume the newly increased burst allowance first?

**Gold answer:** During the tier promotion there's a short transition window where rate-limiter refill/priority state isn't fully synchronized (an epoch swap caused ~45s refill-assignment lag, and priority weight recalculation is asynchronous). Background flush workers that spin up immediately after the upgrade can temporarily retain an oversized share of the token pool and grab the newly increased burst credits first, draining availability so high-priority chat/SSE routes start returning 429 quota_exhausted within a few minutes.

**Gold facts:**
- During a tier promotion there can be a short transition window where rate-limiter refill and priority state is not fully synchronized
- An epoch swap during promotion can cause about a 45 second lag in refill assignment
- Priority weight recalculation during promotion is asynchronous
- Background flush or catch-up workers can spin up immediately after the upgrade and temporarily retain an oversized share of the rate-limit token pool
- Those background workers can consume the newly increased burst credits first, draining availability so high-priority real time chat or streaming routes return 429 quota_exhausted within a few minutes

**Answer to grade:**

> The documents point to a transition-window race after a tier upgrade. The higher burst allowance isn't applied consistently or in priority order, so background workers drain it before interactive traffic can use it.
> 
> **Main causes (Document 1, the closest match):**
> - **Refill lag during the plan change.** An epoch swap on the rate-controller nodes delayed the window refill by about 45s. Refill assignments weren't synchronized between origin and edge, so background workers claimed the new credits first. The race was reproduced when the controller leader rotates.
> - **Asynchronous priority-weight recalculation.** The background lane kept its older, larger token slice until the weight update finished. This effectively over-allocated tokens to background workers.
> - **Catch-up burst from the orchestrator.** After promotion, many short-lived parallel flush workers start. In the logs, background token rate rose about 8x and the tenant pool fell from ~120k to <4k. Interactive HIGH-priority requests then got `429 quota_exhausted`. Some of these tokens may also have been misattributed to interactive route pools by edge-side path normalization (signed-url callbacks).
> 
> **Related contributing factors in other tickets:**
> - Edges cache refill counters or token windows, and apply refill only at window boundaries. Stale caches last until TTL expiry (~9 min in one case). Some edges still enforce the old tier's limits. The cause was a lagging or non-atomic broadcast of the top-up from billing to the edges, for example a stalled fanout or a NATS partition (Docs 2, 3, 5).
> - Chat and bulk traffic share one tenant-level quota with no per-route isolation. Heartbeat/health probes and signed-url preflight callbacks are double-counted against it (Docs 2, 8, 10).
> - In-memory token buckets of live sessions were replaced rather than merged during migration (Doc 6).
> 
> **Mitigations:**
> - Pause background workers and resume with low concurrency (~2) for the first 5 minutes, or stagger their starts with jitter.
> - Apply a protected window that favors interactive lanes (e.g., 120s) or a soft-isolate flag that pins interactive routes to a protected burst pool.
> - Configure per-route burst pools and priority weights, and exclude probes from accounting.
> - Purge or force-sync edge refill state. The permanent fixes are transactional, idempotent, ACK'd refill broadcasts.

**Verdict:** correct

**Note:**

---

## 20. qst_0445 (completeness)

**Question:** "What is the complete required content of a production rollout plan for introducing a new LLM model version on Redwood Inference (hosted, dedicated, and private), including required metrics/thresholds, approvals, rollback/fallback rules, and customer-facing communications?"

**Gold answer:** A production rollout plan for a new LLM model version on **Redwood Inference (Hosted, Dedicated, and Private)** must be a published plan (linked from the change ticket, using the canonical template) that includes: **(1) Summary** (what/why/expected impact and on-point owner + Slack), **(2) Scope** (Hosted/Dedicated/Private, regions, request types, customer tiers/allowlists), **(3) Versioning & compatibility** (alias, new immutable version id, backward-compat notes for tool-calling/format/limits, max context/output tokens) and links to **READY_FOR_PROD readiness artifacts** (functional compatibility, performance profile, reliability/failure modes, quality baseline, operational ownership/oncall + dashboards), **(4) Success criteria/guardrails with an explicit pass/fail threshold table and windows** using (or stricter than) the required SLOs: 5xx rate pass **≤ baseline +0.05% over 30m** / fail **> baseline +0.20% over 15m**; timeout rate pass **≤ baseline +0.03% over 30m** / fail **> baseline +0.10% over 15m**; admission rejects pass **≤0.5% over 30m** / fail **>2.0% over 10m**; p95 latency (non-streaming) pass **≤ +5% vs baseline over 30m** / fail **> +10% over 15m**; TTFT (streaming) pass **≤ +10% over 30m** / fail **> +25% over 15m**; long-tail fail **p99 > 2.5× baseline for 10m**; capacity fail **GPU saturation >92% for 15m with rising queue time**; tokens/sec/GPU pass **≥ baseline −3% over 60m** / fail **< baseline −8% over 30m**; cache hit rate pass **within −5% abs over 60m** / fail **within −15% abs over 30m**; quality pass **eval ≥ baseline −0.3** / fail **< baseline −0.7**, plus fail if **2+ reproducible customer quality reports within 24h** (canary/ramp decision windows are **≥30m**, full validation **24h after 100%**), **(5) Monitoring plan** (dashboard links, trace/log queries, alert list and owners) and enabling the **rollout_slo_guard** alert bundle (paged SRE on any fail threshold; notify platform/runtime channels), **(6) Rollout steps/strategy** (canary and ramp schedule with decision points recorded; recommended 0.5%→5%→25%→50%→100% with minimum observation windows; blast-radius controls such as per-region caps, max traffic %, allowlists, concurrency caps; A/B plan if used), **(7) Rollback & fallback rules** that map each fail threshold to an action and explicitly define Router policy requirements-**primary version id, ordered fallback chain (must include prior default when making a new default), health-check gates for automatic fallback (5xx/timeouts/saturation), blast-radius controls, and the rollback target policy id**-plus what happens to in-flight/streaming requests; rollback procedure is restoring the prior policy, setting new version traffic to 0%, and confirming recovery within ~15 minutes (escalate if not), and **automatic fallback must trigger** on sustained fail-threshold 5xx/timeouts/admission rejects (noting fallback can mask quality, so quality guardrails still apply), **(8) Customer communications plan** (who is notified, when, channels, and required message content; links to support tickets/emails) following: always notify **Dedicated customers** getting a new default and **all impacted Private customers**; notify Hosted customers for material behavior changes (format/tool-calling/limits/latency/reliability/safety); timing is **Dedicated ≥5 business days**, **Private per contract (default 10 business days)**, **Hosted ≥72h** for material changes (otherwise release notes); messages must include what/why/when (TZ/duration)/best- & worst-case impact/opt-out or pinning path/support contact/rollback posture, and comms must be reviewed by **Customer Success owner + Inference PM** (plus **Security** for regulated Private), and **(9) Approvals & change window** including change class (1-3), approvers and timestamps, and approved window (Hosted/Dedicated prefer Tue-Thu 09:00-14:00 PT; Private must match customer window): Class 1 requires **Oncall Eng Manager or Platform Eng TL**; Class 2 requires **Platform Eng Manager + SRE oncall delegate + Inference PM**; Class 3 requires **VP Eng (or delegate) + Product Director+ and Security if compliance-impacting**; additional mandatory approvers when triggered include **Solutions Eng lead + Private Deployments Eng TL** (any Private), **Customer Success Director** (SLA/contract impact), and **Security & Compliance** (data residency/retention impact). For **Private** rollouts, the plan must also include customer-approved maintenance windows (local time, approver, downtime requirement), current pinning/opt-out and how long the prior version stays available (**≥30 days unless contract says otherwise**), confirmation rollback artifacts are pre-staged and verified, data residency/retention/telemetry changes, network/identity/RBAC dependencies with customer approval, and customer-specific post-upgrade validation; rollback must occur if fail thresholds hit during the window or if the customer requests it. Finally, the plan must specify **status page/incident comms** triggers (e.g., widespread Hosted impact >15m, Private impact outside window, or rollback after >25% ramp/after notifications) and commit to post-rollout validation and documentation (including outcome notes within 48h).

**Gold facts:**
- A production rollout plan for a new LLM model version on Redwood Inference (Hosted, Dedicated, and Private) must be a published plan linked from the change ticket using the canonical template.
- The plan must include a Summary section describing what is changing, why, expected impact, and the on-point owner and Slack contact.
- The plan must include a Scope section covering Hosted, Dedicated, and Private applicability, regions, request types, and customer tiers or allowlists.
- The plan must include Versioning and compatibility details including the alias, the new immutable version ID, backward compatibility notes (tool-calling, output format, limits), and max context and output tokens.
- The plan must link READY_FOR_PROD readiness artifacts including functional compatibility, performance profile, reliability and failure modes, quality baseline, and operational ownership and oncall with dashboards.
- The plan must include success criteria and guardrails with an explicit pass fail threshold table and evaluation windows using (or stricter than) the required SLOs.
- 5xx rate thresholds must be pass at or below baseline plus 0.05 percent over 30 minutes and fail above baseline plus 0.20 percent over 15 minutes.
- Timeout rate thresholds must be pass at or below baseline plus 0.03 percent over 30 minutes and fail above baseline plus 0.10 percent over 15 minutes.
- Admission reject thresholds must be pass at or below 0.5 percent over 30 minutes and fail above 2.0 percent over 10 minutes.
- Non-streaming p95 latency thresholds must be pass at or below plus 5 percent versus baseline over 30 minutes and fail above plus 10 percent over 15 minutes.
- Streaming TTFT thresholds must be pass at or below plus 10 percent over 30 minutes and fail above plus 25 percent over 15 minutes.
- Long-tail latency must fail if p99 exceeds 2.5 times baseline for 10 minutes.
- Capacity must fail if GPU saturation exceeds 92 percent for 15 minutes with rising queue time.
- Tokens per second per GPU thresholds must be pass at or above baseline minus 3 percent over 60 minutes and fail below baseline minus 8 percent over 30 minutes.
- Cache hit rate thresholds must be pass within minus 5 percent absolute over 60 minutes and fail within minus 15 percent absolute over 30 minutes.
- Quality thresholds must be pass if eval is at least baseline minus 0.3 and fail if eval is below baseline minus 0.7, and must also fail if there are 2 or more reproducible customer quality reports within 24 hours.
- Canary and ramp decision windows must be at least 30 minutes, and full validation must be done 24 hours after reaching 100 percent traffic.
- The plan must include a Monitoring plan with dashboard links, trace and log queries, and a list of alerts and alert owners.
- The plan must enable the rollout_slo_guard alert bundle which pages SRE on any fail threshold and notifies platform and runtime channels.
- The plan must include rollout steps and strategy including a canary and ramp schedule with decision points recorded and a recommended ramp of 0.5 percent to 5 percent to 25 percent to 50 percent to 100 percent with minimum observation windows.
- The rollout strategy must include blast-radius controls such as per-region caps, max traffic percent, allowlists, and concurrency caps, and must include an A B plan if A B is used.
- The plan must include rollback and fallback rules mapping each fail threshold to an action and defining router policy requirements including the primary version ID, an ordered fallback chain that includes the prior default when making a new default, health-check gates for automatic fallback (5xx, timeouts, saturation), blast-radius controls, and the rollback target policy ID.
- The rollback and fallback rules must specify what happens to in-flight and streaming requests.
- The rollback procedure must restore the prior policy, set new version traffic to 0 percent, and confirm recovery within about 15 minutes with escalation if recovery does not occur.
- Automatic fallback must trigger on sustained fail-threshold 5xx, timeouts, or admission rejects, and quality guardrails must still apply even if fallback can mask quality issues.
- The plan must include a customer communications plan specifying who is notified, when, through which channels, and the required message content, with links to support tickets or emails.
- Customer notification requirements must include always notifying Dedicated customers receiving a new default and all impacted Private customers, and notifying Hosted customers for material behavior changes (format, tool-calling, limits, latency, reliability, safety).
- Notification timing requirements must be Dedicated at least 5 business days, Private per contract with a default of 10 business days, and Hosted at least 72 hours for material changes (otherwise via release notes).
- Customer messages must include what, why, when (including time zone and duration), best- and worst-case impact, opt-out or pinning path, support contact, and rollback posture.
- Customer communications must be reviewed by the Customer Success owner and the Inference PM, and also by Security for regulated Private customers.
- The plan must include approvals and change window information including change class (1 to 3), approvers with timestamps, and the approved rollout window.
- Preferred rollout windows must be Tue to Thu 09:00 to 14:00 PT for Hosted and Dedicated, and Private rollouts must match the customer-approved window.
- Class 1 changes require approval from the Oncall Engineering Manager or Platform Engineering Tech Lead.
- Class 2 changes require approval from the Platform Engineering Manager, the SRE oncall delegate, and the Inference PM.
- Class 3 changes require approval from the VP Engineering (or delegate), a Product Director or higher, and Security if compliance-impacting.
- Additional mandatory approvers when triggered include the Solutions Engineering lead and Private Deployments Engineering Tech Lead for any Private rollout, the Customer Success Director for SLA or contract impact, and Security and Compliance for data residency or retention impact.
- For Private rollouts, the plan must include the customer-approved maintenance window details (local time, approver, downtime requirement), current pinning or opt-out and how long the prior version stays available (at least 30 days unless contract says otherwise), confirmation rollback artifacts are pre-staged and verified, data residency, retention, and telemetry changes, network identity RBAC dependencies with customer approval, and customer-specific post-upgrade validation.
- For Private rollouts, rollback must occur if fail thresholds are hit during the window or if the customer requests rollback.
- The plan must specify status page and incident communications triggers including widespread Hosted impact longer than 15 minutes, Private impact outside the approved window, or rollback after more than 25 percent ramp or after notifications.
- The plan must commit to post-rollout validation and documentation including outcome notes within 48 hours.

**Answer to grade:**

> **Required sections of a production rollout plan**
> 
> The Change Management Policy (Doc 5) requires every Class 1–3 rollout plan to link to the mandatory template and include:
> 1. Summary: what is changing, why now, and customer impact.
> 2. Scope: environments, regions, and customer tiers.
> 3. Success criteria and guardrails, with explicit thresholds.
> 4. Monitoring plan: dashboards, alerts, owners.
> 5. Rollout steps: canary, ramp schedule, decision points.
> 6. Rollback and fallback rules, covering what is automatic and what is manual.
> 7. Customer communications plan: who, when, channels.
> 8. Approvals and change window.
> 
> The canonical template (Doc 2) expands this into 10 sections:
> - Summary, including the on-point person and Slack channel.
> - Scope, including request types (chat, completions, embeddings, rerank).
> - Versioning and compatibility: alias, new version ID, backward-compatibility notes, and context/output limits.
> - Success criteria.
> - Monitoring and dashboards: alerts, trace/log queries, and who watches what at each ramp step.
> - Rollout strategy: canary percentage and duration, ramp schedule with timestamps, controls (allowlist, regional caps, concurrency caps), and an A/B plan if used.
> - Rollback and fallback.
> - Customer communications.
> - Approvals.
> - Post-rollout validation: final KPIs, customer feedback, follow-ups.
> 
> Sections that don't apply are marked N/A with a justification. The plan is the source of truth during an incident.
> 
> **Metrics and thresholds (Doc 10)**
> 
> The plan must include a pass/fail table. Thresholds may be stricter than these minimums, but not looser.
> 
> Monitoring windows:
> - Canary decision window: at least 30 minutes.
> - Ramp step window: at least 30 minutes, or 2x the p95 request duration if larger.
> - Full-rollout validation: 24 hours after reaching 100%.
> 
> | Metric | Pass | Fail |
> |---|---|---|
> | 5xx rate | ≤ baseline +0.05% abs over 30 min | > baseline +0.20% over 15 min |
> | Timeout rate | ≤ baseline +0.03% over 30 min | > baseline +0.10% over 15 min |
> | Admission rejects | ≤ 0.5% over 30 min | > 2.0% over 10 min |
> | p95 end-to-end latency (non-streaming) | ≤ +5% vs baseline over 30 min | > +10% over 15 min |
> | Time-to-first-token (streaming) | ≤ +10% over 30 min | > +25% over 15 min |
> | p99 latency | — | > 2.5x baseline for 10 min |
> | GPU saturation | — | > 92% sustained for 15 min with rising queue time |
> | Tokens/sec/GPU | ≥ baseline −3% over 60 min | < baseline −8% over 30 min |
> | Cache hit rate | within −5% abs over 60 min | within −15% abs over 30 min |
> | Internal eval score | ≥ baseline −0.3 | < baseline −0.7 |
> | Customer-reported quality issues | — | 2+ independent reproducible reports within 24 hours |
> 
> Quality guardrails apply even if fallback hides errors.
> 
> Alerting:
> - Enable the `rollout_slo_guard` bundle during any ramp above 0%, scoped to model alias, version ID, and region.
> - It must page SRE oncall for any fail threshold.
> - It must notify #eng-platform and #eng-runtime for elevated error or timeout alerts.
> 
> Customer-specific notes:
> - Dedicated: use customer SLOs if they are stricter, and include per-customer dashboards.
> - Private: if the customer has pinned versions, document customer-approved rollback procedures.
> 
> **Rollback and fallback rules**
> - Rollback trigger conditions must map to the thresholds.
> - Each fail threshold must map to one explicit action: automatic router fallback, manual rollback (restore the prior policy), or pause and investigate. Pause is allowed only for non-customer-impacting signals.
> - The plan must reference the rollback runbook.
> - The plan must state the automatic fallback policy: target versions, ordering, and constraints.
> - The plan must state what happens to in-flight and streaming requests.
> - Rollback must have been tested in staging or a perf-canary.
> - Blast-radius controls must be available: traffic caps, customer allowlist/denylist, and per-region routing controls.
> 
> **Approvals (Doc 5)**
> 
> Approvals are recorded in the plan's Approvals section, along with the change class and the approved window.
> 
> By class:
> - Class 1 (canary ≤5% traffic with immediate rollback): Oncall Eng Manager for the affected service OR Platform Eng TL.
> - Class 2 (>5% traffic impact, new default version, or safety/tool-calling/formatting change): Platform Eng Manager + SRE oncall delegate + Product Manager for inference.
> - Class 3 (global default change, broad impact, or possible contract/compliance violation): VP Engineering (or delegate) + Security (if there is a policy/compliance implication) + Product (Director+).
> 
> Additional triggers, for any class:
> - Private deployments: Solutions Engineering lead + Private Deployments Eng TL.
> - SLA/contract impact: Customer Success Director.
> - Data residency/retention impact: Security & Compliance.
> 
> Change windows:
> - Hosted and Dedicated: preferably Tue–Thu, 09:00–14:00 PT.
> - Private: must align with the customer's window, which is documented in the plan.
> 
> Pre-change checklist:
> - The plan is published and linked from the change ticket.
> - Dashboards and alerts are configured and owned.
> - The rollback path has been tested.
> - Blast-radius controls are available.
> 
> **Customer communications (Doc 3)**
> 
> Who must be notified:
> - Always: any Dedicated customer receiving the new version as default, and any Private customer impacted.
> - Hosted customers: notify when any of these change materially for a commonly used alias:
>   - output format or tool-calling behavior;
>   - context/output token limits;
>   - latency or reliability expectations;
>   - safety behaviors.
> 
> Timing:
> - Dedicated: at least 5 business days before, unless the customer agrees otherwise.
> - Private: per contract, defaulting to 10 business days before.
> - Hosted: at least 72 hours before for material changes; otherwise release notes suffice.
> 
> Required content:
> - What is changing (alias and new version ID).
> - Why (benefit statement).
> - When (date/time, timezone, duration).
> - Impact assessment (best case and worst case).
> - How to opt out or pin a version. Required language: pinning to the old version is available for at least 30 days.
> - How to get help (support channel and escalation path).
> - Rollback posture.
> 
> Channels:
> - Dedicated/Private: email to technical contacts plus a support ticket.
> - Hosted: release notes, optionally email to top impacted organizations.
> - Status page rules apply if an incident or wide impact occurs.
> 
> Reviews and records:
> - Reviewed by the account's Customer Success owner and the Product Manager for inference. Private customers in regulated environments also need Security review.
> - The plan must link the customer ticket(s) and record when the communication was sent.
> 
> **Post-change requirements**
> - Within 48 hours of completing a rollout, add a rollout outcome note covering the final ramp %, any issues, and follow-ups.
> - File follow-up tasks for any threshold violations or customer escalations.
> - Retain rollout plans and approval records for at least 2 years.

**Verdict:** correct

**Note:**

---

## 21. qst_0309 (intra_document_reasoning)

**Question:** After the docs deploy failed due to mkdocs linkcheck reporting broken anchor fragments from an include refactor, what final deploy-bot status was reported once prod was updated?

**Gold answer:** Deploy-bot's final status after prod was updated was: "success, linkcheck warnings only (no broken fragments)."

**Gold facts:**
- After prod was updated, deploy-bot reported a final status of success.
- The final deploy-bot status indicated linkcheck warnings only.
- The final deploy-bot status indicated there were no broken fragments.

**Answer to grade:**

> Document 1 describes the include refactor (PR #4219) failure. After the fix, deploy-bot reported "deploy succeeded: prod docs site updated (yay)", and the final status was: "final status: success, linkcheck warnings only (no broken fragments)."

**Verdict:** correct

**Note:**

---

## 22. qst_0369 (project_related)

**Question:** Why were some Hosted API overload errors missing Retry-After, and what changes and alerts ensure it stays consistent across gateway, routing, and streaming paths going forward?

**Gold answer:** They were missing because the gateway only set Retry-After on overload responses it generated itself (admission control / breaker paths). When overload was triggered downstream (routing or serving runtime) those services returned the correct overload JSON (overload_error / stable error.code) but often did not set headers, and the gateway sometimes passed the response through without normalizing headers. A related edge case was streaming: once an SSE response has started and headers are committed, the gateway cannot reliably add Retry-After, so late overload termination could not fix the header.

The fix was to centralize overload response construction and header normalization in the gateway: for any response mapped/classified as a retryable overload or rate limit condition (per ADR-014 codes like overload_shed / overload_circuit_open / overload_queue_full / overload_dependency_unavailable, and 429 codes like rate_limit_exceeded / concurrency_limit_exceeded), the gateway now sets Retry-After (integer seconds) unless it is already present, while preserving the downstream error.code/message. Correlation IDs were also tightened so clients always get a stable request id (prefer inbound X-Request-ID if provided, otherwise generate one) and the gateway echoes it back (with X-Redwood-Correlation-ID additive during the deprecation window). For streaming, the gateway ensures overload admission/rejection happens before initiating the stream so the HTTP error includes Retry-After; if streaming is already underway, the contract is to provide retry_after_ms in the terminal SSE error event instead of relying on headers.

Going forward, consistency is guarded by explicit observability and canary gates: the gateway emits a retry-after-missing counter (api_gateway.overload.retry_after_missing, with route_group/region/status dimensions) and a presence-rate view, and SRE alerting pages when retry_after_present_rate drops below 98% over 15 minutes for overload-classified responses (with absent-metric guards for regions not yet fully deployed). These checks are part of the rollout/rollback criteria so regressions in Retry-After or correlation headers stop expansion and trigger rollback before they impact more tenants.

**Gold facts:**
- Retry-After was missing because the gateway only set it on overload responses generated by the gateway itself (admission control or breaker paths).
- When overload was triggered downstream in routing or the serving runtime, those services often did not set Retry-After, and the gateway sometimes passed the response through without normalizing headers.
- For streaming (SSE), if the stream had already started and headers were committed, the gateway could not reliably add Retry-After, so late overload termination could not fix the header.
- The fix centralized overload response construction and header normalization in the gateway so overload and rate limit responses get consistent headers.
- For any response classified as a retryable overload or rate limit condition, the gateway now sets Retry-After as integer seconds unless it is already present, while preserving the downstream error code and message.
- For streaming, the gateway ensures overload admission or rejection happens before initiating the stream so HTTP error responses include Retry-After; if streaming is already underway, the terminal SSE error event includes retry_after_ms instead of relying on headers.
- The gateway emits a retry-after-missing counter metric named api_gateway.overload.retry_after_missing (with route_group, region, and status dimensions) and a presence-rate view for Retry-After on overload-classified responses.
- SRE alerting pages when the Retry-After present rate drops below 98% over 15 minutes for overload-classified responses (with guards for regions not fully deployed).
- These observability checks are part of rollout and rollback criteria so regressions in Retry-After stop expansion and trigger rollback before affecting more tenants.

**Answer to grade:**

> **Why it was missing**
> 
> - Retry-After was set only on overload responses generated directly by gateway admission control (e.g., token-bucket 429s). Overload responses from downstream routing/runtime (e.g., queue saturation 503s) carried the correct overload JSON but were passed through without header normalization (Doc 2).
> - Some routes, including chat completions and a subset of streaming paths, also lacked the header, which led to ad-hoc client retries and a retry storm (Doc 1).
> 
> **Changes to keep it consistent**
> 
> - **Shared overload helper:** The gateway builds all overload-class responses (admission shed, breaker open, dependency brownout, and propagated downstream overloads) through one helper. The helper sets Retry-After as integer seconds, the JSON payload, and the correlation ID headers (Doc 1).
> - **Downstream normalization:** The gateway now applies Retry-After to any response the error mapper classifies as overload, regardless of origin. It overwrites or sets the header on mapped overloads but preserves downstream error.code and message (Docs 1, 2). Doc 2 says it applies "unless already set", while Doc 1 says it overwrites, so the two descriptions differ.
> - **Guardrail:** Generic non-overload 5xx responses do not get Retry-After. A guard test covers this, and it is applied only for stable overload codes (Docs 1, 2).
> - **Streaming:** The admission decision now happens before the stream starts, because Retry-After cannot be added once headers are sent. An integration test covers /v1/chat/completions streaming (Doc 1). Doc 3 describes pre-first-byte overloads returning the standard response, with a terminal event if overload occurs after headers are sent.
> - **Correlation IDs:** The gateway prefers an inbound X-Request-ID, otherwise generates one, and returns it in both X-Request-ID and X-Redwood-Correlation-ID (Doc 1).
> - **Tests and rollout:** Unit tests cover header presence and format, and a regression test covers SUP-2860. The fix shipped via hotfix PR-18472 behind a flag, rolled out staging → us-east canary → full us-east and eu-west, with bounded 1–3s values observed (Doc 2).
> 
> **Alerts and metrics**
> 
> - A counter, `api_gateway.overload.retry_after_missing` (dimensions: route_group, region, status), should stay at 0 and is a canary safety check (Doc 1).
> - The runbook alert is `Retry-After missing rate > 0.5% for 5m`. Widespread missing headers are treated as SEV-2, with a short-term workaround of forcing a default Retry-After at the gateway and rolling back the related flag (Doc 4).
> - Related gateway metrics: `gateway_429_missing_retry_after_count` and `gateway_error_missing_request_id_count` (Doc 8), plus Retry-After histograms (Docs 3, 7).

**Verdict:** incorrect

**Note:**

---

## 23. qst_0457 (miscellaneous)

**Question:** Do I need approval to add a large planter or wall mounted art in a Redwood office, and what details should I include in the request?

**Gold answer:** Yes-larger items like floor-standing planters or wall-hung installations over 30 inches in any dimension require approval. Email people-ops@redwood.com with the location, dimensions, weight, and installation/mounting method (and include an owner/contact and maintenance plan as applicable).

**Gold facts:**
- Larger items like floor-standing planters or wall-hung installations over 30 inches in any dimension require approval in a Redwood office.
- Approval requests should be emailed to people-ops@redwood.com.
- The request should include the item location, dimensions, weight, and installation or mounting method.
- The request should include an owner or contact and a maintenance plan if applicable.

**Answer to grade:**

> Yes. Per the Office Art & Plant Guidelines, small desk plants and framed prints need no formal approval, but larger items do. That covers floor-standing planters, freestanding sculptures, and wall-hung installations more than 30" in any dimension. Send a short request to People Ops (people-ops@redwood.com), who own approvals and coordinate with building management.
> 
> **Include in the request:**
> - Location and footprint
> - Dimensions
> - Estimated weight
> - Installation/mounting method
> - Owner and contact
> - Maintenance plan
> - Any needed approvals (building/facilities)
> 
> **Related requirements:**
> - Heavier fixtures need building-approved anchors and sign-off. Adhesive strips rated for drywall are preferred where appropriate.
> - Anything needing power must be scheduled with facilities and IT (facilities@redwood.com).
> - Hanging items in corridors needs Facilities approval and a fire-safety check. Nothing may block egress or emergency signage (from a people-ops chat).
> - Planters should be low-allergen, low-light species such as snake plant or pothos. Avoid high-fragrance plants in kitchens and meeting rooms.
> - Communal plants should be labeled with the owner's name and watering cadence if they are not centrally maintained.
> - Owners are responsible for upkeep.
> 
> Documents 2 and 5 are separate plant-care guidelines. Document 2 covers shared-space plants and Document 5 is the 2027 Desk Jungle update. They add rules for plant trays, toxic plants and pot size, but they do not set a different approval process for large planters.

**Verdict:** correct

**Note:**

---

## 24. qst_0120 (basic)

**Question:** What documents did Silver Birch ScribeCo say they needed from us before they could proceed with using real customer data in their trial?

**Gold answer:** They said legal needed a SOC 2 posture/summary (a SOC2 summary pack) and the full list of sub-processors before they could run the trial with real customer data that includes PII. They also requested a signed DPA as part of what they needed before moving forward.

**Gold facts:**
- Silver Birch ScribeCo said legal needed a SOC 2 posture or summary (a SOC 2 summary pack) before they could proceed with using real customer data in the trial.
- Silver Birch ScribeCo said they needed the full list of sub-processors before they could proceed with using real customer data in the trial.
- Silver Birch ScribeCo requested a signed DPA before moving forward with using real customer data in the trial.

**Answer to grade:**

> Silver Birch ScribeCo (Document 1) said legal wouldn't allow a trial with PII data until they received:
> 
> - **SOC2 posture summary / SOC2 summary pack**: scope, last audit date, and controls mapping. Legal later asked for a full copy of the SOC2 report, or SOC2 plus a bridge letter.
> - **List of sub-processors**.
> - **A DPA (data processing agreement)**: legal prefers it signed before going to production. The CTO said, "We can't move forward until we have a DPA and the sub-processor list — one of our customers requires that."
> 
> They also asked about retention controls and deletion APIs.

**Verdict:** correct

**Note:**

---

## 25. qst_0342 (project_related)

**Question:** Our Key Management Standard says we must not cache plaintext DEKs, but ADR-007 allows a short-lived in-memory DEK cache. What is the actual policy we should follow, and how should we describe DEK caching and KMS outage behavior in customer-facing rotation materials?

**Gold answer:** Follow the Key Management Standard's intent: never persist or long-term cache plaintext DEKs. The only permitted "cache" is the ADR-007 constrained optimization: short-lived, in-process-only reuse of plaintext DEKs that are already in memory for request handling (bounded TTL/size, no disk/DB/distributed cache, disable-able in regulated environments). In customer-facing rotation/outage materials, describe it as: Redwood uses envelope encryption; DEKs are wrapped by the customer's KEK in KMS/HSM; Redwood may retain short-lived in-memory cryptographic material for active workloads but does not rely on indefinite caching of KMS responses. If KMS is unavailable/degraded, operations that require wrap/unwrap may fail fast with explicit errors; Redwood uses timeouts, bounded retries with backoff/jitter, circuit breaker/backpressure to prevent retry storms. Do not promise continued decrypt during a KMS outage or disclose exact timeout/retry/breaker thresholds. During rotation, mention dual-decrypt/rollback, and that we do not fan out across keys on timeout/throttling-only bounded fallback for key-mismatch/InvalidCiphertext-type cases.

**Gold facts:**
- Policy should follow the Key Management Standard intent: never persist or long term cache plaintext DEKs.
- The only permitted DEK caching is the ADR-007 constrained optimization: short lived, in process only reuse of plaintext DEKs already in memory for request handling.
- Permitted DEK reuse must be bounded by TTL and cache size, must not use disk, database, or distributed caches, and must be disableable in regulated environments.
- Customer facing materials should state that Redwood uses envelope encryption and that DEKs are wrapped by the customers KEK in KMS or an HSM.
- Customer facing materials should state that Redwood may retain short lived in memory cryptographic material for active workloads, but does not rely on indefinite caching of KMS responses.
- Customer facing materials should state that if KMS is unavailable or degraded, operations requiring wrap or unwrap may fail fast with explicit errors.
- Customer facing materials should state that Redwood uses timeouts, bounded retries with backoff and jitter, and circuit breaker or backpressure to prevent retry storms during KMS issues.
- Customer facing materials should not promise continued decrypt during a KMS outage and should not disclose exact timeout, retry, or circuit breaker thresholds.
- Rotation materials should mention dual decrypt and rollback behavior.
- Rotation materials should state that on timeout or throttling Redwood does not fan out across keys, and only performs bounded fallback for key mismatch or InvalidCiphertext type cases.

**Answer to grade:**

> **Actual policy to follow**
> 
> The documents conflict, and the conflict is not fully resolved:
> 
> - **Key Management Standard (Doc 1):** It says "MUST NOT cache plaintext DEKs." It allows caching only of key metadata, with bounded TTLs, invalidation on cutover, and rollback behavior. Exceptions require the exceptions process.
> - **ADR-007 (Doc 7, status Published):** Decision 5 allows a restricted in-memory plaintext DEK cache. The cache is limited to the following:
>   - DEKs already in memory for request processing.
>   - Default TTL of 5 minutes, with a bounded size (default 10,000 entries) and LRU eviction.
>   - In-process only, never persisted or shared across hosts, and keyed by hashed identifiers.
>   - Disable-able via config in regulated environments.
>   - Caches longer than 15 minutes need a security exception.
> - **Architecture thread (Doc 6):** The reviewed ADR-007 draft said "no cross-request DEK caching" and "never cache plaintext key material". The published ADR (Doc 7) is looser than that thread. The Key Management Standard says it aligns with ADR-007, but the two do not match on this point.
> 
> **Recommendation:** The documents do not say which one governs. Treat the stricter Standard (no plaintext DEK caching) as the binding rule unless Security Engineering, the owner of the Standard, confirms ADR-007's cache as an approved deviation or grants an exception. Where the cache is used, it must stay within ADR-007's limits. The Standard and ADR-007 should be reconciled formally. Slack threads (Docs 4, 5, 8, 9, 10) propose longer TTLs, disk caches, and outage grace extensions. They are informal and not policy, and some exceed ADR-007's limits.
> 
> **Customer-facing wording** (approved language from the CISO, Doc 3):
> 
> - Redwood uses envelope encryption. A DEK encrypts the data, and the DEK is wrapped by a customer-managed KEK in the customer's KMS/HSM.
> - Redwood "may retain short-lived in-memory cryptographic material" to serve active workloads, for example within a process lifetime. It does not rely on indefinite caching of KMS responses.
> - Redwood treats customer KMS as a critical dependency. If KMS is unavailable, Redwood may be unable to unwrap DEKs for operations that need a KMS call. It fails fast and returns explicit errors rather than risk silent corruption.
> - Guardrails include timeouts, bounded retries with backoff and jitter, circuit breaker, and backpressure. These avoid retry amplification and request storms.
> - Rotation supports a dual-decrypt window and rollback during the cutover window. Rotation is "at least annually" and supports more frequent rotation per customer policy.
> 
> **Do not disclose externally:**
> 
> - Exact timeouts, retry counts, and breaker thresholds.
> - Any implication that Redwood can always decrypt during a KMS outage.
> - A committed quarterly rotation cadence.
> 
> Do not describe cached-DEK reads as a way to keep decrypting during an outage, as Docs 5 and 9 suggest. That would conflict with the approved wording, and the ADR and Standard do not authorize it.

**Verdict:** incorrect

**Note:**

---

## 26. qst_0378 (project_related)

**Question:** What are the current suppression rules and cooldown windows for PLG signals (especially intent-only), and how do they prevent HubSpot task creation after cases like Quartz Commerce?

**Gold answer:** Current PLG task suppression is evaluated before any HubSpot task create and is enforced again in HubSpot via suppression/opt-out fields. Cooldowns (per company + signal_type) block creating another task until: reliability (429/latency) ≥7d, scale/spend thresholds ≥14d, security/compliance intent (SOC2/VPC/Private) ≥30d; intent is also config-driven and defaults to ~14d, with cooldown bypass only on material severity/score increase. Additional suppressions: if an open PLG task exists (ri_plg_signal_task) created in the last 14d, don’t create a new one; if marketing high-touch is active, suppress low-confidence intent tasks; and if customer opt-out/DNC is set, never create tasks and close any open PLG tasks (HubSpot sets a long suppressed_until, e.g., 180d). After Quartz Commerce, intent-only (INTENT_*) is specifically guarded: it cannot create a HubSpot task unless (a) confidence ≥0.85 AND explicit_request=true, or (b) intent is combined with a stronger threshold/supporting product signal (tokens/spend/429s/team expansion etc.); docs-intent-only also needs minimum volume (e.g., 2+ distinct sessions over 48h or intent + a supporting product event). There’s also a 30d suppression after a false_positive disposition. These rules prevent Quartz-style “just browsing” intent from enrolling the ‘create task’ workflow, so the router only updates properties/notes (or just metrics) and HubSpot sees suppressed_until/opt-out and does not create tasks.

**Gold facts:**
- PLG task suppression is evaluated before any HubSpot task creation and is also enforced in HubSpot via suppression or opt-out fields.
- Cooldowns are tracked per company and signal_type and prevent creating another task until the cooldown expires.
- Reliability signals (e.g., 429s or latency) have a cooldown of at least 7 days.
- Scale or spend threshold signals have a cooldown of at least 14 days.
- Security or compliance intent signals (e.g., SOC2, VPC, Private) have a cooldown of at least 30 days.
- Intent signal cooldown is configuration-driven and defaults to about 14 days, with bypass only when there is a material severity or score increase.
- If an open PLG task (ri_plg_signal_task) exists and was created in the last 14 days, a new task is not created.
- If marketing high-touch is active, low-confidence intent tasks are suppressed.
- If customer opt-out or DNC is set, PLG tasks are never created and any open PLG tasks are closed, with HubSpot setting a long suppressed_until (e.g., 180 days).
- After Quartz Commerce, intent-only signals (INTENT_*) cannot create a HubSpot task unless confidence is at least 0.85 and explicit_request is true, or the intent is combined with a stronger supporting product signal (e.g., tokens, spend, 429s, team expansion).
- Docs-intent-only requires minimum volume (e.g., 2+ distinct sessions over 48 hours) or intent plus a supporting product event before creating a task.
- A false_positive disposition triggers a 30-day suppression.
- These rules prevent intent-only browsing from enrolling the create-task workflow by ensuring the router only updates properties or notes while HubSpot sees suppressed_until or opt-out and does not create tasks.

**Answer to grade:**

> Note: the documents describe several overlapping rule sets that differ in detail (e.g., TTLs, thresholds). The shipped MVP and the Quartz-specific fixes are summarized first, followed by the discrepancies.
> 
> **Shipped suppression guardrails (PLG_SIGNAL_SUPPRESSION_V1, NA pilot; Doc 1, Doc 2)**
> - Internal/test orgs are hard-denied and never routed to HubSpot. They are written to analytics as suppressed with reason internal_org. An allowlist can override this, and entries need an org_id, environment and expiry date.
> - Cooldown per org and signal_type:
>   - Default 14 days.
>   - Reliability signals (429s, error rate) 7 days.
>   - Compliance intent (security docs, VPC/private docs) 21 days.
> - Open-task cooldown: if the router already has an open task for the org within the TTL, no new task is created. The router only appends a timeline note and updates the latest_signal properties.
> - Routing requires score ≥ the routing threshold AND confidence ≥ 0.70 (Doc 2 says a 0.65 default floor). Thresholds are config-driven per signal type.
> - Vanity-intent suppression: docs/pricing intent must include at least one high-intent action. Examples are a security FAQ view, a dedicated/private docs view, a DPA/SOC2 request click or a "contact sales" click. A pricing page view or docs homepage view alone does not route.
> - Scale signals need sustained usage, not a one-day spike. Otherwise they are suppressed as insufficient_sustain.
> - Severity can bypass a cooldown only if the score delta is ≥ 0.15 or the severity enum increases (Doc 2).
> - Every decision is logged with its reason, TTL and suppression key. Suppressed signals stay queryable for tuning.
> 
> **How this stops a Quartz-type task (Docs 3, 4)**
> - Quartz was routed on intent alone: pricing, security FAQ and dedicated docs views in a single session, with a score of 0.72 against a 0.70 cutoff and no usage.
> - Intent-only gates implemented afterward:
>   - Intent-only signals need baseline activity or an explicit inbound request. With tokens_last_14d == 0 and no contact-sales/demo action, no AE task is created.
>   - Intent must be sustained: at least 2 intent events on at least 2 different days within 7 days.
>   - If a nurture email was sent in the last 5 days, the AE task is suppressed unless a usage threshold is met.
>   - Do Not Contact is honored for at least 90 days. It blocks auto-tasks and timeline notes.
> - The support ticket's fix: INTENT_* signals cannot create tasks unless confidence ≥ 0.85 with explicit_request=true, or intent is combined with a threshold signal (spend, tokens, 429s or team expansion).
> - A false-positive disposition blocks re-notification for 30 days.
> - Quartz itself is set to Do Not Contact and excluded from the pilot.
> 
> **Other rules mentioned**
> - The routing ADR sets cooldowns of 7 days (reliability), 14 days (scale) and 30 days (security/compliance intent). It also suppresses new tasks if an open PLG task was created in the last 14 days.
> - The ADR suppresses low-confidence intent tasks when high-touch marketing is active.
> - The Week 1 email proposes intent-only gating, with security/compliance intent for paid accounts as the exception, plus a 7-day re-notification suppression unless severity increases.

**Verdict:** incorrect

**Note:**

---

## 27. qst_0355 (project_related)

**Question:** What is the approved wording to use when a prospect demands EU-only data residency and no non-EU support access for the Hosted API, and who do we need to escalate to if they want that as a contractual commitment?

**Gold answer:** Approved wording (Hosted API, EU region): "Redwood Inference supports regional processing for Hosted API workloads. When a customer selects an EU region, Customer Content (request prompts and model outputs) is processed in that region. Access to Customer Content is restricted to authorized personnel on a need-to-know basis and is logged. Certain limited operational metadata (e.g., account and billing information, service health telemetry) may be processed or stored outside the selected region as part of operating and securing the service." For the 'no non-EU support access' demand, use: "Where access is required for support or incident response, it is authorized, time-bound, and logged. Access may be performed by Redwood personnel located outside the EU, depending on the nature of the request and support coverage." If they want EU-only residency / EU-only support access as a contractual commitment, escalate to Legal (Michael Grant) and Security/GRC (Olga Petrov / Daniel Carter).

**Gold facts:**
- Approved wording for Hosted API EU region states that Redwood Inference supports regional processing for Hosted API workloads.
- Approved wording says that when a customer selects an EU region, Customer Content (request prompts and model outputs) is processed in that region.
- Approved wording says access to Customer Content is restricted to authorized personnel on a need-to-know basis and is logged.
- Approved wording says certain limited operational metadata (for example account and billing information and service health telemetry) may be processed or stored outside the selected region as part of operating and securing the service.
- Approved wording for a no non-EU support access demand says that where access is required for support or incident response, it is authorized, time-bound, and logged.
- Approved wording says support or incident-response access may be performed by Redwood personnel located outside the EU depending on the nature of the request and support coverage.
- If EU-only residency or EU-only support access is requested as a contractual commitment, escalate to Legal (Michael Grant) and Security/GRC (Olga Petrov or Daniel Carter).

**Answer to grade:**

> **Approved wording (Hosted, EU region):**
> 
> "Redwood Inference supports regional processing for Hosted API workloads. When a customer selects an EU region, Customer Content (request prompts and model outputs) is processed in that region. Access to Customer Content is restricted to authorized personnel on a need-to-know basis and is logged. Certain limited operational metadata (e.g., account and billing information, service health telemetry) may be processed or stored outside the selected region as part of operating and securing the service. For stricter residency requirements (including customer-managed networking and data boundary controls), Redwood offers Dedicated capacity in-region and Private (VPC/on‑prem) deployments."
> 
> Add "Details available under NDA / via the evidence request process." Do not attach internal diagrams in email.
> 
> **Support access (questionnaire wording):** "Redwood restricts internal access to customer data on a least-privilege basis. Where access is required for support or incident response, it is authorized, time-bound, and logged. Access may be performed by Redwood personnel located outside the EU, depending on the nature of the request and support coverage." Daniel Carter said that if the prospect presses on "no non-EU access," do not commit and use this paragraph.
> 
> **Failover wording:** "We route based on the region selected; cross-region routing of customer content is not the standard behavior for region-pinned setups." Avoid "never."
> 
> **Do not say:**
> - "EU-only" storage or processing guarantees for all data including logs and metadata
> - "Never route outside the EU"
> - "Only EU employees can access your data"
> - "We can meet GDPR/Schrems II by default"
> - ISO 27001 certification claims
> 
> If they need a hard guarantee, steer them to Dedicated or Private deployments plus contract language.
> 
> **Escalation for a contractual commitment:** Route to Legal and GRC (Olga Petrov, Daniel Carter, and Security Engineering where technical claims are involved). Respond with: "We can evaluate specific contractual residency requirements; please share the questionnaire language." Jordan Blake asked to be looped in early if this gates the deal. Do not make custom commitments in email.

**Verdict:** correct

**Note:**

---

## 28. qst_0380 (project_related)

**Question:** Which template telemetry header format are we standardizing on for KPI tracking, and how do the quickstart templates behave by default when a corporate proxy blocks those headers?

**Gold answer:** We're standardizing on a single allow-listed header, x-redwood-template-tags, containing semicolon-separated k=v pairs for the rw.template.* fields (name/lang/version/install_id/channel). Quickstart templates make this telemetry opt-in (default: not sent), so behind a corporate proxy that blocks unknown headers the template still works by default; only if a user explicitly enables the header would the proxy potentially return a 4xx, in which case telemetry should be turned back off.

**Gold facts:**
- The standardized template telemetry header is a single allow-listed header named x-redwood-template-tags.
- The x-redwood-template-tags header contains semicolon-separated k=v pairs for rw.template.* fields (name, lang, version, install_id, channel).
- Quickstart templates make sending this telemetry header opt-in and do not send it by default.
- If a corporate proxy blocks unknown headers, quickstart templates still work by default because the telemetry header is not sent.
- If a user explicitly enables the telemetry header, the corporate proxy may return a 4xx response, and telemetry should be turned back off in that case.

**Answer to grade:**

> The documents conflict on the header format, and I can't confirm one final standard.
> 
> **Header format**
> - The quickstarts PR (Doc 1) uses a single header, `X-Redwood-Template: <template_id>@<template_version>` (e.g., `rag-agent-python@0.3.0`).
> - The #devex thread (Doc 9), the #eng-platform thread (Doc 5), the email thread (Doc 6) and the #incidents thread (Doc 8) use two headers: `X-Redwood-Template: rag-agent` and `X-Redwood-Template-Version: 0.x.0`. Doc 8 also floated moving to `User-Agent` tagging.
> - The gateway PR (Doc 4) allowlists five headers: `x-redwood-template-id`, `-version`, `-lang`, `-origin` and `-otel`.
> - The launch spec (Doc 2) lists `X-Redwood-Template-Id/-Version/-Lang/-Install-Id`.
> - Doc 3 proposes a single `x-redwood-template-tags` header.
> 
> The most widely repeated convention is `X-Redwood-Template` plus `X-Redwood-Template-Version`. The single combined `X-Redwood-Template` header is what the quickstarts PR actually implements.
> 
> **Default behavior when a corporate proxy blocks the headers**
> - Telemetry tagging is off by default. Templates send no telemetry headers unless `REDWOOD_TEMPLATE_TELEMETRY=1` (or `true`) is set, so by default nothing is blocked. This opt-in default was adopted after proxies rejected the header with 400/403/431.
> - If tagging is enabled and the header is stripped, requests are meant to still succeed, since tagging is additive only.
> - Doc 6 describes a single retry without the telemetry headers if the failure is header-related, plus a log warning. Doc 2 says to log a warning suggesting disabling tagging.
> - The disable switch is inconsistently named: `REDWOOD_TEMPLATE_TELEMETRY=0` in most docs, `REDWOOD_TEMPLATE_TELEMETRY_ENABLED=false` in Doc 8, and `=off` in Doc 3.

**Verdict:** incorrect

**Note:**

---

## 29. qst_0305 (intra_document_reasoning)

**Question:** When using the python async batching helper for embeddings then rerank, what singleton-wrapped rerank response shape can show up during auth refresh, and what redwood.utils normalizer did the sampleapp add to fix the output shape?

**Gold answer:** During auth refresh the async batcher can return a singleton-wrapped dict like {"result": {"scores": [...], "meta": {...}}} instead of the expected list-of-lists shape. The sampleapp patched around it by calling the redwood.utils normalizer `ensure_rerank_groups(reranks)`.

**Gold facts:**
- During auth refresh the async batcher can return a singleton-wrapped dict shaped like {"result": {"scores": [...], "meta": {...}}} for rerank responses
- The singleton-wrapped dict shape appears instead of the expected list-of-lists rerank response shape
- The sampleapp fixed the rerank output shape by calling the redwood.utils normalizer ensure_rerank_groups(reranks)

**Answer to grade:**

> During an auth refresh, the async batcher can return a single dict wrapper instead of a list of lists. It looks like `{"result": {"scores": [...], "meta": {...}}}` (Doc 2), or `{"scores": [...], "meta": {...}}` (Docs 3 and 5), rather than the expected `List[List[Score]]`. The cause is that `fallback_response_builder` returns a compact single-object payload when a subrequest hits a 401 or token rotation.
> 
> The sampleapp added a defensive normalizer from `redwood.utils`. Doc 2 calls it `ensure_rerank_groups`, used as `rr = ensure_rerank_groups(reranks)`. Docs 3 and 5 call it `normalize_rerank`, used as `rr_norm = normalize_rerank(rr)` (Doc 5 places it in `redwood.utils.batch`).

**Verdict:** correct

**Note:**

---

## 30. qst_0037 (basic)

**Question:** What caused the spike in 502 and 503 errors on the embeddings endpoint for the us-east dedicated pool around March 13, 2026?

**Gold answer:** The 502/503 spike was driven by API gateway backpressure and hedged retries amplifying load on the us-east dedicated pool (dsp-6), which led the serving runtime to exhaust its process/thread limits (pthread_create failures, SIGABRT exits). A recent increase to prefetch.window_size further increased work and contributed to the overload.

**Gold facts:**
- The spike in 502 and 503 errors on the embeddings endpoint for the us-east dedicated pool was driven by API gateway backpressure and hedged retries that amplified load.
- The load amplification impacted the us-east dedicated pool dsp-6.
- The serving runtime exhausted its process or thread limits, leading to pthread_create failures and SIGABRT exits.
- A recent increase to prefetch.window_size increased work and contributed to the overload.

**Answer to grade:**

> The documents describe several separate incidents on March 13, 2026, rather than one root cause. Each involved dedicated tenants in us-east, and most involved a large or high-rate embedding upload mixed with streaming/chat traffic that overloaded the gateway, proxy or runtime layers:
> 
> - **BrightWrite (~09:22 UTC):** A scheduler backoff change reduced damping on prewarm probes. Combined with a large embedding upload, this caused ephemeral-proxy thundering and OOM-like worker exits. Upstream connections dropped, producing 502s.
> - **Textly AI (~09:20 UTC):** High-rate small embedding uploads plus many long-lived streaming handshakes saturated the accept queue and ephemeral proxy threads. This triggered GPU watchdog timeouts and runtime restarts.
> - **NimbleStack (~11:45 UTC):** A bulk embedding upload combined with a misapplied priority-shed policy and aggressive autoscaler warmup. This produced kvcache eviction storms, GPU OOMs and runtime restarts.
> - **Acme AI (13:12–13:40 UTC):** Ephemeral-proxy file descriptor exhaustion (EMFILE) from long-lived streaming connections plus embedding bursts.
> - **ChorusAI (~14:10 UTC):** Prefetch cancellation and kv-cache lock contention caused memory fragmentation, OOM kills and runtime restarts.
> - **NimbleSearch (~18:10 UTC):** A global `prefetch.window_size` increase and apigw hedged retries led to runtime thread exhaustion (`pthread_create` failures, over 800 threads per process).
> - **NimbleChat (~20:10 UTC):** kvcache NVMe IO saturation plus runtime initThrottle serialization of worker starts, amplified by client hedged retries.
> - **DataCanvas (~23:10 UTC):** kvcache lock contention from parallel embedding prefetches led to runtime threadpool starvation and proxy shedding.
> - **Acme Health (~23:10 UTC):** A rollout of adaptive multi-model batching, which mixed chat and embedding requests in one batch, caused a kv_cache resize deadlock and NVML resets.
> 
> The documents do not single out one cause for the spike. If you mean a specific tenant or time, the matching incident above applies. The common thread is large or high-rate embedding uploads combined with streaming traffic, which overloaded ingress, proxy and runtime resources and caused runtime restarts and upstream connection resets.

**Verdict:** incorrect

**Note:**

---

## 31. qst_0333 (intra_document_reasoning)

**Question:** In the runtime inference forensics walkthrough for Arcadia Retail, what is their p95 latency target for interactive queries, and by what day did they say they would upload the sample requests?

**Gold answer:** Arcadia's p95 latency target for interactive queries is 150 ms, and they said they would upload the sample requests by Friday.

**Gold facts:**
- Arcadias p95 latency target for interactive queries is 150 ms
- They said they would upload the sample requests by Friday

**Answer to grade:**

> Arcadia's p95 latency target for interactive queries is 150ms (anything above 250ms is a problem). They said they would aim to have the sample requests uploaded by Friday.

**Verdict:** correct

**Note:**

---

## 32. qst_0031 (basic)

**Question:** What is the operator procedure to put a private deployment tenant into local-only telemetry mode and how can you verify the mode afterward?

**Gold answer:** To switch a tenant to local-only telemetry mode, in the control plane open the tenant config, go to Telemetry, select "no-external-telemetry" and apply; if needed, use the CLI fallback: `redwoodctl tenant update --id <TENANT> --telemetry-mode local-only`. Verify afterward by running `curl -sS http://localhost:9100/telemetry/status?tenant=<TENANT> | jq '.mode'`, which should return "local-only".

**Gold facts:**
- To put a tenant into local-only telemetry mode in the control plane, open the tenant config, go to Telemetry, select no-external-telemetry, and apply the change.
- As a CLI fallback, you can set local-only telemetry mode with: redwoodctl tenant update --id <TENANT> --telemetry-mode local-only.
- You can verify the telemetry mode by querying http://localhost:9100/telemetry/status?tenant=<TENANT> and checking the returned mode field.
- After switching successfully, the reported mode should be local-only.

**Answer to grade:**

> To put a tenant into local-only telemetry mode (Document 1, Tenant Telemetry Consent and Redaction Playbook):
> 
> **Procedure**
> 1. Control plane: open tenant config → Telemetry → select `no-external-telemetry` → apply.
> 2. CLI fallback: `redwoodctl tenant update --id <TENANT> --telemetry-mode local-only`
> 
> In this mode, telemetry stays local-only. Nothing leaves the VPC except aggregated SLO telemetry, and only if the contract allows it.
> 
> **Verification**
> - Run `curl -sS http://localhost:9100/telemetry/status?tenant=<TENANT> | jq '.mode'`. It should return `"local-only"`.
> - Optionally, confirm the consent manifest with `sudo cat /etc/redwood/telemetry/consent.json`.
> 
> **Audit requirement**
> - Toggle operations must be logged to the restricted, immutable audit log. Required fields are operator_id, action, tenant_id, timestamp and justification_id.
> - Entries should appear within 10s.
> 
> **Acceptance test**
> - If local-only mode was requested, include a local-only mode test in the acceptance checklist.

**Verdict:** correct

**Note:**

---

## 33. qst_0405 (constrained)

**Question:** For the hosted API rollout in late June 2026 that introduced the Cost-Fallback policy engine and Telemetry Normalization v1, what HTTP response header was added for downstream billing/webhook consumers to understand the fallback reason, and which fields are required in the standardized per-fallback telemetry event envelope used for cost reconciliation?

**Gold answer:** The added HTTP response header was x-redwood-fallback-reason. The required fields in the standardized per-fallback telemetry event envelope are request_id, tenant_id, route_id, original_variant, fallback_variant, reason_code, prefetch_hit, tokens_consumed_estimate, kv_cache_eviction_flag, and timestamp.

**Gold facts:**
- For the late June 2026 hosted API rollout introducing the Cost-Fallback policy engine and Telemetry Normalization v1, the added HTTP response header was x-redwood-fallback-reason.
- The standardized per-fallback telemetry event envelope for cost reconciliation requires the fields request_id, tenant_id, route_id, original_variant, fallback_variant, reason_code, prefetch_hit, tokens_consumed_estimate, kv_cache_eviction_flag, and timestamp.
- The answer must not claim the new downstream-consumer header was X-Redwood-Fallback (a variant-id hint) or any cost-estimate token header.
- The answer must not claim the header name is X-Fallback-Reason or X-Model-Variant.
- The answer must not describe the chaos-test-only example that sets X-Redwood-Fallback-Reason specifically to "partial-response" as if that were the rollout's billing/webhook transparency change.
- The answer must not substitute a different required telemetry schema (e.g., only event_type/tokens_input/tokens_generated/latency_ms, or a broader optional envelope like token_counts, kv_cache_state, sequence_length, latency_metrics) in place of the PRD's required reconciliation fields.

**Answer to grade:**

> The header is `x-redwood-fallback-reason`, per Document 1 (Hosted Inference 1.2 release notes, canary rollout starting 2026-06-30). Webhook consumers should update to accept it.
> 
> The documents don't define one standardized per-fallback event envelope for cost reconciliation. Document 1 only names the emitted events (`fallback.choice`, `fallback.eviction`, `telemetry.normalization.delta`) and gives no field list. The closest match is the FallbackEvent envelope in the IFACR PRD (Document 9). It is a proposal for cost reconciliation and is not tied to the 1.2 release.
> 
> Document 9, FR-2, requires these fields:
> - request_id
> - tenant_id
> - route_id
> - original_variant
> - fallback_variant
> - reason_code
> - prefetch_hit
> - tokens_consumed_estimate
> - kv_cache_eviction_flag
> - timestamp
> 
> The scope section of the same PRD lists a somewhat different set: request_id, tenant_id, original_variant, fallback_variant, timestamp, reason_code, token_counts (input/added), kv_cache_state, sequence_length, latency_metrics.

**Verdict:** correct

**Note:**

---

## 34. qst_0303 (intra_document_reasoning)

**Question:** Which teams are required to sign off on the dedicated capacity intake rubric, and what two follow-up dependencies were noted for the next steps work?

**Gold answer:** The rubric requires sign-off from Solutions, Sales, Runtime Eng, Capacity Ops, and Security. The two follow-up dependencies noted were ENG-23145 (autoscaler safety checks) and PM-904321 (Console intake form redesign).

**Gold facts:**
- The dedicated capacity intake rubric requires sign-off from Solutions, Sales, Runtime Eng, Capacity Ops, and Security.
- A follow-up dependency for next steps work was ENG-23145 for autoscaler safety checks.
- A follow-up dependency for next steps work was PM-904321 for Console intake form redesign.

**Answer to grade:**

> Document 1 (Dedicated capacity intake heuristic and stakeholder synthesis) matches this question.
> 
> **Required sign-off:** Solutions, Sales, Runtime Eng, Capacity Ops, and Security must each provide written feedback or approval.
> 
> **Two dependencies noted for follow-up work (Diego M, 2026-03-14):**
> 1. ENG-23145 (autoscaler safety checks)
> 2. PM-904321 (Console intake form redesign)

**Verdict:** correct

**Note:**

---

## 35. qst_0175 (basic)

**Question:** What keyboard-only interaction model is required for the compact dashboard widgets, including how focus enters the card and how users move and activate controls inside it?

**Gold answer:** The mini-widgets must be fully operable by keyboard: users Tab to move focus onto the widget card, then use the arrow keys to navigate between the widget's internal controls, and press Enter or Space to activate the primary action.

**Gold facts:**
- Compact dashboard mini-widgets must be fully operable by keyboard
- Users move focus onto the widget card using Tab
- Once focus is on the card, users use arrow keys to navigate between the widget's internal controls
- Users press Enter or Space to activate the primary action

**Answer to grade:**

> Keyboard-only model for compact dashboard widgets (from the documents):
> 
> **Entering the card**
> - Tab focuses the card/widget container (Doc 1, Doc 4). The card itself is the focus stop, and the primary metric, actions menu and overflow details follow in that order (Doc 4).
> - Tab order must be deterministic and reversible with Shift+Tab (Doc 3). A roving tabindex on the widget toolbar preserves the page's Tab order across the dashboard (Doc 1, Doc 9).
> 
> **Moving inside the card**
> - Arrow keys navigate the internal controls (Doc 1). In Doc 4, they move focus between elements once the card is expanded.
> - Doc 8 uses the same pattern for chips: focus lands on the first chip and arrow keys cycle through them.
> - Doc 2 notes that users expected arrow-key movement in card grids. It lists arrow-key navigation as a proposal for a later sprint, with Tab and Enter/Space required now.
> 
> **Activating controls**
> - Enter or Space activates the primary action (Doc 1, Doc 2).
> - In Doc 4, Enter or Space on the card expands an inline disclosure (aria-expanded). This is the fallback for constrained space, instead of hover-only tooltips.
> - Escape collapses the disclosure and returns focus to the card (Doc 4).
> 
> **Focus management and requirements**
> - Nothing may depend on hover. Actions must be reachable through persistent or focus-visible controls, such as a minimal action strip (Doc 2).
> - When a rollout inspector opens from a widget, focus is trapped inside it until it closes. Focus then returns to the invoking control (Doc 3).
> - Chevron expanders use role=button, aria-expanded and aria-controls (Doc 6).
> - A visible focus ring is required (Docs 2, 6, 7).
> - Screen readers announce the metric name, value and trend, and state changes use live regions (Docs 1, 4).

**Verdict:** correct

**Note:**

---

## 36. qst_0141 (basic)

**Question:** What was the target goal for average router queue time for very short token sequences, compared to the baseline of 28 ms, in the weekly sprint anchor about reducing staging inference queuing latency?

**Gold answer:** The goal was to reduce average router queue time for 1-8 token sequences by 10% from the 28 ms baseline, targeting about 25 ms.

**Gold facts:**
- The target applied to very short sequences of 1 to 8 tokens.
- The goal was a 10% reduction in average router queue time from the 28 ms baseline.
- The target average router queue time was about 25 ms.

**Answer to grade:**

> The target was about 25 ms, a 10% reduction from the 28 ms baseline for 1–8 token sequences.

**Verdict:** correct

**Note:**

---

## 37. qst_0280 (semantic)

**Question:** In the rollout plan for the internal service that only hands out application secrets to verified runtime hosts using short lived machine health proofs and hardware backed key unwrapping, what is the default hot and cold retention period for the tamper resistant audit trail?

**Gold answer:** The tamper-evident audit trail defaults to 90 days of hot retention and 1 year of cold retention.

**Gold facts:**
- The tamper-evident audit trail has a default hot retention period of 90 days.
- The tamper-evident audit trail has a default cold retention period of 1 year.

**Answer to grade:**

> Document 1 (the attestation-aware Secrets Gateway) sets the default audit retention at 90 days hot and 1 year cold. Customers can override this through a module variable.

**Verdict:** correct

**Note:**

---

## 38. qst_0366 (project_related)

**Question:** A non-burst Dedicated tenant is seeing tail latency spikes during another tenant's burst window; what should we check first, and when do we reduce burst caps versus trigger the SLO gate or circuit breaker, and what denial reason code will burst customers see?

**Gold answer:** First confirm this is not "burst traffic spilled onto their GPUs": check routing/policy audit logs and capacity attribution that the non-burst tenant remained pinned to its reserved dedicated pool (burst_enabled=false, no fallback/override events, per-node tenant tags show no cross-tenant placement). If isolation is intact, look next for shared-path coupling that can create head-of-line blocking during a burst window: router/ingress queue depth and CPU, scheduler boundary queueing, and especially admission/policy evaluation health (p99 admission decision latency, timeouts, CPU throttling) since some implementations still do a shared capability/policy fetch even for non-burst routes. Also check telemetry freshness/lag, since over-admission (or late denials) can push shared control-plane and routing components into contention even if GPUs are isolated.

Mitigation order is baseline-first. If you see early or moderate neighbor impact, immediately reduce burst pressure in the impacted region/hardware pool (tighten fleet safety cap / lower effective max_burst_ratio, clamp top-talker tenant burst caps, increase cooldown, and if needed pause the specific sustained-burst tenant) to bring router/admission load down quickly. If non-burst p95/p99 regression crosses the guardrail and is sustained, the SLO regression gate should flip from ALLOW to REDUCE (clamp burst ratio) and then to DISABLE if severe or if it persists past the configured window; if the regression remains after reduction or admission/router health is clearly unstable, engage the regional circuit breaker / disable burst for that region+hardware to hard-stop new burst admissions.

Burst customers will see denial reason SLO_GATED when the SLO gate is active. If the fleet safety circuit breaker is open they will see FLEET_SAFETY_CIRCUIT_OPEN (some surfaces/logs may label this as GLOBAL_CIRCUIT_OPEN); otherwise denials will show the binding guardrail such as POOL_SATURATED, FLEET_SAFETY_CAP, TENANT_BURST_CAP_REACHED, COOLDOWN_ACTIVE, or ADMISSION_TIMEOUT/TELEMETRY_STALE when control-plane signals are degraded.

**Gold facts:**
- First check that burst traffic did not spill onto the non-burst tenant GPUs by verifying in routing or policy audit logs and capacity attribution that the tenant stayed pinned to its reserved dedicated pool (burst_enabled=false) with no fallback or override events and no cross-tenant placement.
- If GPU isolation is intact, next check for shared-path coupling during the burst window such as router or ingress queue depth and CPU, scheduler boundary queueing, and admission or policy evaluation health (p99 admission decision latency, timeouts, CPU throttling), plus telemetry freshness or lag.
- When there is early or moderate neighbor impact, reduce burst pressure first by tightening the fleet safety cap or lowering effective max_burst_ratio, clamping the top-talker tenant burst caps, increasing cooldown, or pausing a sustained-burst tenant.
- If non-burst p95 or p99 latency regression crosses the guardrail and is sustained, the SLO regression gate should flip from ALLOW to REDUCE (clamp burst ratio) and then to DISABLE if severe or if it persists past the configured window.
- If the regression remains after reduction or router or admission health is clearly unstable, trigger the regional circuit breaker and disable burst for that region and hardware to stop new burst admissions.
- When the SLO gate is active, burst customers will see denial reason code SLO_GATED.
- When the fleet safety circuit breaker is open, burst customers will see denial reason code FLEET_SAFETY_CIRCUIT_OPEN (sometimes labeled GLOBAL_CIRCUIT_OPEN).

**Answer to grade:**

> **What to check first** (runbook triage and dashboards):
> 1. Identify the impacted pool key `<region>/<hardware_class>`, e.g. `eu-west/H100`.
> 2. Confirm the impact type. For non-burst tenants this means latency regression, tail amplification and timeouts.
> 3. Check whether the global or regional circuit breaker is already active. If it is, validate that baseline traffic is stable.
> 4. Identify the top-talker tenants and the denial reason codes.
> 5. Use the Neighbor Impact dashboard (non-burst vs burst latency deltas, tail amplification ratio, errors). Also check Burst Pools Overview (utilization, queue depth), Admission Controller Health, and Telemetry Freshness, since telemetry lag can cause over-admission.
> 
> **When to use each lever** (apply the least disruptive first):
> - **Reduce burst caps (Step 1/2):** Do this first when non-burst latency is regressing. Lower the pool's max burst ratio, clamp per-tenant caps for top talkers, and increase cooldown. Also consider switching from queueing to immediate deny. The Neighbor Impact Gate can be enabled or tightened.
> - **SLO gate:** This is automatic and scoped by region and hardware class. Exact numbers differ by source, and the docs call them initial or proposed:
>   - The SLO doc's A2 pages at p95 > +8% for 20 of 30 minutes, or p99 > +12% for 15 of 30 minutes. It also automatically reduces burst caps by 50%.
>   - The eng-sre proposal throttles at burn_5m > 4 and burn_1h > 1.5. It disables at burn_5m > 8 and burn_1h > 2. The gate is guarded so that if telemetry lag exceeds 30s it can only throttle.
>   - The PR describes REDUCE after the regression is sustained for 3 minutes. It describes DISABLE at a higher threshold, or if the regression persists for more than 10 minutes.
> - **Circuit breaker / hard stop (Step 4):** Use this when non-burst p95 stays above the SLO threshold for more than 10 minutes and is correlated with burst, unless a fast fix is available. Also use it when pool stability is at risk, the admission controller is unhealthy, or neighbor impact persists.
>   - Enable the pool circuit breaker. If instability continues, disable the burst flag and set max burst ratio to 0.
>   - The SLO doc's automatic criteria are A2 persisting more than 30 minutes after the cap reduction, or admission error rate above 1% for 15 minutes.
>   - Rollback order is: reduce ratio, reduce per-tenant cap, regional circuit breaker, then disable the feature flag.
> - **Escalate** if the non-burst regression persists for more than 15 minutes. Prioritize mitigation over root cause.
> 
> **Denial reason codes burst customers will see** (by cause):
> - **SLO gate:** the neighbor-protection code. It appears as `NEIGHBOR_SLO_GATE` in the runbook, `SLO_GATED` in the PR, `SLO_GATED_NONBURST_REGRESSION` in the eng-sre thread, and `BURST_NEIGHBOR_SLO_GUARDRAIL` in the support taxonomy. The docs are inconsistent on the exact string.
> - **Circuit breaker:** `FLEET_SAFETY_CIRCUIT_OPEN` (`BURST_FLEET_SAFETY_CIRCUIT_OPEN` in the support taxonomy). The runbook also lists `FLEET_SAFETY_CAP`.
> - **Saturation or cap reduction:** `POOL_SATURATED`, `TENANT_CAP_REACHED` and `COOLDOWN_ACTIVE`.
> - **Telemetry lag:** `TELEMETRY_STALE`.
> 
> **HTTP status:** The finalized mapping is 429 for tenant, pool and fairness denials. It is 503 for the circuit breaker, admission timeout and invalid config. Baseline Dedicated traffic stays protected.

**Verdict:** incorrect

**Note:**

---

## 39. qst_0014 (basic)

**Question:** In the on-prem private upgrade deep dive with an air-gapped healthcare customer, what did they describe as their current rollback approach when an upgrade goes wrong?

**Gold answer:** They said rollback is mostly manual: they try to restore etcd snapshots and PV/CSI snapshots where available (not consistent across clusters), and sometimes revert the whole node pool image-essentially "restore from snapshot and hope."

**Gold facts:**
- The customer described their current rollback approach as mostly manual when an upgrade goes wrong.
- Their rollback typically involves restoring etcd snapshots and PV or CSI snapshots when available, but this is not consistent across clusters.
- They sometimes revert the entire node pool image as part of rollback, essentially restoring from snapshots and hoping it works.

**Answer to grade:**

> Northstar Health Systems (the air-gapped healthcare customer) described their current rollback as manual and messy. In the deep dive:
> 
> - Jake Miller said they restore etcd snapshots and PV snapshots where they can, but not all clusters have the same storage. Sometimes they revert the whole node pool image.
> - The summary characterized it as "restore from VM snapshot and hope."
> - Priya Raman said the process is a Helm upgrade with "fingers crossed," and that rollback was manual.
> - Evan Wu said pre-upgrade jobs can time out and Helm rolls back, but the DB has already been migrated.

**Verdict:** correct

**Note:**

---

## 40. qst_0176 (semantic)

**Question:** When does booking open for the new top end 80GB accelerator on dedicated clusters in the EU Central and India South locations?

**Gold answer:** Reservations for the new NVIDIA H200 80GB (h200-80) dedicated capacity in eu-central-1 and ap-south-1 open on Monday, 2026-04-06 at 09:00 UTC.

**Gold facts:**
- Booking for the new NVIDIA H200 80GB (h200-80) dedicated capacity opens on Monday, 2026-04-06 at 09:00 UTC.
- Booking opens for dedicated clusters in the EU Central (eu-central-1) location.
- Booking opens for dedicated clusters in the India South (ap-south-1) location.

**Answer to grade:**

> The documents conflict on the opening date for H200 80GB (h200-80) reservations in eu-central-1 and ap-south-1:
> 
> - Document 1: Monday 2026-04-06 at 09:00 UTC
> - Document 2: 2026-04-07 at 09:00 UTC
> - Document 3: 2026-04-08 at 09:00 UTC
> 
> Nothing in the documents shows which date is correct. All three give the same time, 09:00 UTC, so the only difference is the day.

**Verdict:** incorrect

**Note:**

---

## 41. qst_0256 (semantic)

**Question:** During a gradual rollout of a new large model on a single production tenant in early March 2026, some sessions that were supposed to stay on a customer-specified version briefly got routed to a cheaper compressed build, causing worse answers without any server error spike. What was the immediate mitigation applied at the request routing layer to prevent this kind of misrouting when a version lock is provided?

**Gold answer:** They hotfixed the edge route-resolver to enforce the pin header at selection time: if a request includes an explicit model pin, the router rejects any fallback variant whose tokenizer family doesn't match the pinned model (preventing routing to the quantized q4 build when the pin is provided).

**Gold facts:**
- A hotfix was applied to the edge route-resolver (request router).
- The hotfix enforced the model pin header during model selection.
- When a request includes an explicit model pin, the router rejects any fallback variant whose tokenizer family does not match the pinned model (preventing routing to the quantized q4 build when pinned).

**Answer to grade:**

> Best match is Document 8 (NimbusChat): during a proportional canary rollout (rwd-v2.1 with 20% routed to the quantized rwd-v2.0-quantized), pinned sessions fell back to the cheaper quantized build with no 5xx errors.
> 
> The immediate mitigation was a runtime config update on the routing layer that gave the explicit tenant pin absolute precedence over node affinity in the tiebreaker logic. The previous comparator order was [host_health, node_affinity, tenant_pin]. The hotfix was rolled out to us-east only, at 2026-03-10 11:05 UTC. The affected rate dropped to about 0.3% of pinned requests.

**Verdict:** incorrect

**Note:**

---

## 42. qst_0048 (basic)

**Question:** What are the initial weighting percentages for the signals used in the Model Resilience Propensity Index, before the 4-week recalibration?

**Gold answer:** The initial MRPI signal weights are telemetry at 50%, capacity volatility at 30%, and model compatibility at 20% before the 4-week recalibration.

**Gold facts:**
- Before the 4-week recalibration, the initial MRPI signal weights are telemetry at 50 percent, capacity volatility at 30 percent, and model compatibility at 20 percent.

**Answer to grade:**

> Telemetry 50, capacity volatility 30, compatibility 20 (signals normalized to 0-100 and weighted by observed incident contribution; to be recalibrated after 4 weeks of probes).

**Verdict:** correct

**Note:**

---

## 43. qst_0185 (semantic)

**Question:** What was the recommended way to split a year long commitment for about eight high end inference accelerators across North America, Europe, and Southeast Asia while keeping a small extra pool for short spikes?

**Gold answer:** The recommendation was to commit roughly 40% of the year-long capacity in us-east (North America), 40% in eu-west (Europe), and 20% in ap-southeast (Southeast Asia), and to keep an additional ~10% global burst pool on low-cost spot/preemptible capacity for short-lived spikes.

**Gold facts:**
- Roughly 40% of the year-long committed capacity should be in us-east for North America.
- Roughly 40% of the year-long committed capacity should be in eu-west for Europe.
- Roughly 20% of the year-long committed capacity should be in ap-southeast for Southeast Asia.
- An additional about 10% global burst pool should be kept for short-lived spikes using low-cost spot or preemptible capacity.

**Answer to grade:**

> The most recent recommendation (Document 1, updated 2026-02-18) for ~8x A100-equivalent steady inference capacity is a baseline-plus-burst split:
> 
> - **Baseline committed capacity** (target 85–90% of forecast peak):
>   - us-east (North America): 45%
>   - eu-west (Europe): 35%
>   - ap-southeast (Southeast Asia): 20%. Keep this smaller, use it for embeddings and lighter tiers, and expect mixed SKUs.
> - **Burst capacity** (10–15%): a global burst pool on spot/preemptible or short-term on-demand capacity for short-lived surges and backfills.
> 
> This updates the earlier 40/40/20 split, which came from the original Q3 planning thread (Document 2). That thread proposed 40% us-east, 40% eu-west and 20% ap-southeast, plus a 10% global burst pool on low-cost spot-like capacity.
> 
> The rationale for the multi-region split is:
> - It protects the EU latency SLO (p95 under 60ms).
> - It avoids cross-region failover egress and cache rehydration costs.
> - Procurement in ap-southeast is constrained, so that commitment is capped.

**Verdict:** incorrect

**Note:**

---

## 44. qst_0126 (basic)

**Question:** For IronCrest Bioinformatics evaluating Redwood, what was the typical time to get from signup to receiving the first response token using the self-serve quickstart flow?

**Gold answer:** Using Redwood's self-serve (PLG) quickstart flow, the typical time to reach the first response token is about 15-30 minutes.

**Gold facts:**
- Using Redwood's self-serve quickstart flow, the typical time from signup to receiving the first response token is about 15 to 30 minutes.

**Answer to grade:**

> Priya Kapoor (Redwood SE) said the typical time to first token for a self-serve user is 15–30 minutes. That assumes a small sample payload and a Postman/curl test. She also said that with the PLG flow, keys and SDKs can be obtained in under an hour.

**Verdict:** correct

**Note:**

---

## 45. qst_0288 (semantic)

**Question:** In the late Q3 email thread about rescuing a near-lost senior platform hire for a customer-facing performance pipeline, what one-time pay-range exception did People Ops approve (how far above the midpoint)?

**Gold answer:** People Ops approved a one-time, documented band uplift for INF-324 of up to 10% above the midpoint.

**Gold facts:**
- People Ops approved a one-time pay-range exception allowing up to 10% above the midpoint.

**Answer to grade:**

> The best match is Document 4, the Evan Mirza thread (dated 2026-10-06), where the approved base is $195k for IC4. However, that thread doesn't state the midpoint exactly. It says the offer sits "slightly above our published IC4 midpoint," and People Ops (Marissa Cole) approved the one-time band override at a $195k base plus a $25k signing bonus. So the amount above the midpoint is not given.
> 
> Document 8 is a better fit for the "how far above the midpoint" wording. It is dated Aug 2026, which is late Q3, and concerns a senior infra engineer for Acme Systems. Lauren Bishop, VP People Operations, approved a band exception capped at +8% of midpoint, with a $168,000 base.
> 
> Document 8 also has a one-time exception and a time-sensitive hire (an in-seat deadline by early October), whereas Document 4 is dated October, which is Q4. Document 8 therefore matches the late Q3 framing.
> 
> **+8% above the band midpoint (a one-time exception, base $168,000), capped so total comp stays within the approved band ceiling.**

**Verdict:** incorrect

**Note:**

---

## 46. qst_0072 (basic)

**Question:** In the security incident about leaked encrypted log fragments in a partners cloud storage archive, what steps were listed in the triage checklist?

**Gold answer:** The triage checklist was: (1) suspend partner service account keys, (2) revoke partner Vault tokens using the `-prefix partner-` option, (3) remove the decrypt IAM binding for the partner principal, (4) enable an audit sink for KMS and Vault decrypts for 90 days, and (5) search other buckets/objects for ciphertext patterns.

**Gold facts:**
- The triage checklist included suspending partner service account keys.
- The triage checklist included revoking partner Vault tokens using the -prefix partner- option.
- The triage checklist included removing the decrypt IAM binding for the partner principal.
- The triage checklist included enabling an audit sink for KMS and Vault decrypts for 90 days.
- The triage checklist included searching other buckets and objects for ciphertext patterns.

**Answer to grade:**

> The best match is Document 1 (INC-2026-1315, partner S3 archive with Vault transit ciphertext headers and truncated OAuth fragments). Priya's triage checklist was:
> 
> 1. Suspend the partner service account keys.
> 2. Revoke partner Vault tokens with `-prefix partner-`.
> 3. Remove the decrypt IAM binding for the partner principal.
> 4. Enable an audit sink for KMS and Vault decrypts (90 days).
> 5. Search other buckets and objects for ciphertext patterns.

**Verdict:** correct

**Note:**

---

## 47. qst_0020 (basic)

**Question:** In the recent update to the chat completions compatibility adapter, how does the parameter normalizer handle a client sending max_tokens as null compared to leaving it out entirely?

**Gold answer:** The normalizer treats an explicit `max_tokens: null` as "unset," so it falls back to the model defaults. Leaving `max_tokens` out entirely likewise results in using the model defaults, rather than interpreting null as 0.

**Gold facts:**
- The parameter normalizer treats an explicit max_tokens: null as unset and falls back to the model defaults.
- Leaving max_tokens out entirely also results in using the model defaults.
- The normalizer does not interpret max_tokens: null as 0.

**Answer to grade:**

> Per Document 1's review discussion, the normalizer treats an explicit `max_tokens: null` as "unset" and falls back to the model's defaults. This was a customer case where null meant "use default" rather than 0. A unit test covers this scenario.
> 
> The documents do not say how a missing `max_tokens` key is handled differently. Document 1 only says the normalizer preserves explicit nulls and accepts string or numeric encodings. So the documents give no stated difference between null and omitted.

**Verdict:** correct

**Note:**

---

## 48. qst_0215 (semantic)

**Question:** On managed iPhones on corporate Wi-Fi, why do long-lived server push text streams sometimes reconnect after the app is backgrounded and then end with a few seconds of silence and a cut-off final JSON fragment instead of a clean end marker?

**Gold answer:** On managed iOS devices behind the Apple HTTP proxy, backgrounding can trigger a connection warm-up/path negotiation and an intermediary idle probe that coalesces a delayed FIN with a TCP socket migration. The edge then marks the SSE as a partial close and ends it before the serving runtime can flush its last buffered tokens, so the client sees a brief stall, no explicit end marker, and a truncated final JSON object.

**Gold facts:**
- On managed iOS devices behind the Apple HTTP proxy, backgrounding can trigger connection warm-up or path negotiation plus an intermediary idle probe.
- The intermediary behavior can coalesce a delayed FIN with a TCP socket migration.
- The edge can treat the server-sent event stream as a partial close and terminate it.
- The stream can be terminated before the serving runtime flushes its last buffered tokens.
- As a result, the client can see a brief stall, no explicit end marker, and a truncated final JSON object.

**Answer to grade:**

> The best match is Document 1, which covers managed iOS devices behind the Apple HTTP proxy on corporate Wi-Fi.
> 
> **Cause (hypothesis from the investigation, not a confirmed root cause):**
> - When the app is backgrounded and returns, the device does a connection warm-up or path negotiation. The Apple HTTP proxy may also insert an idle probe.
> - This produces an unusual sequence: a delayed FIN coalesced with a keepalive or idle probe, followed by a socket migration (`SOCKET_MIGRATE`).
> - The edge treats that sequence as a definitive stream close (`partial_close=true`, `late_fin=true`) and notifies upstream synchronously.
> - At that moment the serving runtime has not yet flushed its last buffered tokens (`stalled-flush=true`). In one reproduction about 120 bytes were still pending.
> - The client reconnects with a resume token but gets no terminal event (no `[DONE]`-like marker). It sees a short silence, then a truncated final JSON object.
> - The failure is more frequent when the client keepalive interval is above 20s.
> 
> **Mitigations:**
> - Customer-side: enable the SDK's websocket fallback, or set the keepalive to 15s. Websocket fallback gave 0/30 truncations in testing.
> - Server-side: a canary delays terminal emission by 250ms for sessions matching the Apple HTTP proxy heuristics. In canary testing the truncation rate dropped from 12% to 0.8%.
> 
> Other documents describe similar truncation from OS socket resets on backgrounding or network changes, but Document 1 is the one tied to the Apple HTTP proxy and coalesced-FIN behavior.

**Verdict:** correct

**Note:**

---

## 49. qst_0186 (semantic)

**Question:** In the notes about keeping long, stop-and-go chat sessions cheap without replaying the whole history, what storage setup and time-to-live were proposed for keeping the compact per-session state for recent sessions versus longer retention?

**Gold answer:** The notes propose keeping hot, recent per-session anchors in a per-customer LRU store in Redis, while storing longer-term anchors in S3 with a 30-day TTL.

**Gold facts:**
- Hot, recent per-session anchors are kept in a per-customer LRU store in Redis.
- Longer-term per-session anchors are stored in S3 with a 30-day TTL.

**Answer to grade:**

> The best match is the "Stowaway Sessions" notes (Document 1), which propose a two-tier setup. Other notes that touch on the same theme are listed after it.
> 
> **Stowaway Sessions (Document 1)**
> - **Recent sessions:** the compact snapshot is kept in a fast redis tier, and a resume reads from redis while the entry is within its TTL.
> - **MVP TTL:** 24h in redis.
> - **Longer retention:** the snapshot is fetched from S3 (object storage) once it is past the redis TTL.
> - **Open default TTLs:** 7 days by default, 24h for a cheaper tier, and configurable for enterprise. The notes list these as open questions.
> 
> **Other notes with a similar split (Documents 3 and 5)**
> - **Fractured Context (Document 3):** a per-customer LRU store in Redis holds hot sessions, and long-term anchors go to S3 with a 30-day TTL.
> - **Cobalt (Document 5):** the last 24h stays in a local sidecar cache, and older data is archived to object storage and fetched on demand.

**Verdict:** incorrect

**Note:**

---

## 50. qst_0013 (basic)

**Question:** What is the recommended two-stage process for rotating the signing credentials used by GPU image build and promotion pipelines, including how to cut over safely and roll back if something goes wrong?

**Gold answer:** The document recommends a two-phase credential rotation protocol. **Phase A (Preflight, no live swap):** provision a new KMS key version and point the signing alias (kms/gpu-image-signer) at the new version in a feature-flagged/test mode; run test signings and confirm the attestation service accepts the new key version; perform a shadow cross-account copy using the ephemeral CI role and the new signing metadata; then monitor for ~24 hours (or three release windows) for pull/auth regressions. **Phase B (Cutover):** schedule a change window, atomically swap the KMS alias to the new key version, revoke short-lived CI credentials tied to the previous version after a 5-minute grace and rotate ephemeral role sessions, then promote a canary image signed with the new key and watch canary health (latency/error) for ~20 minutes before full fleet promotion; if anything triggers, roll back by reverting the alias to the prior key version and mark the new key version as revocation-pending for forensic review.

**Gold facts:**
- The recommended credential rotation uses a two-phase protocol: Phase A (Preflight, no live swap) and Phase B (Cutover).
- In Phase A, provision a new KMS key version and point the signing alias (kms/gpu-image-signer) at the new version in a feature-flagged or test mode.
- In Phase A, run test signings and confirm the attestation service accepts the new key version.
- In Phase A, perform a shadow cross-account copy using the ephemeral CI role and the new signing metadata.
- In Phase A, monitor for about 24 hours (or three release windows) for pull or auth regressions before cutting over.
- In Phase B, schedule a change window and atomically swap the KMS alias to the new key version.
- After the Phase B swap, revoke short-lived CI credentials tied to the previous version after a 5-minute grace period and rotate ephemeral role sessions.
- In Phase B, promote a canary image signed with the new key and watch canary health (latency and error) for about 20 minutes before full fleet promotion.
- If issues occur, roll back by reverting the alias to the prior key version.
- After rollback, mark the new key version as revocation-pending for forensic review.

**Answer to grade:**

> Document 1 (GPU CI credential rotation and image promotion safety kit) gives the two-phase protocol.
> 
> **Phase A: Preflight (no live swap)**
> 1. Provision a new KMS key version and create the alias kms/gpu-image-signer -> key-vN.
> 2. Deploy the CI adapters (sign-image-action) to use key-vN in a feature-flagged mode. Run test-signings that do not change the promotion ledger, and verify the attestation services accept key-vN signatures.
> 3. Run a shadow cross-account copy with the ephemeral role using the new signing metadata. Confirm the copies succeed in all target regions.
> 4. Monitor for 24h (or 3 release windows) for unexpected pull auth regressions.
> 
> **Phase B: Cutover (the swap)**
> 1. Schedule a change window (SLO: <30m blind window).
> 2. Atomically swap the alias kms/gpu-image-signer -> key-vN.
> 3. Revoke the short-lived CI credentials tied to key-v(N-1) after a 5m grace period, and rotate the ephemeral role sessions.
> 4. Promote a canary image signed with key-vN and verify canary health for 20m on latency and error metrics.
> 5. Proceed to full fleet promotion if no triggers fired.
> 
> **Rollback**
> - If any trigger fires, revert the alias to key-v(N-1) and mark key-vN as revocation-pending for forensic review.
> - Promotion safety matrix triggers:
>   - Signature verification failures: stop promotion, alert security, and revoke the CI key version.
>   - Pull auth errors of ≥3% across ≥2 regions: pause promotion and force an ephemeral credential refresh. If this persists for 10m, roll back automatically and revoke the ephemeral role.
> - Emergency runbook:
>   - If pull auth failures are ≥3% across ≥2 regions, run `./scripts/revoke-ci-ephemeral-sessions --role <ci-ephemeral-publisher ARN>`.
>   - If an image signature mismatch is reported, quarantine the tag by marking it blocked in the promotion ledger.
>   - If problems persist for more than 10m, revert the registry image tag on the affected warm pools to the previous production tag (`terraform apply -var='image_tag=${PREV_TAG}'`) and trigger the warm-pool rolling-replace job if nodes are stuck.

**Verdict:** correct

**Note:**
