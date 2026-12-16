# Exam 1, rule 5: does the document contain the answer?

For each pair, read the document, then write one word after **Contains the answer:**

- yes: the document gives the gold answer on its own.
- part: it states at least one of the facts, not all of them.
- conflict: it answers the question, but with facts that contradict the gold answer (another
  version, an older value).
- no: it is on the subject but gives none of the facts.

Judge against the gold answer and its facts. Add a note when a case is worth quoting.

## 1. qst_0111 / dsid_92e7a4ab117b4ca88995cc0e3186f606

**Question:** What are the acceptance thresholds for rerank performance in the mini-bundle unified inference API, including the required top-1 precision and the P95 latency limit?

**Gold answer:** The rerank acceptance criteria require top-1 precision of at least 88% on the benchmark set, with P95 latency no greater than 220 ms in the hosted region.

**Facts:**
- The rerank acceptance criteria require top-1 precision of at least 88% on the benchmark set
- The rerank acceptance criteria require P95 latency no greater than 220 ms in the hosted region

**Expected documents:**
- Mini-bundle PRD: Unified inference surface for chat, completion, embeddings, and rerank with launch surge plan

**Document:**

~~~~
product

Maya Patel: Quick sync — need to lock the launch slice + acceptance criteria for the unified API surfaces (chat/completions, embeddings, rerank). Doc: https://redwood.internal/specs/unified-api-draft (please review).
Liam Chen: skimmed the doc. main ask: what are the latency SLOs per endpoint for GA? we need numbers for SLA and load tests.
Anika Gomez: proposal in the doc: chat/completions 95th <= 200ms, embeddings <= 150ms, rerank 95th <= 300ms. these are host-mode targets, dedicated gets tighter.
Ravi Singh: those look okay but rerank 300ms depends on batch size. need a fallback path when quantized model causes quality regression.
Jordan Brooks: SDK impacts: clients will need new param for "variant" routing + optional client_hints for expected latency/cost. example: 
```json
{ "model": "redwood-chat-1", "variant": "high-accuracy", "hints": {"max_latency_ms": 200} }
```
Maya Patel: good. acceptance criteria draft:
- API contract stable (no breaking param changes)
- end-to-end e2e tests for chat+embed+rerank with canary rollout
- documented fallback behavior when rerank unavailable (return unranked results + warn header)
- perf: meet SLO on synthetic traffic 95th for target slice
Liam Chen: add quality gating: for rerank we need a small evaluation harness that checks top-1 swap rate <= 3% vs baseline model on the seed prompt set.
Anika Gomez: agreed. also include embedding cosine stability: mean delta < 0.02 for pinned dataset after quantization.
Ravi Singh: cost control: recommend default variant = high-throughput (quantized) on hosted free-tier, opt-in high-accuracy for paying customers. mention autoscale behavior.
Maya Patel: product question: which customers get early access? we have 3 pilots that asked for deterministic rerank + per-route analytics. propose pilot gating: pilot customers -> dedicated biz tier -> private.
Jordan Brooks: rollout plan: feature flag + canary to 5% for two days, monitor 95th latency, error rate, and quality regressions. SDKs: add a minor version bump and changelog entry.
Liam Chen: edge cases to call out in PRD: very long contexts (>= 32k tokens) -> embeddings should return truncated vector + header "x-redwood-truncated: true"; rerank should fallback to chunk-level scoring.
Anika Gomez: also list: malformed embedding requests (non-number float arrays) -> return 400 with example error payload; and empty chat messages -> return 422 with guidance.
Ravi Singh: infra note: need KV cache eviction policy tuned for rerank session affinity; otherwise we see latency spikes. assigned to eng-runtime
Maya Patel: okay owners: product=Maya, eng=Ravi, SDK=Jordan, QA=Liam, research=Anika. next steps:
- Ravi: upload perf numbers by EOD Tue.
- Jordan: draft SDK PR and changelog by Wed.
- Liam: create eval harness repo + baseline scripts.
- Anika: add quantization acceptance tests to the spec.
Maya Patel: any blockers? @Ravi?
Ravi Singh: one: model onboarding for rerank needs re-tokenization script update; might slip if we don't freeze model list.
Maya Patel: can we do a hard freeze for GA candidate models next Tue?
Ravi Singh: yes, if research signs off today.
Anika Gomez: signing off on candidate list after I run the embedding stability sweep tonight. :thumbsup:
deploy-bot: Deploy check: no active deploys; queue clear.
Maya Patel: great — I'll update the PRD with these acceptance bullets and owners, then ping infra + customers for pilot opt-ins. Thanks all. :pray:
~~~~

**Contains the answer:** conflict

**Note:** 

## 2. qst_0090 / dsid_ee5407736eed486b9883a51346d6e9b3

**Question:** What summary turnaround time after transcription completion is the call-summarization customer targeting?

**Gold answer:** They're targeting about 2-3 seconds of summary latency after the transcription job completes.

**Facts:**
- The targeted summary turnaround time after transcription completion is about 2 to 3 seconds.

**Expected documents:**
- Revvy Insights

**Document:**

~~~~
Live call summarization — precision routing & quantization playbook

Context and goal:

This is a working playbook for a customer POC: low-latency, high-accuracy live-call summarization for support centers (voice -> realtime transcript -> concise summary). The target is a mostly-automated pipeline that returns an actionable summary and intent tags to downstream ticketing in ~300ms median, with P95 under 800ms for typical 30s clip windows. The customer emphasizes: minimal hallucination on action items, speaker-aware summaries (agent vs. customer), and strict PII redaction before storage.

Primary constraints and success criteria:
- Latency SLOs: median first-summary token < 300ms after clip end; P95 < 800ms.
- Throughput: support 200 concurrent live calls with 1–4 summary requests per minute per call.
- Cost target: reduce hosted large-model tokens by >= 60% via cascade and caching relative to always-13B baseline.
- Quality: Extractive recall >= 0.85 (measured on human-labeled action items), abstractive summary fluency > 4.0/5 in spot checks, hallucination incidents < 1%.
- Privacy: PII redaction before any persisted embeddings; end-to-end encryption by default.

High-level architecture (pipeline sketch):
1) Audio ingestion -> streaming ASR (3rd-party or customer-provided). ASR emits partial transcripts + speaker diarization tokens.
2) Lightweight keyword/intent filter (on-edge tiny model or regex rules) to detect obvious non-summary cases (hold music, silent channels).
3) Small quantized model (2.7–6B quantized Q4/Q5) for fast extractive summary + confidence score. Produces: bullet points, extracted actions, confidence.
4) Router: if low confidence or long-turn complexity -> escalate to larger quantized model (13B Q4/GPTQ variant) in hosted tier for abstractive rewrite.
5) Post-process: PII scrubber, canonicalization, ticket creation payload, metadata logging (model used, tokens, latency).
6) Fallback: if top-tier model unavailable, return extractive summary with human-in-the-loop flag.

Why a cascade for this POC:
- Live summarization has tight tail-latency and high volume; always-serving large models is expensive.
- Many calls are routine and extractive summaries are sufficient; a cheap quantized model can handle the majority.
- Router enables balance between latency/cost and quality with clear observability.

Model selection rationale and candidates:
- Edge/tiny filter: Distil-RoBERTa intent classifier or 100M BiRNN fallback; inference must be < 5ms per transcript chunk.
- Fast extractive model: Llama 2 7B quantized (Q4_K_M / GPTQ) or a pruned 3B opt variant. Prioritize: low memory footprint, strong factual extraction.
- Abstractive quality model: 13B open model (Redwood-curated variant) compiled with kernels for NVidia A10/A100. Evaluate both 13B fp16 and 13B-GPTQ-4bit for cost/latency tradeoffs.
- Safety/PII scrubber: rule-based pipeline + small NER model (fine-tuned) running before any downstream persistence.

Quantization strategy (practical plan):
- Start experiments with post-training GPTQ for 4-bit (gptq-pt) on the selected 13B and 7B checkpoints. Measure latency, perplexity delta, and extractive recall.
- For 7B fast model: target Q4_K_M or Q5 to reduce memory and keep KV cache friendly. Aim to fit in 8GB GPU l2 cache for shared-hosted pools.
- For 13B: attempt GPTQ-4 with outlier handling (per-channel clipping) + per-token dequant fallback for rare positions where accuracy drops.
- Evaluate dynamic precision routing: if a request has many numeric tokens (IDs, addresses) mark for higher-precision path.
- Document model artifacts (checksum + quantization recipe) and tie them to rollout tags in the console.

KV cache and prefix caching heuristics:
- Session-level KV cache for ongoing conversation (persisted in memory for up to 20 minutes idle) to avoid recomputing expensive context key-value pairs across successive summary requests.
- Prefix compression: canonicalize repeated system prompt material and store compressed pointers in cache to reduce token footprint.
- Cache invalidation: new topic detection (simple topic shift classifier) -> flush KV to avoid stale context leakage.

Prompt engineering & prompt pipeline:
- Minimal system prompt for extractive model: explicit instruction to: (1) list 3 action-items max, (2) tag urgency, (3) mark speaker attribution. Keep prompt <= 80 tokens.
- For abstractive rewrite: include structured placeholders: "[EXTRACTED_ACTIONS]", "[KEYPOINTS]", "[CUSTOMER_QUOTE]" to guide compression and reduce generation variance.
- Use constrained generation settings: max_new_tokens 120, temperature 0.0–0.2, top_p 0.8 for rewrite stage.
- Add safety tokens: post-generation NER pass and heuristic checks for hallucinated numbers/dates (if generation contains a 16-digit number or SSN-like pattern, route to human review).

Routing & fallback logic (decision tree):
- If extractive_confidence >= 0.9 -> return extractive summary (fast path).
- If confidence in [0.6,0.9) and tokens < 350 -> send to 13B-hosted rewrite for clarity.
- If confidence < 0.6 or extractive length > 6 bullets -> escalate.
- If hosted capacity saturated -> degrade to extractive summary + human-review flag and enqueue for async rewrite when capacity frees up.

Evaluation plan and metrics (POC):
- Offline dataset: 2k annotated transcripts (diverse acc regions), with labeled action items, gold abstractive summaries, and speaker tags.
- Real-time test harness: replay ASR stream with timing jitter and network emulation (packet loss, delay).
- Metrics:
  - Latency P50/P95/P99 for both extractive and abstractive flows.
  - Extractive recall/precision on action items.
  - Abstractive ROUGE-L and human Fluency/Hallucination score.
  - Cost: tokens and effective $/summary.
  - Failure modes: percent flagged for human review.

Experiment schedule (6-week POC sprint):
- Week 1: baseline measurements (always-13B hosted), gather dataset, small filter prototype.
- Week 2: quantize 7B candidate, benchmark locally (latency, extractive recall).
- Week 3: deploy 7B fast path in canary; A/B test against baseline on 20% traffic.
- Week 4: GPTQ-4x 13B variant rollout to second canary; run escalations and monitor quality deltas.
- Week 5: safety/PII integration, KV caching enabled for canary; stress test with 200 concurrent sessions.
- Week 6: compile results, cost analysis, and run executive demo.

Observability and instrumentation (what to log):
- Model selection event (model_id, quantization_recipe, tokens_consumed, latency_ms).
- Confidence scores and routing decisions.
- Token-level cost attribution and cumulative cost per call.
- Traces for ASR -> extract -> rewrite -> post-process with spans and error tags.
- Privacy audit logs for any PII redaction events.

Rollout and reliability controls:
- Canary percentages controlled by route policy in Redwood Console; automatic rollback on quality regression > 5% or latency SLO breach for 5m window.
- Circuit breaker: if hosted-13B average queue time > 200ms, switch to extractive-only route.
- Graceful degradation: include clear UI markers when summary is extractive-only and possibly incomplete.

Open questions / risks (items for customer workshop):
- ASR quality variability across accents: do we need to include accent-specific models or post-translation normalization?
- Regulatory limits on recording storage: customer mandates immediate ephemeral processing for EU calls — requires private-deploy variant.
- Is the customer willing to accept extractive-only summaries for some % of calls to meet cost targets?
- Human-in-the-loop SLA: acceptable turnaround for async rewrite requests?

Immediate action items (next 2 weeks):
- Annotate 500 representative transcripts (priority: complex calls, escalations) and hand-label action items. Owner: Ethan.
- Spike: GPTQ recipe trial for 13B candidate (Liam) — measure P95 latency on A10.
- Build replay harness with simulated jitter and mixed ASR error rates (Marisol).
- Draft canary rollout plan for Redwood Console with traffic % steps and automated health checks (Priya).

Appendix — quick checklist for experiments:
- [ ] Confirm ASR latency and transcript partials shape (word-per-sec distribution).
- [ ] Choose 7B and 13B checkpoints, store checksums.
- [ ] Run GPTQ-4 on training snapshots, keep unquantized reference for A/B.
- [ ] Implement confidence heuristics and logging schema.
- [ ] Add PII scrubber to pre-persist pipeline and test with synthetic PII cases.

Notes to self / workshop talking points:
- Emphasize tradeoff: many calls are solved cheaply — our cascade reduces cost without increasing human review burden.
- Show demo variations: fast extractive live view vs final abstractive ticket text.
- Prepare fallback SLAs and human-review UX (how tickets show "needs clarity").

End of doc — this remains a living draft. Update after first canary run with measured deltas and chosen quantization recipe.
~~~~

**Contains the answer:** no

**Note:** 

## 3. qst_0303 / dsid_054ac53694cf4bde85cfa1264d16aa8d

**Question:** Which teams are required to sign off on the dedicated capacity intake rubric, and what two follow-up dependencies were noted for the next steps work?

**Gold answer:** The rubric requires sign-off from Solutions, Sales, Runtime Eng, Capacity Ops, and Security. The two follow-up dependencies noted were ENG-23145 (autoscaler safety checks) and PM-904321 (Console intake form redesign).

**Facts:**
- The dedicated capacity intake rubric requires sign-off from Solutions, Sales, Runtime Eng, Capacity Ops, and Security.
- A follow-up dependency for next steps work was ENG-23145 for autoscaler safety checks.
- A follow-up dependency for next steps work was PM-904321 for Console intake form redesign.

**Expected documents:**
- Dedicated capacity intake heuristic and stakeholder synthesis

**Document:**

~~~~
Dedicated capacity prioritization workflow for enterprise tail-latency guarantees

description:
Workstream to define a repeatable intake + prioritization workflow for enterprise Dedicated capacity requests that require explicit tail-latency guarantees (p99/p99.9). Current intake artefacts focus on throughput and monthly commit sizing; this ticket captures a separate rubric and operational runbook covering: 1) How PMs surface tail-latency requirements during sales handoff, 2) How we translate customer-level latency SLOs into model / GPU class / batching / caching constraints, and 3) The prioritization policy when reserved capacity is scarce (e.g., hybrid burst vs. hard latency SLAs).

proposal:
Deliver two artifacts: (A) a scoring rubric that ingests a short preflight questionnaire (latency SLO, traffic shape, max token length, acceptable cost uplift) and outputs recommended GPU family + reserved qps + min-batch and KV cache profile; (B) an ops decision tree used by capacity concierge to accept/decline/modify commitments and offer mitigations (fallback model variants, regional failover, latency-only reserved lanes). Implement initial automation to surface recommendations in the intake UI and as a summary in the SLA proposal PDF.

decision_log:
2026-03-10: PM sync decided to treat tail-latency guarantees as a separate scoring axis from throughput commitments. 2026-03-11: Engineering agreed to expose per-GPU latency curves for standard model families to feed rubric. 2026-03-12: Design approved a compact intake flow that pushes only required burden to sales reps.

acceptance_criteria:
A compact preflight questionnaire added to the enterprise intake that captures: p95/p99 targets, traffic spike factor, max prompt+response token length, strictness (soft/hard), region preference
A scoring rubric document that maps questionnaire answers to: recommended GPU family (e.g., A100-80G, H100-80G, L4x2), reserved qps range, suggested min-batch and caching profile, and an estimated cost uplift percentage
An ops runbook with decision tree for 3 outcomes: Approve as-is, Approve with mitigations, Escalate to Architecture Review Board
Prototype integration in intake UI that shows a "Recommended SLA" card and a downloadable SLA proposal draft
Stakeholder signoff from Sales Engineering, Capacity Ops, and Runtime Engineering on the recommended mappings
At least one live customer intake processed through the new workflow (can be a pilot) with post-mortem recorded

tasks:
Create preflight questionnaire copy and embed fields into intake form
Collect latency curves and operational constraints from Runtime Engineering for top 4 model families
Design scoring rubric spreadsheet and validation harness (sample inputs + outputs)
Implement UI "Recommended SLA" card prototype in intake tool (read-only initially)
Draft ops runbook and escalate paths for capacity shortages
Pilot the process with two enterprise accounts and capture telemetry and feedback
Iterate rubric thresholds based on pilot latency data and cost impact

risks:
Latency curves vary significantly with customer prompt distributions; rubric may under/over-provision if inputs are inaccurate
Customers may request hard p99.9 guarantees that are cost-prohibitive without vendor-specific custom kernels
Misalignment between sales expectation and actual achievable SLOs leading to churn
Operational complexity: enforcing reserved latency lanes may conflict with existing autoscaling policies

comments:
2026-03-09 Aisha P: Initial draft; want to avoid coupling with throughput-only playbooks — recommending separate lane for tail-latency.
2026-03-10 Lucas R: Runtime can provide p99 curves for common model+gpu combos; will need sample prompts to validate.
2026-03-11 Priya R: Ops needs clear mitigation templates we can offer instead of blanket "no" decisions (e.g., carve a small latency lane with burst credits).
2026-03-12 Olivier M: Short intake UX approved; pushing long-form technical survey to a follow-up link to reduce sales friction.
2026-03-12 Diego M (assignee): Picking up tasks 2 and 4; will coordinate with Runtime Eng for data ingest format.

notes:
Avoid promising specific 99.99% numbers until we have production telemetry across GPU families. This work should feed the automated SLA recommender (future PM ticket).
~~~~

**Contains the answer:** no

**Note:** 

## 4. qst_0050 / dsid_3e7cf5be42d84f2880858c726b65998f

**Question:** What is the proposed HTTP header scheme for attributing API traffic to quickstart templates, including how the header value is formatted and the opt-in header?

**Gold answer:** The proposal is to tag template-originated API traffic with an optional header `X-Redwood-Template`, whose value is formatted as `<template_name>@<template_version>;<language>` (e.g., `rag-agent@1.1.0;python`). An additional opt-in header `X-Redwood-Template-Opt-In` is set to `true` or `false`.

**Facts:**
- API traffic originating from quickstart templates is tagged with an optional HTTP header named X-Redwood-Template.
- The X-Redwood-Template header value is formatted as <template_name>@<template_version>;<language> (for example, rag-agent@1.1.0;python).
- An additional opt-in header named X-Redwood-Template-Opt-In is included and is set to true or false.

**Expected documents:**
- Quickstarts Adoption KPIs (Hosted API) — draft sheet

**Document:**

~~~~
Quickstart Templates: KPI + telemetry requirements (events, tags, dashboards)

description:
Goal
Define a minimal, privacy-safe telemetry spec for Quickstart Templates (RAG + agents) so we can measure adoption + activation ("time-to-first-success"), and so Console/Analytics can segment template-originated traffic.

This ticket produces:
1) Event + tag definitions (what we capture, where it’s emitted, cardinality rules)
2) Source-of-truth definitions for KPIs (especially TTFS)
3) Implementation guidance for SDK/templates + gateway allow-listing
4) Dashboard requirements for Console/Analytics

Context
DevEx is shipping language templates + a small CLI (init/doctor) and wants to measure:
- template adoption (created projects, active installs)
- activation (successful first run)
- retention (active installs after N days)
- support deflection (docs/troubleshooting effectiveness)

Constraints
- Must not leak prompts, user content, PII, or customer identifiers.
- Must avoid high-cardinality dimensions in metrics.
- Tagging must work behind restrictive corporate proxies; telemetry should be opt-in and degrade gracefully.

Non-goals
- Full product analytics instrumentation for all SDK usage.
- Any per-user tracking requiring customer consent flows.
- Capturing document contents, embeddings payloads, or tool outputs.

Proposed measurement model (high level)
We measure template success primarily via:
A) CLI/template-local events (init, doctor, deploy) -> sent to analytics via a lightweight endpoint (opt-in)
B) API request tagging (template tags on inference calls) -> server-side derived KPIs (first successful completion)
C) OTel spans/metrics (for operational visibility) -> not used as the primary source for product KPIs

KPI definitions (v1)
1) Activation rate: % of installs that reach a first successful completion within 60 minutes of init
- numerator: installs with a "first_success" within window
- denominator: installs with init

2) Time-to-first-success (TTFS)
TTFS is computed per install_id as:
- start: template_init timestamp (CLI) OR first tagged API request timestamp (fallback if CLI telemetry disabled)
- end: first API response that meets "success" criteria
- report median / p75 / p90 by template_name + language

Success criteria (for the API-derived end event):
- HTTP 2xx from inference endpoint
- streamed responses must complete normally (no client disconnect before final chunk) OR non-streaming returns a complete response
- response has > 0 output tokens
- not classified as a retry-exhausted/network failure

3) Template retention (D7)
% of installs that have >= 1 tagged successful completion on day 7 (UTC) after init

4) Support deflection proxy metric
Reduction in template-related tickets per 100 active installs (requires Support tagging alignment; tracked separately)

Telemetry: required tags (used for segmentation)
These are the only tags we intend to use for KPI dashboards.

Tag keys (stable):
- rw.template.name: e.g. "rag-agent"
- rw.template.lang: "python" | "typescript"
- rw.template.version: semantic version from template release (e.g. "0.3.1")
- rw.template.install_id: UUID v4 generated on init (stored locally in .redwood/template.json)
- rw.template.channel: "cli" | "github" (set by scaffolder; github = user cloned/copied)

Optional tags (allowed but not required for v1 KPIs):
- rw.template.deployment: "local" | "docker" | "kubernetes" | "fly" | "render" (bounded set)
- rw.template.vectorstore: "local" | "hosted" | "none" (bounded set)

Rules
- install_id must be random (UUID v4) and never derived from user/device identifiers.
- Do not include repo name, file paths, hostname, email, org name, customer_id, IP address, prompt text, retrieved chunks, or tool output.
- Values must be from bounded enumerations where possible. template.version is the only semi-unbounded field; OK for event analytics, NOT for metrics cardinality.

Where tags are emitted
1) API request tagging (primary)
Templates must attach the tags to inference requests via a Redwood-supported mechanism.
Implementation guidance (v1):
- Prefer a single allow-listed header carrying encoded key/value pairs (validated at gateway)
  - Header name: "x-redwood-template-tags"
  - Format: semicolon-separated "k=v" pairs; keys restricted to the list above; values length-limited (<= 64 chars per value)
- If header is blocked by a corporate proxy, templates must allow users to disable it via env var:
  - REDWOOD_TEMPLATE_TELEMETRY=off
- For users who disable headers, we still compute partial TTFS using first tagged API request if available; otherwise only CLI funnel metrics (if enabled)

2) CLI events (secondary)
CLI emits minimal events to Redwood analytics endpoint (opt-in). These events are useful for funnel drop-off analysis that the gateway can’t see.

CLI event schema (all fields optional except event_name + timestamp):
- event_name
- timestamp
- rw.template.name/lang/version/install_id/channel
- outcome: "success" | "failure" (for doctor/deploy)
- error_class (bounded; see below)

Event list (v1)
A) CLI events
1. template_init
- emitted when CLI scaffolds a project successfully
- includes: name/lang/version/install_id/channel

2. template_doctor_run
- emitted at start and end (two events or one with outcome)
- includes outcome and error_class if failure

3. template_deploy_attempt
- emitted when user runs deploy command (if we ship it in v1) OR runs guided deploy script

4. template_deploy_success

B) API-derived “activation” events (server-side)
These are derived by Analytics from tagged traffic; templates do not emit explicit “success” events.
5. template_first_tagged_request
- first time we see install_id on an API request

6. template_first_success
- first time we see a successful completion per install_id

Error taxonomy (bounded values)
Used ONLY for CLI outcomes + (optionally) template-local error reporting; not required for API-derived KPIs.
- auth_invalid_key
- auth_missing_key
- quota_rate_limited (429)
- quota_insufficient_balance
- network_timeout
- network_dns
- network_tls
- streaming_disconnect
- tool_schema_validation
- retrieval_empty
- retrieval_backend_error
- config_invalid
- otel_exporter_misconfigured
- unknown

Dashboard requirements (Console/Analytics)
1) Templates overview
- Active installs (7d)
- Activation rate (60m)
- Median TTFS (by template + lang)
- Top failure classes from CLI doctor (last 7d)

2) Funnel dashboard
init -> first_tagged_request -> first_success -> deploy_success (if available)
- drop-off at each step
- breakdown by lang and channel (cli vs github)

3) Operational correlation (link-out)
From a segment (template_name/lang) provide links to:
- template-tagged traffic filters in Console usage analytics
- SLO dashboard from observability-pack (latency, error rate, streaming disconnect rate)

Open questions / decisions
- Decision: make header-based tagging opt-in and documented due to known proxy header restrictions. Default remains ON for CLI-created projects, but README must include “turn off telemetry tags” option.
- Decision: do not use OTel as KPI source-of-truth (sampling + customer-controlled collectors make it unreliable for adoption metrics).

Acceptance criteria
- Written spec (this ticket) reviewed by DevEx + Observability + Privacy/Security.
- Analytics can compute TTFS and activation rate using:
  - CLI init events when available
  - API-derived first_success from tagged requests
- Cardinality guidelines documented and agreed (no freeform tags).
- Console/Analytics owners confirm dashboard fields and filtering requirements.

Links / related work
- PR: redwood-quickstarts #115 (template telemetry tags)
- PR: redwood monorepo #18421 (gateway allowlist for telemetry header)
- PR: redwood monorepo #18439 (Console filter for template-tagged traffic)
- Thread: #devex "template-telemetry-tagging-and-privacy" (opt-in + redaction)

Notes for implementers
- SDKs should expose a safe, explicit hook for passing template tags without requiring userland header mutation.
- Ensure request-id propagation: log fields must include Redwood request_id and install_id (install_id only if telemetry is enabled).
- Any telemetry endpoint for CLI must accept anonymous, unauthenticated events OR use API key with strict rate limits; do not require user identity.


comments:
2025-02-06 (Nikhil Sharma): Creating as P0 so we don’t ship templates without measurable activation. Need TTFS definition + tagging mechanism that won’t explode metric cardinality.
2025-02-10 (Logan Wright): Drafted initial event list. Strong recommendation: derive "first_success" server-side from tagged requests rather than trusting client-side events.
2025-02-12 (Allison Grant): +1 on bounded attributes. Please avoid template.version on metrics; OK for event analytics. Also do not attach install_id to OTel metrics (traces/logs OK).
2025-02-18 (Marcus Lin): Privacy review notes: install_id must be random; forbid repo name / hostname. Provide explicit opt-out env var and ensure redaction processors cover headers in logs.
2025-02-25 (Henry Cho): Ensure success criteria accounts for streaming completion; don’t count partial streams as success. Also want dashboard breakdown by language + channel.
2025-03-02 (Brian Murphy): Gateway can allowlist a single header with strict validation + max length; prefer one header over many to reduce proxy issues and simplify support.
2025-03-05 (Sergio Costa): Dashboards: funnel + TTFS + activation are straightforward once tags are in warehouse. Need stable tag keys and a clear mapping doc for Console filters.
2025-03-10 (Nikhil Sharma): Incorporating incident learnings: some corp proxies block unknown headers. Mark tagging as opt-in with documented disable flag; CLI still usable without it.
2025-03-13 (Logan Wright): Final spec agreed. Action items moved to ENG tickets for SDK hooks + request-id propagation; Console team confirmed filter requirements.
~~~~

**Contains the answer:** conflict

**Note:** 

## 5. qst_0433 / dsid_3551e406f6084bf4a6a7f248ce0b009a

**Question:** What is Redwood Inference's end-to-end process for rotating secrets and credentials used by production services (including emergency rotation)?

**Gold answer:** For planned rotation, the owning service team identifies the secret (Vault path) and **all consumers** via the Credential Dependencies inventory, confirms tier/cadence and access, then rotates using a repeatable pattern: preferably **dual-valid overlap** (generate new credential → write as a new Vault version without deleting old → deploy/update consumers to read latest and, if applicable, accept old+new → monitor auth/health for ≥30 minutes (≥60 for Tier 0) → disable/deprecate the old credential at the issuer → remove the old Vault version after the overlap window, default 7 days) or, if overlap isn't possible, a **cutover** (scheduled change window → change issuer-side credential → immediately update Vault → restart/redeploy all consumers → validate/rollback if needed). After any rotation, they complete the verification checklist (ensure all rollouts/reloads completed, monitor auth/dependency metrics, run critical canaries, confirm audit logs and that any break-glass access is revoked) and record the event in a change record.

For **emergency rotation** (suspected compromise/exposure/anomalies), an incident is opened and "emergency secret rotation" is declared (secret names/paths only), break-glass may be used via the approved workflow for **time-limited (60 min)** Tier 0/1 rotate access with full audit logging; the IC/Security/SRE prioritize and rotate **Tier 0 then Tier 1**, selecting dual-valid where possible or cutover otherwise, updating issuer + Vault and restarting/redeploying all consumers, pausing to reassess if impact worsens, recording exact timestamps, then revoking break-glass immediately and documenting rotated secrets/services plus any follow-up rotations (derived/cached tokens) in the incident timeline and post-incident summary for Security review.

**Facts:**
- For planned rotation, the owning service team identifies the secret (Vault path) and all consumers via the Credential Dependencies inventory.
- For planned rotation, the owning service team confirms tier and cadence and access before rotating.
- Preferred planned rotation method is dual-valid overlap: generate a new credential, write it as a new Vault version without deleting the old, deploy/update consumers to read the latest and if applicable accept both old and new, monitor authentication and service health for at least 30 minutes (at least 60 minutes for Tier 0), then disable or deprecate the old credential at the issuer, and remove the old Vault version after the overlap window (default 7 days).
- If overlap is not possible, planned rotation uses a cutover: schedule a change window, change the credential at the issuer, immediately update Vault, restart or redeploy all consumers, and validate with rollback if needed.
- After any rotation, the team completes a verification checklist that includes ensuring all rollouts/reloads completed, monitoring auth/dependency metrics, running critical canaries, confirming audit logs, and revoking any break-glass access.
- After any rotation, the rotation event is recorded in a change record.
- For emergency rotation (suspected compromise, exposure, or anomalies), an incident is opened and emergency secret rotation is declared using secret names/paths only.
- During emergency rotation, break-glass access may be used via the approved workflow for time-limited (60 minute) Tier 0/1 rotate access with full audit logging.
- During emergency rotation, IC/Security/SRE prioritize rotating Tier 0 then Tier 1.
- During emergency rotation, they use dual-valid overlap where possible or cutover otherwise, update the issuer and Vault, and restart/redeploy all consumers.
- During emergency rotation, they pause to reassess if impact worsens and record exact timestamps.
- After emergency rotation, break-glass access is revoked immediately and the rotated secrets/services and any follow-up rotations (derived/cached tokens) are documented in the incident timeline and post-incident summary for Security review.

**Expected documents:**
- Secret management standard (production)
- Break-glass and emergency access (production)
- Production secret rotation runbook
- Control plane credential dependencies (inventory)
- Emergency secret rotation during an incident
- Post-rotation verification checklist (production credentials)

**Document:**

~~~~
Secret lifecycle matrix and SIEM mapping

Purpose:
This document provides a concise operational runbook and classification matrix for all secret types used across Redwood Inference, plus a recommended SIEM mapping for audit events and evidence automation hooks. It is intended for on-call SREs, SecOps, and platform engineers who operate the Vault clusters, rotation jobs, and SIEM pipelines.

Scope:
- Secrets in scope: long-lived service credentials, short-lived ephemeral tokens, database credentials, SSH keys, signing keys, TLS private keys, third-party API keys, and machine identity certificates.
- Not in scope: user-facing passwords stored in 3rd-party SaaS (except where we keep copies), PII unrelated to secret access.

1) Secret classification matrix (high-level)
Columns: secret_type | example | confidentiality | rotation-frequency | storage | owner | emergency-flag
- service-account-key | GCP JSON key / AWS static creds | H | 24h (if ephemeral) / 90d (if static) | Vault (transit + kv-v2) | eng-platform | true
- db-admin-user | postgres admin user password | H | 7d | Vault kv-v2 with versioning | infra-database | true
- product-api-key | external payment provider | M | 30d | Vault kv-v2 + metadata (source) | integrations | false
- tls-private-key | cert private key for edge | H | 365d (rotation coordinated with CA) | HSM-backed Vault (if available) | infra-networking | true
- signing-key | internal model-signing key | H | 90d + rekey on personnel change | HSM or secure vault mount | applied-ml | true
- ephemeral-session-token | ephemeral token issued by STS | L | 0 (TTL-based) | not persisted server-side; ephemeral cache only | auth-service | false
Notes: H = high, M = medium, L = low. Emergency-flag indicates whether break-glass flows are permitted.

2) Vaulting & storage guidelines (patterns)
- Prefer kv-v2 for versioned storage of static secrets; enable max_versions and configure periodic pruning jobs.
- Use transit for signing/encryption operations; never export raw key materials from KMS/HSM-bound keys.
- HSM-backed keys mandatory for production TLS/private signing keys and any customer-sensitive encryption keys.
- Metadata: every KV entry must include: owner, team, jira_ticket, allowed_roles (RBAC-v2 group ids), last_rotation_ts, rotation_policy_id. This metadata is critical for automation and evidence generation.
- Access policy hygiene: use least privilege in Vault policies; map Vault policies to RBAC-v2 roles (see mapping table in appendix). Avoid large coarse-grained policies.

3) Rotation workflows (standard flow for non-emergency rotations)
Trigger: scheduled rotation job OR owner-initiated via playbook.
Pre-conditions:
- A runbook ticket exists (JIRA) with scope and rollback plan.
- Relevant consumers are known and have test harnesses.
Steps:
1. Create new secret version in Vault (kv-v2 create). Tag with rotation_job_id and set state to staging.
2. Run compatibility tests in staging environment (smoke requests to dependent services).
3. Update consumer service config to read new version (use version-aware fetch).
4. Gradually rollout using canary percentage (default 5% -> 25% -> 100%) with automatic rollback on error thresholds.
5. After successful rollout and 24h observation window, mark previous versions for archival and set deletion_ttl per policy.
6. Emit evidence bundle: rotation_job_id, commit diff, test results, rollout percentages, final status. Persist bundle to evidence-bucket and append pointer to Vault metadata.
Automation hooks: rotation job should call the evidence automation endpoint (see linked_artifacts) to push structured JSON for audit and SIEM ingestion.

4) Emergency/Break-glass procedure (temporary tokens and remediation)
Use only when a secret is believed compromised and immediate containment is required.
Steps:
- Pager escalation: declare incident on-call -> create incident ticket -> notify infra-sec slack-#sec-ops.
- Short-lived workaround: issue a short-lived ephemeral token from a privileged vault role with TTL <= 1h for remediation tasks. Log issuance in audit with tag break_glass=true and include approver (Slack link or issuer id).
- Rotate compromised secret using the emergency rotation playbook: create replacement secret, update critical consumers in parallel (scripting recommended), monitor for failures.
- Post-incident: mandatory rekey of any roots/HSM material that may have been exposed; rotate downstream derived keys.
- Evidence: collect audit_log_ids, rotation_job_id, approver_slack_ids, and a snapshot of active sessions. Attach to incident ticket.
Guardrails:
- Break-glass tokens must be single-use and require at least one on-call approver (not the issuer) to be stamped in Slack or ticket system.
- All break-glass events auto-create a post-mortem check-in meeting scheduled within 48 hours.

5) RBAC-v2 mapping principles (summary)
- Map least-privilege roles to Vault policies via a canonical mapping table (role_id -> allowed_policies). Example roles: platform-deployer, infra-operator, sec-auditor, svc-account-reader.
- Admin scopes: only a small set of long-lived service principals hold unbounded policy updates; these actions require audit approval and MFA for UI/API actions.
- Temporary elevation: use ephemeral group membership with TTL and an approval ticket; all elevations logged in audit.

6) SIEM export & audit schema (recommended fields)
Event envelope fields (minimum): event_id, timestamp_utc, actor_id, actor_type (user/service), action, target_path, target_type, request_id, request_payload_hash, response_status, policy_eval (allowed/denied), rbacsnapshot (role ids active), rotation_job_id (optional), evidence_bundle_id (optional), break_glass (bool), approver_id (optional).
Suggested mapping examples:
- vault.kv.read -> action: secret_read | target_path: kv-v2/data/myapp/creds | policy_eval -> allowed
- vault.kv.create -> action: secret_write | include rotation_job_id in metadata when part of rotation flow
- vault.hsm.sign -> action: cryptographic_sign | target_type: transit-key | policy_eval -> allowed/denied
Notes: keep payloads small in SIEM — store hashes and pointers to evidence-bucket rather than full secrets.

7) Evidence automation (what to capture and how)
Minimum evidence capture per rotation or break-glass: rotation_job_id, initiator_id, approver_id(s), changed_paths[], version_before, version_after, test_results_url, rollout_timeline (timestamps), related_jira, related_incident_id.
- Evidence ingestion: rotation jobs post JSON to evidence-ingest API; service stores JSON to S3 with immutable object lock and returns evidence_bundle_id.
- SIEM pipeline pulls metadata (not secret contents) and indexes fields listed in audit schema for search and alerting.

8) Operational runbook snippets (commands & checks)
- Create new kv version: vault kv put secret/data/myapp cred=@new_creds.json metadata.rotation_job_id=RJOB-123
- List active policies for a token: vault token lookup -format=json | jq '.policies'
- Check last_rotation_ts metadata: vault kv get -format=json secret/data/db-admin | jq '.data.metadata.last_rotation_ts'
- Evidence push (curl): curl -X POST -H \"Content-Type: application/json\" -d '{\"rotation_job_id\":\"RJOB-123\",\"changed_paths\":["secret/data/db-admin"]}' https://evidence.redwood.internal/ingest

9) Appendix: policy and key naming conventions (short)
- Vault mount paths: secret/data/<team>/<service>
- Rotation job ids: RJOB-<YYYYMMDD>-<svc>-<seq>
- Evidence bundle ids: EB-<sha1prefix>
- RBAC role ids: role:<team>:<role>

10) Open action items
- (OWNED: Liam) Add automated smoke tests for all DB credential rotations by 2025-01-31.
- (OWNED: Sofia) Publish canonical RBAC-v2 -> Vault policy mapping to Confluence and link from Vault UI.
- (OWNED: DevOps) Add HSM-backed key usage telemetry into SIEM exports.

Contact & escalation
- Primary owner: Asha Patel (asha.patel@redwood.ai)
- On-call secops: see internal rota (linked in Confluence).

Revision history: 2024-11-18 initial draft by A. Patel; 2025-06-03 added SIEM schema examples (S. Martinez); 2026-02-20 updated break-glass guardrails and evidence lifecycle (Devon Reed).

~~~~

**Contains the answer:** part

**Note:** 

## 6. qst_0100 / dsid_d5585bde4d444072a28952ed282c7526

**Question:** What change was applied to reduce the latency spike caused by a KV cache and continuous batching regression on the us-west-2 inference production cluster?

**Gold answer:** They hotpatched the affected model routes to disable continuous batching and tightened batching limits (e.g., lowering max_batch_tokens from 4096 to 2048 and batch_timeout_ms from 15 to 5), which quickly reduced queue depth and brought p95 latency back down.

**Facts:**
- A hotpatch was applied to the affected model routes on the us-west-2 inference production cluster.
- The hotpatch disabled continuous batching on the affected model routes.
- The hotpatch tightened batching limits, including lowering max_batch_tokens from 4096 to 2048.
- The hotpatch tightened batching limits, including lowering batch_timeout_ms from 15 to 5.

**Expected documents:**
- incidents

**Document:**

~~~~
incidents

incident-bot: ALERT: Elevated KV cache memory growth + tail latency spike in prod-us-west-2. Detector: kv-cache-guardrail (p95 RPS anomaly). Service: batch-scheduler / continuous-batching. Auto-runbooks: kv-cache-oom, pack-shed-fairness. Link: https://redwood.internal/alerts/1865054321 :rotating_light:

maria (oncall): seeing 95th token latency jump to ~2.4s and a rapid increase in total KV entries from 120M -> 320M in ~8m. Paging activity up 5x. Customers showing 5xx in front-ends. @elaine can you confirm customer impact?

elaine (cs): DataWare reporting intermittent 503s for embedding jobs started ~15:03 PDT, volume ~2% of their requests but blockers for a few pipelines. They're asking if this is on our side.

arpit (eng-runtime): I pushed a minor scheduler change 2h ago that adjusted fairness weights for short-vs-long request bins (PR #4126). It deliberately increased packing density for short requests; I'm worried it increased head-of-line on large streaming requests causing continuous-batching KV footprint to blow up. Rolling that back is possible immediately.

jonas (sre): TL;DR: mixed workload -> scheduler favored short requests -> long streams got batched into same GPU instances without releasing KV cache fast enough -> cache blowup + paging thrash -> tail latency spike. Paging metrics: read_io_wait increased, page-ins doubled, and eviction churn high.

priya (prod-eng): Can we take a quick mitigation: 1) disable continuous batching on affected model pools, 2) apply a temporary packing cap in scheduler (max batch size 64 -> 32), 3) throttle prefetch. Which is lowest-risk?

arpit (eng-runtime): Disable continuous batching per pool is lowest risk. Command to toggle: ```
# disable continuous batching for model-pool: llm-prod-usw2-1
redwoodctl pool update llm-prod-usw2-1 --continuous-batching=false
```

maria (oncall): I'll run the disable now on the busiest pools while arpit prepares the rollback PR. Executing: ```
> redwoodctl pool update llm-prod-usw2-1 --continuous-batching=false
Updating pool llm-prod-usw2-1... OK (applied to 12 nodes)
```

incident-bot: NOTE: Runbook step completed: continuous-batching disabled for llm-prod-usw2-1 by maria (oncall) at 1865054402.

jonas (sre): within 90s we should see KV growth slow. Paging IO should drop. Keep an eye on page_fault_rate and evictions/sec.

(2m later) arpit (eng-runtime): started rollback PR #4128 to restore previous fairness weights. I can hotpatch scheduler in prod if approved. Patch involves reducing short-request bias by 30%.

elaine (cs): telling DataWare this is an ongoing prod incident; mitigation in progress, they should see reduction in errors in ~5-10m.

maria (oncall): metrics: KV total entries plateauing and now trending down. p95 tokens dropped back to ~700ms. DataWare reporting fewer 503s. Good so far.

arpit (eng-runtime): preparing hotpatch: ```
# hotpatch scheduler -> adjust bin_weights
curl -X POST https://internal-api.redwood/scheduler/hotpatch \
  -d '{"pool":"llm-prod-usw2-1","bin_weight_delta": {"short": -0.3, "long": +0.3}}' \
  -H 'Authorization: Bearer $OP_TOKEN'
```

priya (prod-eng): hold on hotpatch until we confirm full rollback PR passes quick safety checks. If continuous-batching disable keeps stable, schedule hotpatch during a low-traffic minute.

deploy-bot: deploy started: rollback-pr-4128 -> canary on llm-prod-usw2-1 (3/12 nodes). CI: green.

jonas (sre): watch the canary for increased evictions or any regression in short-request latency. Canary window 3m.

(4m later) deploy-bot: canary passed. rolling to remaining nodes (9/12)

arpit (eng-runtime): rollback fully applied at 1865055138. Scheduler weights restored to pre-PR values.

incident-bot: ACTION: post-mitigation check start. Recommended checks: page_fault_rate, evictions/sec, p95 token latency, paging IO. Runbook: https://redwood.internal/runbooks/kv-cache.

maria (oncall): running post-check script: ```
redwood-metrics query --range=10m "sum:kvcache.entries{pool=llm-prod-usw2-1} by (pool)"
```
Result: plateaued and slowly decreasing. p95 tokens ~550ms now. Paging io back to baseline.

elaine (cs): DataWare: "errors almost gone, thanks. We'll keep an eye on a few long jobs." They requested timeline of root cause and ETA for permanent fix.

priya (prod-eng): root cause summary for CS: scheduler weight change increased packing of short requests onto same instances; long streaming requests retained KV caches longer causing eviction thrash and paging; continuous-batching exacerbated retention. Permanent fix: refine fairness algorithm + add packing caps + improve KV cache soft-eviction heuristics. Target: hotfix in 48h, follow-up across other pools in 1 week.

jonas (sre): creating incident page and severity note. Severity: Sev2 (partial customer impact). Adding postmortem template and assigning owners: arpit (scheduler), priya (cache heuristics), maria (monitoring/playbook updates).

maria (oncall): Handoff note for night oncall (tonight 22:00 PDT): if p95 token latency >1s or paging_io > baseline*2, escalate to oncall and paging-sre. I'll leave detailed runbook steps in the incident doc.

incident-bot: Handoff created: incident-1865054321 assigned to maria (oncall), night-handoff at 1865055805.

maria (oncall): final: mitigation successful, customer impact reduced, rollback + continuous-batching disable applied. Leaving follow-ups for tomorrow: 1) tuning fairness algorithm, 2) KV soft-eviction policy, 3) add scheduler canary to detect packing regressions. Marking thread for postmortem. :white_check_mark:
~~~~

**Contains the answer:** no

**Note:** 

## 7. qst_0100 / dsid_f94ea8fc81c0429a83c9948ccb36f718

**Question:** What change was applied to reduce the latency spike caused by a KV cache and continuous batching regression on the us-west-2 inference production cluster?

**Gold answer:** They hotpatched the affected model routes to disable continuous batching and tightened batching limits (e.g., lowering max_batch_tokens from 4096 to 2048 and batch_timeout_ms from 15 to 5), which quickly reduced queue depth and brought p95 latency back down.

**Facts:**
- A hotpatch was applied to the affected model routes on the us-west-2 inference production cluster.
- The hotpatch disabled continuous batching on the affected model routes.
- The hotpatch tightened batching limits, including lowering max_batch_tokens from 4096 to 2048.
- The hotpatch tightened batching limits, including lowering batch_timeout_ms from 15 to 5.

**Expected documents:**
- incidents

**Document:**

~~~~
incidents

incident-bot: [ALERT] Paging oncall: unusual KV cache growth and continuous-batching throughput drop in us-west-2. Observed pack-shed and short-request starvation. Incident link: https://redwood/inci/1719876543
oncall_sre_amy: Acked. -amy. Pulling metrics now.
alice_eng: I see a big spike in kv_mem_resident and a simultaneous drop in short-request throughput (p50 p95 increasing). Graphs: https://dash/kv/cache/growth
bob_infra: Logs show a surge of prefetch jobs and repeated cache-ejects. Possibly prefetch loop bug from yesterday's rollout.
oncall_sre_amy: Paging @kiran_englead and @pm_james for impact assessment. Repeating: customers seeing higher tail latencies and increased 429s for short chats.
kiran_englead: I'm in. Can we throttle prefetch and reduce pack size? Suggest disable prefetch flag and set max_batch_tokens=256 for affected pools.
alice_eng: Agreed. Quick mitigation: set prefetch_enabled=false on pool kv-usw2-prod and lower max_batch_tokens.
observability-bot: metric alert: kv_cache_rss > 80% for 6m; batch_queue_delay p99 > 800ms for short requests.
oncall_sre_amy: Running emergency change: 
```
kubectl -n inference set env deployment/batch-scheduler PRELOAD_PREFETCH=false --context=prod-usw2
kubectl -n inference set env deployment/batch-scheduler MAX_BATCH_TOKENS=256 --context=prod-usw2
```
Executing now.
alice_eng: Also rolling back commit 9a7f3e2 from yesterday that introduced aggressive prefetch heuristics.
bob_infra: Rolling back via canary then full. kubectl rollout undo deployment/prefetcher --to-revision=12
oncall_sre_amy: Changes applied. Monitoring... please watch p50/p95 for short requests and kv eviction rate.
observability-bot: post-change: kv_cache_rss down 12% within 2m; batch_queue_delay p99 improved to ~220ms.
pm_james: Customer impact: 3 enterprise customers reported noticeable latency increases (tickets #3245, #3246, #3250). We're telling them mitigation in progress.
kiran_englead: Create postmortem placeholder and assign owners. I'll own code rollback. Amy, please collect timeline and escalation notes for SRE handoff.
oncall_sre_amy: Timeline notes added to incident doc: https://redwood/incidents/1719876543/doc
alice_eng: Running loadgen on canary to validate throughput under mixed long/short workload. Quick config tweak: enable fairness heuristic backoff to 0.5 for 5m.
bob_infra: Deployed fairness backoff. Command:
```
redwoodctl config set scheduler.fairness.backoff 0.5 --pool kv-usw2-prod
```
observability-bot: After fairness backoff p99 short-latency returned to baseline ~95ms, long tail persists slightly for heavy batches.
oncall_sre_amy: Ok team — we'll keep this incident open for 1hr to verify stability. If no regression, plan a controlled rollback of prefetch heuristics to stable branch and add additional tests.
pm_james: Communicated to customers: "We identified and mitigated an internal cache prefetch surge that increased tail latency. We're monitoring and will follow up with a root cause timeline." :thumbsup: 
kiran_englead: Next actions: add unit tests for prefetch loop, rate-limit prefetch jobs, add per-tenant KV prefetch cap. I can get PR out within today.
oncall_sre_amy: Handoff to evening on-call @oncall_sre_ben at 1719878200. Ben, please watch the metrics and be ready to re-enable prefetch if needed with config guardrails.
oncall_sre_amy: Handing over. Summary: surge caused cache blowup -> continuous-batching starvation for short requests -> mitigated by disabling prefetch, reducing max_batch_tokens, enabling fairness backoff. Customer impact limited to elevated latencies and a few 429s; tickets opened.
oncall_sre_amy: Closing shout: :white_check_mark: mitigation deployed, monitoring stable. Will file full incident after stabilization.
oncall_sre_ben: Acked. Taking over. -ben
~~~~

**Contains the answer:** no

**Note:** 

## 8. qst_0277 / dsid_9b02f194b0014c948be51a938c984753

**Question:** For the mid sized software company building outbound sales chat reps that trigger actions in email, calendar, and a CRM, what latency targets did they set for live token streaming and for the full message to action acknowledgement flow during their planned short evaluation?

**Gold answer:** They targeted live streaming token latency of p50 under 150 ms (with <200 ms mentioned as an earlier requirement), and an end-to-end user message → tool call → action acknowledgement latency of p95 under 800 ms during the planned 2-week evaluation.

**Facts:**
- They targeted live streaming token latency with p50 under 150 ms.
- They had mentioned an earlier live streaming token latency requirement of under 200 ms.
- They targeted end-to-end user message to tool call to action acknowledgement latency with p95 under 800 ms.
- These latency targets were set during a planned 2-week evaluation.

**Expected documents:**
- EchoHarbor Sales Automation

**Document:**

~~~~
OutboundPilot Labs

use_case_summary:
Sales/SDR outbound chat agents that require low-latency streaming and tool calling to CRM/email/calendar. Primary goal: keep agent UX 'live' while performing idempotent tool actions; start on Hosted API POC, evaluate Dedicated for cost & predictable throughput.

notes:
CRM notes and call snippets:
- Company: mid-market outbound sales enablement SaaS. Heavy realtime chat/agent UX for SDRs (web + mobile).
- Pain: current agent feels sluggish; loss in replies when tokenization slow. Need streaming first-token <200-300ms for good UX.
- Use-case specifics: automated outbound SDR agent that drafts sequences, suggests next step, and can execute CRM/email/calendar actions via tool-calls (create contact, log activity, send calendar invite).
- Concurrency: peak ~120 active agents, typical burst 250 RPS for short prompt workloads.
- Cost posture: moderate — want to start on hosted to move quickly, but likely Dedicated within 6-9 months if latency/cost SLOs met.
- Security: Okta SSO (SAML) mandatory, audit logging, optional KMS, need Canadian data residency for a subset of PII.
- Quote from Head of Product: "If streaming and tool-calls are snappy, we'll roll out to 3k users; otherwise it's useless."
- SE notes: function-calling must be idempotent, retries handled transparently; prefer structured JSON outputs for downstream workers.
- Proposed POC metrics: 95p first-byte <300ms, end-to-end tool call roundtrip <500ms, error rate <1% during burst.
- Pricing: asked for hosted consumption estimate and committed Dedicated band pricing.
- Legal: DPA requested; procurement timeline tied to Q2 budget.
- Action items: Redwood to provide SAML test credentials, latency profiling script, and a small Dedicated pricing worksheet for their finance team.
- Good fit signals: care about production SLAs, telemetry, rollout controls (canary), and preferring vendor that offers both hosted and Dedicated options.


technical_requirements:
streaming (first-token <300ms desired), function/tool calling with structured outputs, webhooks for CRM, SAML SSO (Okta), audit logs, optional KMS, regional residency (Canada for PII), concurrency ~120 active agents, burst handling to 250 RPS.

pricing_discussion:
Requested hosted consumption estimate for 2-week POC and 12-month ARR scenarios. Asked for Dedicated baseline pricing for 2 GPU nodes, autoscale policy, and overage rates. Finance to review week of 2026-03-15.

next_step:
Run 2-week streaming + tool-calling POC on hosted; Redwood to provide SAML test env and pricing for Dedicated

blockers:
Okta SSO test pending
Canadian data residency confirmation
budget approval Q2
rate-limit behavior on parallel tool calls

open_questions:
Can Redwood guarantee 95p streaming latency under client's burst profile?
Exact cost delta between hosted burst and Dedicated reserved capacity?
How will Redwood surface per-tool call cost & tracing?

timeline:
2025-11-05 - MQL inbound via webinar signup; AE outreach
2025-11-12 - Discovery call (Maya) — product & scale needs; want outbound SDR agent
2026-01-15 - Technical deep-dive with SE (Carlos) — demo of streaming, tool-calls, CRM webhooks
2026-02-18 - Hosted API demo (streaming + function calling) — Fireflies call_2026-02-18-FFX829
2026-03-01 - POC kickoff: 2-week hosted POC to validate latency & tool-calling flow
2026-03-03 - Security questionnaire submitted; initial SOC2 docs shared
2026-03-08 - Latency smoke tests performed by OutboundPilot; 95p token time target discussion
~~~~

**Contains the answer:** no

**Note:** 

## 9. qst_0084 / dsid_ad805a6b0b7e4ffc8bc94fb223a7b72b

**Question:** What is the target reduction in product manager first-touch triage time for high-touch enterprise requests when using the intake checklist and minimum implementation slate?

**Gold answer:** The target is to cut PM first-touch triage/consolidation time from about 5 hours (historically 4-8 hours) down to 90 minutes or less per high-touch request (<= 1.5 hours).

**Facts:**
- The target reduction is to cut PM first-touch triage or consolidation time from about 5 hours per high-touch request to 90 minutes or less (1.5 hours or less).

**Expected documents:**
- Intake Lens + Minimum Implementation Slate for High-touch Enterprise Requests

**Document:**

~~~~
Sales/CS intake sieve and deployability checklist for enterprise asks

description:
Create a lightweight, repeatable intake 'sieve' and deployability checklist used by Sales and Customer Success to aggregate enterprise feature asks and produce an initial scoping readout for PM/Eng review.

background:
Sales and CS frequently submit enterprise asks with varying levels of detail. PMs spend significant time clarifying basics (impact, compliance, infra needs) before scoping. We need a fast, standardized first-pass that balances econ, technical complexity, and regulatory signals so that high-value asks surface quickly and low-viability asks are deprioritized without heavy PM/Eng investment.

goals:
Enable Sales/CS to deliver a 10-minute initial scoping brief per request
Surface top 20% enterprise asks by expected ARR impact within one week
Reduce PM clarification cycle time from median 3 days to <24 hours for triage decisions
Provide a deployability score (1-5) combining infra, privacy, and implementation effort

acceptance_criteria:
Checklist and intake form used in at least two pilot accounts in the next cycle
PM triage can make a go/no-go decision for 80% of items using checklist output alone
Artifacts from intake include: short problem statement, expected ARR band, deployability score, top 3 risks, and recommended next step
Checklist items map to Engineering/Privacy/Security signals for automatic routing

proposed_workflow:
Sales/CS files intake via a short form (CRM or shared Airtable). The form populates an automated brief that includes economic bands, customer risk flags, required data residency or compliance, and a deployability matrix (dependencies, infra change estimate, SDK/API surface needed). PM reviews within 24 hours and either: 1) Fast-track to discovery (high-impact, high-deployability), 2) Schedule technical feasibility spike (high-impact, medium-deployability), or 3) Defer/close with rationale (low-impact or high-risk).

sieve_rules_summary:
Weighted scoring: ARR proxy (40%), deployability (30%), strategic alignment (15%), customer concentration/account priority (10%), compliance overhead (penalty up to 25%). Items with composite score >= 70 -> discovery candidate; 45-69 -> feasibility spike; <45 -> require additional info or deprioritize.

deployability_checklist:
Points to evaluate: (a) Does this require model changes vs config? (b) Sensitive data ingress or residency? (c) Real-time latency SLOs or batch processing? (d) Console/entitlement changes for customers? (e) Required runtime features (KV cache, custom batching, quantization profile)? (f) Estimated engineering weeks (S, M, L) and ops cadence (one-off, weekly, constant).

initial_analysis_examples:
Example A: Customer requests lower-latency chat with custom session pinning — ARR band medium, deployability score 4 (config + routing changes), recommend discovery
Example B: Customer asks for on-prem model variants with HSM integration — ARR band high, deployability score 2 (requires Private deployment + KMS work), recommend scheduled feasibility + legal review
Example C: Feature parity for a niche embedding dimension — ARR band low, deployability score 5 (minor config), recommend backlog grooming

tasks:
Draft short form template for Sales/CS (one page) and embed in our CRM - owner: Solutions Engineering
Build scoring spreadsheet and deployability rubric - owner: PM
Add automatic routing rules (privacy/security flags) to the intake pipeline - owner: Platform Eng
Pilot intake on three high-touch accounts for two weeks and collect feedback - owner: CS
Update PMT triage checklist with final scoring thresholds - owner: PM

comments:
2026-02-11: Miguel - Initial draft of rubric reviewed with Solutions Eng. Need to tighten compliance penalty logic.
2026-02-18: Lina Park (CS) - Pilot willing accounts: Acme Health, FinScale. We'll provide 6 asks across both accounts next week.
2026-02-25: PM sync - agreed to add an explicit checkbox for 'requires Private deployment' to force legal/infra routing.
2026-03-01: Miguel - Updated deployability matrix to include SDK surface estimate and console entitlement changes. Ready for pilot rollout.
~~~~

**Contains the answer:** no

**Note:** 

## 10. qst_0303 / dsid_fba18b892c77426b9d68a0a74e4bfb56

**Question:** Which teams are required to sign off on the dedicated capacity intake rubric, and what two follow-up dependencies were noted for the next steps work?

**Gold answer:** The rubric requires sign-off from Solutions, Sales, Runtime Eng, Capacity Ops, and Security. The two follow-up dependencies noted were ENG-23145 (autoscaler safety checks) and PM-904321 (Console intake form redesign).

**Facts:**
- The dedicated capacity intake rubric requires sign-off from Solutions, Sales, Runtime Eng, Capacity Ops, and Security.
- A follow-up dependency for next steps work was ENG-23145 for autoscaler safety checks.
- A follow-up dependency for next steps work was PM-904321 for Console intake form redesign.

**Expected documents:**
- Dedicated capacity intake heuristic and stakeholder synthesis

**Document:**

~~~~
Dedicated capacity demand triage — SLA tiering, GPU classing & scaling runbook

description:
Runbook for evaluating enterprise dedicated capacity requests from intake to commitment. Covers demand signal collection, prioritization rubric, SLA tier definitions, mapping reserved throughput to GPU classes, scalable autoscaling templates, fallback and rollback policy, and handoffs for sales/solutions engineering. Designed to standardize decisions and shorten intake-to-commit timelines for Dedicated and Private deployments.

intake_checklist:
Customer basic info: org name, contact, legal entity, region(s)
Workload profile: average qps, peak qps, average tokens per request, percent streaming vs non-streaming
Model and variant: exact model family + pinned version, expected sequence length distribution
SLA targets: p95 latency target, throughput (requests/sec or tokens/sec), availability SLO
Data posture: will data stay in VPC/on-prem? encryption/KMS needs?
Security & compliance: required certifications (SOC2, HIPAA, FedRAMP), network isolation needs
Budget / commitment horizon: monthly commit, annual, burst allowances
Failure tolerance: acceptable degradation modes, fallback models, customer opt-in for graceful degradation

prioritization_rubric:
1) Safety & compliance constraints (regulatory customers with strict isolation) — highest priority
2) Revenue signal: signed or committed ARR / renewal likelihood within quarter
3) Product fit & strategic alignment: new vertical or anchor customer enabling partnerships
4) Technical risk & runway: expected engineering effort (integration, custom networking, audits)
5) Operational complexity: multi-region, burst patterns, special hardware requirements
6) Migration friction: how many existing API changes or model variations required

sla_tiers:
Tier C (Bulk): 99.5% availability, best-effort latency — reserved throughput per pool, no guaranteed p95; suitable for non-customer-facing batch workloads
Tier B (Business): 99.9% availability, p95 latency guardrails (e.g., < 500ms for short-generation workloads) — moderate reservation and pre-warmed capacity
Tier A (Enterprise): 99.95% availability, strict p95 latency targets (e.g., <= 250ms for interactive paths), dedicated node pools, cross-region failover and on-call support
Each tier includes burst policy definitions: burst multiplier (x1.5 for B, x2 for A) and max burst window (30s–5min). Bursts are allowed only when pool headroom exists and are chargeable as overage or consumed from committed burst credits.

gpu_mapping:
Small (entry reserved): T4 / A10 — low cost, good for non-streaming short-context RAG or embeddings where throughput is modest
Medium (balanced): A30 / RTX5000-class — preferred for mixed workloads (moderate seq lengths, moderate concurrency)
Large (high throughput): A100 40/80GB, H100 — recommended for large seq length generation, high token-per-second needs, or models requiring >30k KV cache
Notes: prefer more medium-class nodes vs single large node for better isolation and parallelism; GPU selection also depends on quantization support and model kernel availability per runtime release

scaling_policy_templates:
Steady reserved: maintain N pre-warmed nodes to meet guaranteed reserved throughput. Autoscale only for replacement during failure with manual review for horizontal scale-up.
Demand-aware autoscale (recommended for Tier B): baseline reserved nodes for commit; automatic upscale when sustained >70% CPU/GPU utilization for 60s, downscale after 10m of <30% utilization. Cooldown windows enforced to avoid oscillation.
Aggressive burst autoscale (Tier A burst mode): allow short-lived vertical bursting using pre-allocated burst credit and ephemeral nodes spun from a burst pool. Ephemeral nodes are capped and expire after burst window. All burst instantiation must pass security and KMS policy checks.
Canary rollout policy for capacity changes: apply to 5% of customer traffic in a secondary region for 30 minutes, monitor latency/error budget metrics, roll forward or rollback based on thresholds.

tradeoffs_and_notes:
Tradeoff: commit to larger reserved GPUs -> fewer nodes but higher single-node isolation risk vs smaller GPUs -> better failover and packing efficiency
Tradeoff: aggressive autoscaling reduces cost but increases chance of cold starts impacting p95; mitigate with pre-warm heuristics and short-lived caching layers
Note: KV cache sizing must be estimated from expected sequence length distribution and user concurrency. Underprovisioned KV cache leaks directly into latency regressions for stateful chat workloads.
Note: network egress and cross-region routing add non-trivial latency for private deployments; explicitly model egress in capacity calculations.

decisions:
Adopt SLA tier definitions (C/B/A) above as default for enterprise intake — approved 2026-03-12 by PM & Infra leads
Default GPU mapping will prioritize A30-class for new medium-sized commitments unless customer requests H100/A100 explicitly — provisional decision pending cost analysis
Require an onboarding checklist sign-off from Solutions Engineering and Security before any Tier A commit is finalized

open_questions:
What is the canonical formula to convert customer "requests/sec + avg tokens" into reserved GPU counts for quantized vs fp16 models? (Action: Research to produce conversion table)
Should we offer a "warm standby" cross-region replica as part of Tier A or as a paid add-on? Need legal & billing input.
Policy: how many bursts and total burst-credit per month should be included per commit tier? Recommended: discuss with finance.

linked_artifacts:
Confluence PRD: https://confluence.redwood.ai/display/DED/Enterprise+Dedicated+Intake+PRD
Design spec (console UI for intake): https://drive.google.com/drive/folders/1aB_Example-Design-Spec
Capacity calculator prototype: https://github.com/redwood-inference/tools/tree/main/capacity-calc
Related GH PR (intake form + backend validations): https://github.com/redwood-inference/platform/pull/4821
SLO dashboard (internal): https://dashboards.redwood.ai/d/dedicated/slo-overview

activity_log:
2026-03-05 — Created runbook initial draft (Asha). Included intake checklist and preliminary SLA tiers.
2026-03-09 — Infra review: added GPU mapping guidance and concerns about KV cache sizing (review by Martin Gomez).
2026-03-12 — PM sync: SLA tiers approved for internal rollout; assigned Solutions Eng sign-off requirement (meeting notes linked).
2026-03-14 — Security review input: clarified KMS checks for ephemeral burst nodes and added sign-off gate (comment by Priya Iyer).

next_steps:
Finalize capacity conversion table and embed into intake form (owner: Platform Tools, due 2026-03-22)
Work with Finance to define default burst-credit allowances per tier (owner: Revenue Ops, due 2026-03-28)
Implement console intake UI changes with required fields and gating checks (owner: Console PM & Design, kickoff 2026-03-16)
Pilot with two existing enterprise customers for Tier B and Tier A — collect telemetry and refine cold-start mitigations (owner: Solutions Eng, start 2026-04-01)

acceptance_criteria:
Intake form captures mandatory fields from the checklist and rejects incomplete submissions
Automation calculates recommended GPU class and minimum reserved nodes based on conversion table
SLA tiering and burst policies are documented in the public admin runbook and accepted by Infra, Security, and Sales Ops
Pilot customers for Tier B/A successfully onboarded with SLO monitoring and post-mortem playbook in place
~~~~

**Contains the answer:** no

**Note:** 

## 11. qst_0051 / dsid_ce4d20c869004dc7bc498a34b657fc79

**Question:** In the cost-aware model routing proposal, what telemetry fields were suggested to emit so the team can analyze routing decisions and tradeoffs between spend and quality?

**Gold answer:** Jess suggested emitting the following telemetry fields: route_decision, estimated_token_cost, chosen_variant, quality_score, fallback_trigger, and token_counts.

**Facts:**
- The proposal suggested emitting a telemetry field named route_decision.
- The proposal suggested emitting a telemetry field named estimated_token_cost.
- The proposal suggested emitting a telemetry field named chosen_variant.
- The proposal suggested emitting a telemetry field named quality_score.
- The proposal suggested emitting a telemetry field named fallback_trigger.
- The proposal suggested emitting a telemetry field named token_counts.

**Expected documents:**
- eng-platform

**Document:**

~~~~
eng-platform

morgan: Quick proposal — cost-aware routing MVP. Route requests by customer tier+region, prefer `cheap-quant` variants for low tiers and only escalate to `base` when latency SLO or hallucination checks fail. We need per-request token-cost limits, per-route telemetry, and a simple Console toggle for customers to opt into cheaper variants.

alex: +1. Two clarifying q's: 1) how do we measure 'cheaper' at request time (tokens * model_unit_cost?), 2) rollback/escape hatch if quality drops.

morgan: For measurement: yes, estimate cost = input_tokens*ingest_unit + predicted_output_tokens*gen_unit (use 95th pctl). We'll emit estimated_token_cost and actual_token_cost metrics. For rollback: default is immediate fallback to pinned model for that customer if error rate or manual rollback triggered.

jamie: From Console UX: show an estimated per-response cost next to the route selector and a single toggle: "Prefer cost-optimized variants (may degrade quality)". Hover tooltip links to evaluation examples and recent regressions. Keep it opt-in for now.

ana: @ana (product) here — we need canary controls: percentage rollout + automatic quality gate based on eval set. Also expose a dashboard that maps cost savings vs regression rate.

ana: Also: legal/reg teams will want an audit trail of variant swaps by customer. Add event logs with model_variant, timestamp, trigger.

kevin: Implementation sketch for routing policy (runtime config):

```json
{"policy_name":"tiered_variant_fallback","rules":[{"match":{"tier":"low","region":"eu-?"},"prefer":"cheap-quant","fallbacks":["base-quant","base"],"cost_limit_per_request_cents":20,"latency_slo_ms":250}],"global_defaults":{"estimate_output_tokens_pct":0.6}}
```

Note: cost_limit_per_request_cents is a hard cap — runtime will reject or route to a cheaper stub if exceeded. We need kernel to expose estimated_output_tokens quickly.

tara: Telemetry/metrics we should create: `routing.variant.selected`, `routing.variant.fallback_reason`, `request.token_est_cost_cents`, `request.token_actual_cost_cents`, `request.quality_signal` (enum). Dashboard panels: cost delta by tier, fallback rate, avg latency by variant. I'll sketch a dashboard.

alex: About quotas: we should make quota enforcement aware of variant. Suggested model: per-customer token quota consumed is actual_token_usage * variant_cost_multiplier so we can keep user-facing quotas intuitive (e.g., tokens left). Alternatively expose both raw_tokens_remaining and cost_budget_remaining. Which do we prefer?

morgan: Lean toward exposing both. For billing accuracy we bill on actual_token_cost_cents. For UX, show "estimated tokens left" and "budget left". Also need server-side enforcement: if budget_left < 0, block or degrade.

ana: Rollouts UX: when enabling cost-optimized variant for a customer, offer a 7-day canary with automatic revert if quality_signals exceed threshold. Default quality_signals: rouge/semantic-check fail rate > 2% or user-reported spam > 0.5%.

kevin: Runtime note: cheap-quant variants currently have ~15% higher latency on long outputs due to decoding inefficiencies; add a heuristic to prefer base for requests where prompt_size > 2k tokens or expected_output > 1k.

morgan: Good call. Add rule: if expected_output_tokens > 1024 then prefer lower-latency base.

alex: Quick config tweak I suggest adding: `prefer_cost_variants_until` with a timestamp to allow automated revert. Example small change to the snippet: 

```json
{"rules":[{"match":{"tier":"low"},"prefer":"cheap-quant","prefer_until":"2025-05-01T00:00:00Z"}]}
```

morgan: Also adding a small server-side circuit breaker: if fallback_rate to base across customers > 10% sustained for 15m, auto-pause cheap-quant route globally and notify #incidents.

sre-bot: alert: routing-circuit-breaker triggered test at 1782103600 (simulated).

alex: For telemetry cardinality: tag metrics by tier, region, route_id, variant, and customer_id (hashed). Avoid per-request prompt hashes.

tara: I'll prototype dashboard panels and a tiny Console mock for the toggle + per-route estimated costs. Need copy for the tooltip and a short FAQ blurb.

morgan: Action items: 1) kevin — wire runtime hooks for estimated_output_tokens + cost estimation API (ETA 3 days). 2) tara — dashboard + Console mock (ETA 2 days). 3) ana — product copy + canary thresholds (ETA 2 days). 4) alex — quota design doc for dual token/budget enforcement (ETA 3 days). We'll sync tomorrow.

kevin: ack, starting on hooks.

alex: ack. Adding doc now.

tara: ack. Will post mock gif in this thread when ready. :eyes:

morgan: If anyone has objections to the `cost_limit_per_request_cents` hard cap approach speak now; otherwise we'll iterate on the param name and units.

ana: No objections from product — prefer cents for precision.

deploy-bot: canary deploy for routing-config-service v0.12.3 completed at 1782103750 — all checks passed.

morgan: Great. Thanks all. We'll keep the initial rollout internal to sandbox customers for 2 weeks before exposing to paid tenants.

jamie: tiny UX note: add a "why did I see the cheap variant" link on responses that opens a modal showing decision tree (tier -> region -> latency check -> cost_cap). That helps CS.

morgan: Good idea. Add to UI items.

alex: One last thing: add a weekly aggregated report (cost saved, regressions) to enterprise customers that opt-in.

morgan: Perfect. Posting these notes to the eng-doc after the meeting.

-- end of thread --
~~~~

**Contains the answer:** part

**Note:** 

## 12. qst_0433 / dsid_312f8b8dfba74be98c892d2cebe9f068

**Question:** What is Redwood Inference's end-to-end process for rotating secrets and credentials used by production services (including emergency rotation)?

**Gold answer:** For planned rotation, the owning service team identifies the secret (Vault path) and **all consumers** via the Credential Dependencies inventory, confirms tier/cadence and access, then rotates using a repeatable pattern: preferably **dual-valid overlap** (generate new credential → write as a new Vault version without deleting old → deploy/update consumers to read latest and, if applicable, accept old+new → monitor auth/health for ≥30 minutes (≥60 for Tier 0) → disable/deprecate the old credential at the issuer → remove the old Vault version after the overlap window, default 7 days) or, if overlap isn't possible, a **cutover** (scheduled change window → change issuer-side credential → immediately update Vault → restart/redeploy all consumers → validate/rollback if needed). After any rotation, they complete the verification checklist (ensure all rollouts/reloads completed, monitor auth/dependency metrics, run critical canaries, confirm audit logs and that any break-glass access is revoked) and record the event in a change record.

For **emergency rotation** (suspected compromise/exposure/anomalies), an incident is opened and "emergency secret rotation" is declared (secret names/paths only), break-glass may be used via the approved workflow for **time-limited (60 min)** Tier 0/1 rotate access with full audit logging; the IC/Security/SRE prioritize and rotate **Tier 0 then Tier 1**, selecting dual-valid where possible or cutover otherwise, updating issuer + Vault and restarting/redeploying all consumers, pausing to reassess if impact worsens, recording exact timestamps, then revoking break-glass immediately and documenting rotated secrets/services plus any follow-up rotations (derived/cached tokens) in the incident timeline and post-incident summary for Security review.

**Facts:**
- For planned rotation, the owning service team identifies the secret (Vault path) and all consumers via the Credential Dependencies inventory.
- For planned rotation, the owning service team confirms tier and cadence and access before rotating.
- Preferred planned rotation method is dual-valid overlap: generate a new credential, write it as a new Vault version without deleting the old, deploy/update consumers to read the latest and if applicable accept both old and new, monitor authentication and service health for at least 30 minutes (at least 60 minutes for Tier 0), then disable or deprecate the old credential at the issuer, and remove the old Vault version after the overlap window (default 7 days).
- If overlap is not possible, planned rotation uses a cutover: schedule a change window, change the credential at the issuer, immediately update Vault, restart or redeploy all consumers, and validate with rollback if needed.
- After any rotation, the team completes a verification checklist that includes ensuring all rollouts/reloads completed, monitoring auth/dependency metrics, running critical canaries, confirming audit logs, and revoking any break-glass access.
- After any rotation, the rotation event is recorded in a change record.
- For emergency rotation (suspected compromise, exposure, or anomalies), an incident is opened and emergency secret rotation is declared using secret names/paths only.
- During emergency rotation, break-glass access may be used via the approved workflow for time-limited (60 minute) Tier 0/1 rotate access with full audit logging.
- During emergency rotation, IC/Security/SRE prioritize rotating Tier 0 then Tier 1.
- During emergency rotation, they use dual-valid overlap where possible or cutover otherwise, update the issuer and Vault, and restart/redeploy all consumers.
- During emergency rotation, they pause to reassess if impact worsens and record exact timestamps.
- After emergency rotation, break-glass access is revoked immediately and the rotated secrets/services and any follow-up rotations (derived/cached tokens) are documented in the incident timeline and post-incident summary for Security review.

**Expected documents:**
- Secret management standard (production)
- Break-glass and emergency access (production)
- Production secret rotation runbook
- Control plane credential dependencies (inventory)
- Emergency secret rotation during an incident
- Post-rotation verification checklist (production credentials)

**Document:**

~~~~
Service identity rotation and compliance evidence playbook

Overview:
This playbook defines the required process to rotate service identities (short- and long-lived credentials, certificates, and workload identities) across Redwood Inference environments, and the canonical evidence artifacts to produce for audits and compliance reviews. It aligns RBAC, audit logging, data residency constraints, and incident response hooks so that rotations are observable, repeatable, and defensible in regulatory reviews.

Scope:
- Applies to service accounts, VM/service mesh identities, signed certificates, machine user API keys, and third-party service principals used by Redwood-managed or customer-facing services.
- Environments: hosted API control plane, Dedicated deployment orchestration, and Private (VPC / on-prem) bundles.
- Excludes ephemeral short-lived tokens issued by external providers when those providers retain exclusive custody of rotation metadata (see "Exceptions" section).

Goals:
1. Ensure all critical service identities are rotated with auditable evidence on a defined cadence or upon triggering events (compromise, role change, key expiry).
2. Maintain RBAC attestations and least-privilege mappings during rotation windows (no privilege widening).
3. Correlate rotation activity with immutable audit records and artifact bundles for compliance reviews.
4. Provide a fast rollback and incident response path if a rotation causes service disruption.

Ownership and escalation:
- Primary owner: Security - Identity & Access team (owner_team: security).
- Operational lead for executions: Platform SRE (oncall rotation).
- Evidence custodian: Compliance Engineering (maintains evidence index and retention policy).
- Escalation: Severity routing uses standard incident channels; Security TL -> Head of SRE -> CTO.

Definitions:
- Service identity: any non-human principal (API key, certificate, role) used to authenticate service-to-service.
- Rotation event: planned (calendar), forced (compromise/expiry), or rolling (staged across fleets).
- Evidence bundle: compressed artifacts + manifest that demonstrate the who/what/when/how of a rotation.

Prerequisites and controls:
- All service identities must be registered in the Identity Inventory (system: identities.redwood.internal).
- Each identity entry must include owner, environment(s), current credential type, authority (KMS/HSM/IDP), and RBAC bindings.
- Rotation automation (where available) must integrate with the Audit Logging pipeline to emit structured rotation records with the following fields: principal_id, action=rotate, old_credential_hash, new_credential_reference (opaque), executed_by, execution_id, start_ts, end_ts, status.

High-level rotation procedure (canonical):
1) Plan and schedule
   - Confirm identity entry and dependent services.
   - Determine rotation mode: atomic (single-step), staged (canary -> bulk), or rolling (per-region).
   - Identify blackout windows and recovery runbooks.

2) Announce and snapshot
   - Notify stakeholders and create a rotation ticket in the change system (ticket id included in evidence manifest).
   - Snapshot current RBAC bindings and issue a snapshot artifact: RBAC-snapshot-<identity>-<ts>.json (JSON produced by `rbac-export` tool).

3) Execute rotation
   - Prefer automated orchestration via rotator service or IDP connector. Manual steps allowed only with approval and must be recorded.
   - For KMS-backed keys: perform generate-new-key -> update-references -> swap -> retire-old-key pattern.
   - Emit structured audit events at each step (start/step-complete/success/failure) to the immutable audit pipeline.

4) Post-rotation validation
   - Run dependency health checks and call smoke tests.
   - Validate that RBAC bindings did not implicitly broaden permissions (run `rbac-diff` and include diff output in evidence).

5) Evidence assembly and storage
   - Build an evidence bundle (see Evidence artifacts below).
   - Upload bundle to Evidence Store with an immutable identifier and retention policy applied.

6) Close ticket and annotate: reason, mitigation, observed SLO impact, and roll-forward/rollback decisions.

Forcing rotations (incident-driven):
- If a compromise is suspected (credential leakage, suspicious access from identity), rotate immediately using the emergency flow:
  1) Revoke active credentials (if revocation supported).
  2) Generate replacement credentials in an isolated environment.
  3) Route new credential references via alternate control plane paths to reduce blast radius.
  4) Capture live forensic snapshots (audit stream with live iteration id) and escalate to incident response.

Evidence artifacts (required for every rotation):
- Manifest (JSON string): rotation-manifest-<execution_id>.json containing: execution_id, identity_id, owner, rotation_mode, start_ts, end_ts, status, ticket_id, list_of_artifacts (paths).
- RBAC snapshot: RBAC-snapshot-<identity>-<ts>.json (output of rbac-export).
- RBAC diff: rbac-diff-<identity>-<execution_id>.txt (human readable).
- Audit export: audit-rotation-events-<execution_id>.ndjson (structured events from audit pipeline covering all steps).
- Key metadata: key-metadata-<identity>-<execution_id>.yaml (authority, key-id, rotation-policy).
- Smoke test report: smoke-<identity>-<execution_id>.md (test results, timestamps, endpoints exercised).
- Evidence manifest checksum: evidence-manifest-<execution_id>.sha256
- Preservation note: storage path URI and retention label.

Minimum evidence retention and classification table (summary):
- Evidence type: retention period | classification
- Manifest + RBAC snapshot: 7 years | restricted
- Audit export (rotation events): 10 years or aligned to log retention for environment | restricted
- Key metadata: 7 years | restricted
- Smoke test reports: 2 years | internal
- Ticket and approvals: 7 years | restricted

(If local regulations require longer retention for specific customers/regions, apply the longer period. Refer to Data Residency constraints section.)

Audit logging and observability tie-ins:
- Rotation automation must emit events to the immutable audit topic with `category=identity_rotation` and produce an execution_id that is used as the correlation id across logs, traces, and evidence artifacts.
- SRE and Security dashboards must show active rotations, failures, and median duration.
- Alerts: rotation-failure-rate > 2% in a 1 hour window for a given service group triggers P1 paging to SRE & Security.

Data residency and multi-region considerations:
- Evidence bundles for identities that operate on customer data subject to residency limits must be stored in region-specific Evidence Store partitions.
- Metadata that must remain local: cleartext credential values (never persisted), key material, and any forensic snapshots containing user data. Use redaction flags in evidence manifest.

Secure SDLC integration and gating:
- New service identities created during code changes must be associated with a PR and include an initial rotation policy (TTL, automatic rotation enabled/disabled).
- CI job `identity-lint` must verify the identity is registered and that credentials are not hard-coded. Failure blocks merge.

Incident response integration:
- If a rotation is performed as part of an incident, the rotation evidence bundle must be attached to the incident record and a snapshot copied to the forensic workspace.
- Preserve an in-flight copy of the audit stream for the execution_id until forensic triage completes; do not expire these copies until incident closure.

Risk exceptions and temporary overrides:
- Temporary extensions of credential TTL or disabling of rotation automation require a documented exception request: exception-id, reason, compensating controls, approver, expiry. Evidence of approval must be included in the bundle.
- Maximum exception duration: 30 days. Longer exceptions require Security Council signoff.

Operational runbooks (quick steps):
- Automated rotation (recommended): `curl -X POST https://rotator.internal/v1/rotate -d '{"identity_id":"svc-foo","mode":"staged"}' -H 'Authorization: Bearer <svc-token>'`
- Export RBAC snapshot: `rbac-export --principal svc-foo --out RBAC-snapshot-svc-foo-20260201.json`
- Produce audit slice: `audit-query --filter 'execution_id=<id>' --out audit-rotation-events-<id>.ndjson`

Checklist for evidence review (security/compliance):
- [ ] Manifest present and checksum validated
- [ ] RBAC snapshot + diff included and reviewed for privilege widening
- [ ] Audit rotation events present and contiguous for the execution_id
- [ ] Key metadata shows proper authority and expected rotation policy
- [ ] Smoke tests passed and SLO impact documented
- [ ] Ticket/approvals attached and retention label set per region

Appendices:
A) Example manifest (JSON):
{
  "execution_id": "rot-2026-0001",
  "identity_id": "svc-data-ingest",
  "owner": "platform-sre",
  "rotation_mode": "staged",
  "start_ts": "2026-02-02T16:00:00Z",
  "end_ts": "2026-02-02T16:08:21Z",
  "status": "success",
  "ticket_id": "CHG-12345",
  "artifacts": [
    "s3://evidence/evid-rot-2026-0001/manifest.json",
    "s3://evidence/evid-rot-2026-0001/rbac-snapshot.json"
  ]
}

B) Evidence naming conventions:
- Use a consistent prefix: evid-<rotation-ts>-<execution_id>
- Put all artifacts for an execution under a single root path and record that path in the manifest.

C) FAQs and common pitfalls:
- Q: Can we store old key material in Evidence Store?
  A: No. Key material must never be stored unencrypted in an evidence store. Store key metadata and references only; actual secret material must remain within KMS/HSM and be redacted in evidence artifacts.

- Q: What if a rotation causes failures in Private customer on-prem deployments?
  A: Follow the Private deployment rollback playbook (see related_pages). Coordinate with Customer Success and the customer contact; retain all evidence.

D) Related artifacts and templates (links):
- RBAC export tool README: /confluence/eng-infra/ci-cd-and-build/rbac-export-readme
- Evidence Store retention policy: /confluence/security-and-compliance/data-residency-and-retention/evidence-retention-and-emergency-access-playbook-2025
- Incident forensic workspace guide: /confluence/security-and-compliance/incident-response-security/forensic-log-preservation-and-legal-hold-playbook-2025

Revision history:
- 2026-01-15: created by Priya Narang (initial draft).
- 2026-02-03: updated to add evidence naming conventions and emergency flow.

Contact: identity-compliance@redwood.internal
~~~~

**Contains the answer:** part

**Note:** 

## 13. qst_0458 / dsid_9c7f8d6d2f2b4f0d9c2d3f6a1b8e4a21

**Question:** How often should facilities water common-area snake plants and ZZ plants in the office?

**Gold answer:** Facilities should water common-area snake plants every 4-6 weeks and ZZ plants every 4-6 weeks.

**Facts:**
- Facilities should water common-area snake plants every 4 to 6 weeks
- Facilities should water common-area ZZ plants every 4 to 6 weeks

**Expected documents:**
- Office plant care and decor guidelines

**Document:**

~~~~
Office Plant Care Guidelines (Desk Jungle) — 2027

Overview

This page documents lightweight, community-driven guidelines for caring for office plants and maintaining a pleasant desk-plant ecosystem. It is intended to keep shared spaces tidy, reduce plant mortality, prevent pests, and provide clear escalation paths for issues.

These guidelines are informal, but some portions (noted below) are mandatory due to building rules, safety guidance, and vendor contracts.

Scope
- Applies to all plants in shared spaces (kitchen, conference rooms, lounges, phone booths, reception) and to potted plants kept at individual desks when they interact with shared facilities (water stations, plant shelves).
- Excludes customer office gardens and third-party contracted plant maintenance outside our leased floors.

Principles
1. Low-effort, resilient plants preferred: choose hardier species for communal areas (e.g., pothos, snake plant, ZZ plant).
2. Shared responsibility: Workplace Experience (Facilities) owns ordering and pest escalation; community volunteers support light weekly checks.
3. Non-judgmental culture: if a plant is wilting, flag it; no shaming.
4. Safety and building compliance: no aerosol pesticides or unauthorized chemical treatments in the office (mandatory).

Roles & Responsibilities
- Workplace Experience / Facilities (Workplace Lead): owns budget, vendor coordination, pest escalation, plant rotations, and supplies reorders.
- Desk Jungle Stewards (rotating volunteers): 1–2 people per floor who perform light weekly checks in shared-planter zones and update the Plant Log.
- Individual Employees: responsible for personal desk plants (follow Desk Jungle Guidelines below).

Weekly Care Schedule (recommended)
1. Monday: Steward inspects shared planters, notes soil moisture, removes dead leaves, and checks for fungus gnats/mites.
2. Wednesday: Spot-watering only if needed (no routine misting; see policy note below).
3. Friday: Tidy loose soil, confirm pots have trays, and record any issues in the Plant Log.

Policy note (2026 building update): Routine misting is no longer recommended in shared areas because it can trigger humidity-sensitive HVAC sensors and increase slip risk near hard floors. If a specific plant requires humidity support, Facilities will place it in an appropriate location or use vendor-approved methods.

Desk Jungle Guidelines (personal plants)
- Pot size: keep desk plants to 4–6 inch pots. Plants larger than 6 inches should be moved to a designated plant shelf or floor planter area (coordinate with a Steward).
- Drainage & trays (mandatory): pots must have drainage and must sit on a waterproof tray/saucer. No exceptions near laptops/monitors.
- Watering:
  - Prefer using the kitchen sink or designated watering station.
  - Do not water directly over carpeted areas.
  - If watering at your desk, carry the plant to/from the sink and let it drain before returning.
- Soil/repotting (mandatory): no repotting or loose-soil handling at desks. Repotting must be done at the designated potting area (if available) or offsite.
- Lighting: if a plant requires bright light, place near windows; avoid blocking walkways and emergency egress.
- Allergies/scent: avoid strongly fragrant flowering plants in open-plan seating. If a neighbor reports an allergy concern, relocate the plant without debate.
- Pets: if you work near office dogs, avoid placing known pet-toxic plants at floor level (e.g., some lilies). When in doubt, place the plant on a stable shelf.

Shared Planters & Conference Rooms
- Labeling: all shared planter pots should have either (a) a small waterproof label with plant name and last-watering date, or (b) a Facilities-provided QR label that links to the Plant Log entry.
- Rotation cadence: Facilities will rotate plants approximately every 8–12 weeks to refresh displays and reduce heat/sun stress. (Previously quarterly; updated based on vendor guidance.)
- Conference room rule (mandatory): no watering in conference rooms. If a plant needs water, move it to the watering station.

Supplies & Ordering
- Facilities maintains a basic kit: peat-free potting mix (for Facilities/vendor use), pruning shears, low-dose fertilizer, sticky gnat traps, trays/saucers, labels/QR tags, and disposable gloves.
- To request supplies or help:
  - Submit a request via Workplace Requests (Jira Service Management): see /confluence/facilities/workplace-requests
  - Non-urgent: add a note in the Plant Log so Stewards can batch requests.
- Emergency replacement (pests, flooding/leaks): contact Workplace Experience via the Workplace Requests “Urgent” category.

Pests & Health Issues
- Immediate action:
  1) Isolate the affected plant away from other plants (at least 10 feet when possible).
  2) Take photos (tops of leaves, undersides, soil surface).
  3) Update the Plant Log with time/date, location, and your name.
- Quarantine window (updated): keep suspected plants isolated for 14 days (previously 7–10). Most recurring office outbreaks we see require a longer observation period.
- Treatment (mandatory): do not use aerosol sprays, essential oil mixes, or “home remedies” in the office. Facilities will coordinate vendor-approved treatments and ensure compliance with building rules (see approved chemicals page).
- Escalation: if pests persist beyond 7 days or spread to multiple planters, Facilities will engage the plant vendor or building management.
- Disposal: do not compost onsite. Facilities will dispose of contaminated soil/plant material per building guidance.

Event Use & Decorations
- Temporary decorations (e.g., pot toppers, small plaques) are allowed but must be removed within 24 hours after the event (updated from 48 hours to keep shared spaces tidy).
- No open flames, glitter/confetti, or food-based decorations in shared planters.

Conflict Resolution
- If a plant in a shared zone is being mistreated or over-cared for (e.g., overwatering), leave a polite note in the Plant Log describing the issue and what you observed.
- If unresolved after one week, escalate to Workplace Experience, who will mediate and (if needed) relocate the plant.

FAQ
- Q: Can I rehome my unhealthy desk plant into a shared planter?
  A: No. Rehoming must be approved by a Steward after a quick assessment to avoid introducing pests/disease.
- Q: Who pays for a replacement plant I broke?
  A: Personal desk plants are the owner’s responsibility. Accidental damage to shared planters should be reported; replacement may be covered by Facilities depending on circumstances.
- Q: Can I bring in cut flowers?
  A: Yes, in personal areas. Please dispose of wilted flowers promptly and avoid strong scents in open-plan seating.

Appendix: Quick reference table

Plant Type | Best Location | Water Frequency | Notes
Pothos | Low light zones, shelves | Every 10–14 days | Very tolerant of neglect
Snake Plant | Very low light desks/shelves | Every 3–6 weeks | Avoid overwatering
ZZ Plant | Low to medium light | Every 2–4 weeks | Drought tolerant
Rubber Plant | Bright indirect light | Every 7–10 days | Trim to control size
Spider Plant | Medium light shelves | Every 7–14 days | Easy; can drop plantlets

Contacts
- Workplace Experience (Facilities): Jordan Patel (jordan.patel@example.redwood.com)
- Desk Jungle Coordinator: rotating volunteer list maintained in the Plant Log

Version history
- 2024-05-20: Created by Maya Chen (people-ops)
- 2025-11-03: Updated watering cadence and quarantine instructions (Ethan Brooks)
- 2027-02-12: Policy refresh: pot size limit, no misting guidance, quarantine extended to 14 days, ordering moved to Workplace Requests (Maya Chen; reviewed by Lina Gomez, Jordan Patel)

Related artifacts and links
- Plant Log (Airtable): /apps/airtable/plant-log
- Facilities supplies page: /confluence/facilities/plant-supplies-ordering
- Workplace Requests (JSM): /confluence/facilities/workplace-requests

~~~~

**Contains the answer:** conflict

**Note:** 

## 14. qst_0050 / dsid_f1a3e4d11e274a22b0d5e646ad0ba9f8

**Question:** What is the proposed HTTP header scheme for attributing API traffic to quickstart templates, including how the header value is formatted and the opt-in header?

**Gold answer:** The proposal is to tag template-originated API traffic with an optional header `X-Redwood-Template`, whose value is formatted as `<template_name>@<template_version>;<language>` (e.g., `rag-agent@1.1.0;python`). An additional opt-in header `X-Redwood-Template-Opt-In` is set to `true` or `false`.

**Facts:**
- API traffic originating from quickstart templates is tagged with an optional HTTP header named X-Redwood-Template.
- The X-Redwood-Template header value is formatted as <template_name>@<template_version>;<language> (for example, rag-agent@1.1.0;python).
- An additional opt-in header named X-Redwood-Template-Opt-In is included and is set to true or false.

**Expected documents:**
- Quickstarts Adoption KPIs (Hosted API) — draft sheet

**Document:**

~~~~
Add optional telemetry tags/headers for template adoption metrics

description:
## Context
Product (PM-912) needs a reliable way to identify template-originated traffic for adoption KPIs (activation funnel, time-to-first-success, support deflection). Today, requests generated by the quickstarts are indistinguishable from hand-rolled integrations once users copy/paste code.

We want a convention that:
- Is **opt-in** (some users run behind strict corporate proxies / header allowlists)
- Is **privacy-safe** (no user identifiers, no workspace/customer IDs, no prompt content)
- Has **low-cardinality** values to avoid metrics blowups
- Works across **Python + TypeScript templates** and local dev/prod deployments
- Is visible in logs/traces for support debugging, but doesn’t require custom instrumentation

## What this PR does
Adds an optional telemetry tagging convention used by quickstart templates when calling the Redwood API:
- **Header:** `X-Redwood-Template` (string)
- **Value format:** `<template_id>@<template_version>`
  - Example: `rag-agent-python@0.3.0`
  - `template_id` is a short, static identifier for the template (no user input)
  - `template_version` is the template release version embedded at scaffold time

Also adds an optional trace/log attribute so support can correlate issues when users paste logs:
- **OTel attribute (client span):** `redwood.template` = same value as above

### Opt-in behavior
Telemetry tagging is **disabled by default**. Templates only attach `X-Redwood-Template` when `REDWOOD_TEMPLATE_TELEMETRY=1` (or `true`).

Rationale: we’ve seen corporate proxies reject unknown headers, and we don’t want templates to fail “mysteriously” on first run for users in locked-down environments.

### Redaction / privacy
- The header value is constructed exclusively from **template code constants** and the embedded template version.
- No environment variables (except the boolean enable flag) are included.
- No hostnames, org IDs, user IDs, or prompt/tool payloads are included.

## Implementation details
- Introduces a small shared helper in `packages/common/telemetry_tag.ts` and `packages/common/telemetry_tag.py` (mirrored structure across languages) that:
  - Parses `REDWOOD_TEMPLATE_TELEMETRY`
  - Produces the tag string
  - Applies it to Redwood client request options
- Stamps template version in the scaffolded app via `template.manifest.json` (already present from CLI init) and uses it as the version component.
- Updates both Python and TypeScript RAG+agent templates to plumb the tag into the Redwood client initialization.

## Example (TypeScript)
If enabled:
- Env: `REDWOOD_TEMPLATE_TELEMETRY=1`
- Outbound request includes: `X-Redwood-Template: rag-agent-ts@0.3.0`

## Example (Python)
If enabled:
- Env: `REDWOOD_TEMPLATE_TELEMETRY=true`
- Outbound request includes: `X-Redwood-Template: rag-agent-python@0.3.0`

## Tests
- Unit tests for env parsing (accepts `1/0`, `true/false`, case-insensitive)
- Unit tests for formatting and allowed characters
- Smoke test ensures requests succeed with tagging enabled/disabled (no behavioral change on API responses)

## Notes / follow-ups
- Gateway needs to allowlist the header for hosted users. That change is tracked separately in the main `redwood` monorepo.
- If we see continued proxy issues, we can add an alternate mechanism (query param) but prefer header to avoid accidental propagation into logs at intermediaries.

## Checklist
- [x] Opt-in default off
- [x] Low-cardinality tag values
- [x] No user-controlled tag content
- [x] Documented in template README + troubleshooting
- [x] Tests added


review_conversation:
Logan Wright (Analytics): Can we ensure the tag is strictly low-cardinality and not user-editable? We don’t want customers setting arbitrary values and blowing up dimensions downstream.
Monica Patel (author): Yep. The value is built from a hard-coded `TEMPLATE_ID` plus a version from the scaffold manifest. The only env var is a boolean enable flag. Added a test to ensure we never read a user-provided tag value.
Nikhil Sharma (PM): We need to measure time-to-first-success. Do we also need an event? Or is tagging enough?
Monica Patel (author): For v1 we’re doing tagging so Console can segment usage/activation metrics without introducing a new event pipeline in templates. PM-912 outlines which KPIs we can derive from tagged traffic. If we later need funnel step events, we can add them via Console SDK; keeping this scoped to request tagging for launch.
Allison Grant (Observability): Please avoid adding the tag as a span attribute on every span; only set it on the Redwood client span. Also confirm it’s not propagated into high-cardinality logs by default.
Monica Patel (author): Updated to set `redwood.template` only on the Redwood client span, not nested tool spans. For logs, we only add it to the structured request log line when debug logging is enabled (and still constant + version).
Marcus Lin (Security): Any chance this header could leak sensitive tenant info? Also ensure the README is explicit that it’s opt-in and what data is sent.
Monica Patel (author): Confirmed no tenant info. Updated README section “Telemetry tagging (optional)” to explicitly state what is and isn’t included, and that it’s disabled by default.
Brian Murphy (API/Gateway): Header name looks fine, but note that some gateways strip unknown X-* headers unless allowlisted. Make sure templates don’t fail if it’s removed and that the feature is strictly additive.
Monica Patel (author): Agree. Tagging is additive only; if stripped, requests still succeed. Also default-off to reduce the chance of first-run issues behind strict proxies.
Allison Grant (Observability): Minor naming nit: prefer `X-Redwood-Template` over `X-Template` so it’s unambiguous across vendors.
Monica Patel (author): Applied. Renamed everywhere + updated docs/tests.
Nikhil Sharma (PM): LGTM once docs mention how this shows up in Console filtering.
Monica Patel (author): Added a short note that Console filtering will land after the gateway allowlist + Console UI work (separate PRs).
Allison Grant (Observability): Approved.
Marcus Lin (Security): Approved.
Logan Wright (Analytics): Approved.
Brian Murphy (API/Gateway): Approved.

release_notes:
Templates can now (optionally) tag outbound Redwood API requests with a stable, privacy-safe identifier so Console/Analytics can measure template adoption and time-to-first-success. Telemetry is opt-in and defaults to off.
~~~~

**Contains the answer:** conflict

**Note:** 

## 15. qst_0208 / dsid_1a4563b5332f41a499464ea69f92c9b0

**Question:** For the Fortune 500 oriented customer evaluating a dedicated inference setup for an agent assist contact center, what burst traffic level and duration did they ask the vendor to guarantee beyond their steady state request rate?

**Gold answer:** They asked for guaranteed burst capacity up to 1,800 requests/sec (3× their 600 req/sec baseline) for 60-second burst windows.

**Facts:**
- The customer asked the vendor to guarantee burst capacity up to 1,800 requests per second beyond their steady state rate.
- The customer asked for this burst capacity to be guaranteed for 60-second burst windows.

**Expected documents:**
- Ironclad Support Reserve

**Document:**

~~~~
Cerulean Support Networks

notes:
Summary: Cerulean is a B2B contact center operator (outsourced support across retail + fintech customers). They need a Dedicated deployment to guarantee 24/7 capacity for agent-assist and automatic ticket summarization. Primary driver is reliability during spikes (seasonal retail peaks + fintech month-ends) and strict data residency for EU/US customers.

Key requirements / quotes: 
- "We cannot have agent context timeouts when volume jumps — must have reserved throughput and predictable fallbacks." — Head of Support Ops (R. Delgado)
- 2000 concurrent active agents at peak, target p95 latency <120-200ms for streaming suggestions, sustained throughput budgeted ~40k-70k inference requests/minute (mix of short prompts + long wrap-up generations).
- Need isolated capacity (VPC) with explicit burst policy: baseline reserved QPS with ability to burst 2-3x for 30-60 min windows.
- Use cases: real-time agent suggestions (inline in Zendesk), end-of-interaction ticket summarization (concise, 3-line TL;DR + suggested tags), tool-calling to trigger ticket escalations / CRM field updates, automated quick-replies for chat channels.
- Integration: Zendesk + Salesforce connectors required; plan to swap to SFDC-case routing for enterprise customers.
- Metrics for acceptance: p95 latency under 200ms for agent-assist, fallback rate <1%, summarization F1 against human references >0.82, cost per 1k requests within agreed threshold.
- Security/compliance: SSO/SAML (Okta), SOC2 type II, audit logging with 12-month retention, KMS-managed keys, fine-grained retention controls per customer region. Legal insists on subprocessor list and right-to-audit clause.
- Observability needs: token-level cost breakdown, per-route latency dashboards, root-cause traces for spike incidents. Must integrate with their SRE PagerDuty rota.

POC notes and findings: 
- Pilot exposed two issues: 1) short KV cache TTL causing repeated context tokenization; recommended caching config reduced token cost by 22% during pilot. 2) morning shift spike (09:00–10:00 PST) produced throttling on shared pool — motivates Dedicated reserved capacity.
- SE recommendation: Dedicated pool with autoscale disabled for baseline + scheduled burst windows; pre-warm KV caches and enable prefix caching for common templates.

Commercial / timeline: 
- Procurement aiming to sign for Q2 2025 (forecast 2025-03).
- Estimated ARR ask for proposal: $250k–$750k depending on burst SLA and on-prem connector.

Stubs / links: Fireflies ff_20241211_2b7c9d (pilot kickoff), drive deck link above, thread th_1f8a2b3c4d_20241215 (security thread).

Short internal ask: prioritize SOC2 evidence + subprocessor list to unblock legal; schedule network window with Cerulean infra for VPC peering test (target week of 2025-02-19).

recent_activities:
2024-11-20 - Intro call w/ Maya (AE) + Jordan (SE) — overview of Redwood Dedicated; Cerulean outlined 24/7 SLA needs
2024-12-05 - POC kickoff: 2-week pilot for agent-assist on Zendesk integration (pilot uses 10% of volume)
2024-12-18 - Security deep-dive with security team; Cerulean requested SOC2 report + KMS options
2025-01-15 - Pilot review: latency p95 ~180ms, token cost 22% lower with KV caching; ops noted intermittent spike failures during morning shift
2025-01-28 - Design session w/ networking: require VPC peering + dedicated subnet for isolated capacity
2025-02-05 - Commercial review: proposed reserved throughput tiers and burst policy; finance requested ARR banding

next_step:
Finalize SOW and sign Dedicated contract; legal to sign off on subprocessor and data residency clauses

blockers:
legal_subprocessor_list
budget_commitment_for_q3_reserved_capacity
network_team_VPC_peering_window
on_prem_integration_latency_tests

procurement_notes:
Prefers 12-month reserved commitment with quarterly true-ups. Wants an explicit SLA for p95 and defined cost for burst usage. Legal: add right-to-audit + data residency appendix.

technical_requirements_summary:
Dedicated VPC deployment, reserved GPU-backed pools sized for 2000 concurrent agents, KV/prefix caching prewarm, streaming suggestions API with p95 <200ms target, tool-calling webhook reliability >=99.9%, integration adapters for Zendesk + Salesforce, KMS for key management, audit logs exported to customer SIEM.

risk_assessment:
Medium-high: high revenue impact if unavailable during peaks. Main risks are network peering delays, legal subprocessor objections, and achieving strict p95 at scale under mixed prompt lengths.

win_criteria:
Signed SOW for Dedicated + 30-day runbook and on-call handover; pilot metrics meet latency and fallback thresholds; legal sign-off on subprocessor list.
~~~~

**Contains the answer:** no

**Note:** 

## 16. qst_0148 / dsid_4f9930f0d2044e15a6a61d6ca01f312e

**Question:** In the recent SDK update that added typed streaming errors and a reconnecting iterator API across Python, TypeScript, and Go, what package versions were released for each SDK?

**Gold answer:** The update released SDK versions Python 1.8.0, TypeScript 2.3.0, and Go v0.9.1.

**Facts:**
- The SDK update released Python SDK version 1.8.0.
- The SDK update released TypeScript SDK version 2.3.0.
- The SDK update released Go SDK version v0.9.1.

**Expected documents:**
- typed errors + ergonomic iterable reconnect API across SDKs

**Document:**

~~~~
Cross-SDK credential conduit and pullstream ergonomics alignment (py/ts/go) + version bumps

description:
Context and motivation: Customers reported subtle mismatches between SDKs when recovering long-lived streaming sessions after auth refreshes and when applying retry windows. That caused duplicated reconnect logic in application code and intermittent token-exchange races during prefilling/heartbeat flows. This PR implements a lightweight cross-SDK credential conduit and a small set of ergonomic pullstream helpers to make authentication transitions (rotate, prefetch, drain) observable and consistent between Python, TypeScript, and Go SDKs. Summary of work: - Introduced a credential_conduit / CredentialConduit abstraction (language idiomatic wrappers) that centralizes token lookup, priming, and optional lease semantics. - Added PauseablePullstream / PauseableAsyncIterator / PullStream.Pause helpers so consumers can checkpoint/prime/cooldown without ad-hoc buffering. - Standardized retry profile defaults used by streaming reconnects (latency-aware backoff with small hedging window). - Harmonized telemetry labels emitted from auth/stream transitions so backend traces can aggregate cross-language. - Minor public surface tweaks for ergonomics: clearer javadocs/docstrings on session pinning, added transient_error sentinel for typed errors. - Version bumps: python-sdk -> 1.12.0, typescript-sdk -> 2.7.0, go-sdk -> 1.9.0. Compatibility notes: This change is additive. Existing auth flows continue to work. Consumers who used internal/undocumented token hooks should migrate to the conduit API for improved correctness; migration notes included in CHANGELOGs. Test plan and verification: Unit tests added for credential conduit priming and pause/resume semantics in all three SDKs. Integration tests exercised streaming reconnects against the local mock server with token rotation scenarios. We also ran a limited canary of the TS SDK in staging (5% traffic) for 48 hours and observed zero increase in reconnects; latency tail improved slightly for long-duration sessions. Checklist: - [x] design doc linked (ENG-9123) - [x] unit tests for py/ts/go - [x] integration tests with mock server - [x] docs/CHANGELOG updates - [x] release notes drafted - [x] package publish scripts validated Rollout: Merged to main. SDK packages will be published as part of the coordinated release job: py v1.12.0, ts v2.7.0, go v1.9.0. Followups: - expose an opt-in telemetry flag to increase conduit diagnostics (ENG-9270) - document patterns for graceful session handoff in Redwood Console examples.

review_thread:
Priya Singh (2026-02-17): Can we keep existing token-provider API shape for compatibility? Suggest conduit as a thin adapter. Evan: agreed, conduit internally wraps the existing provider, preserved backwards compat with adapter shims.
Diego Ramos (2026-02-19): TL;DR on perf overhead? Please add microbench for streaming hotpath. Evan: added a microbench in sdk/typescript/tests/bench/pullstream_bench.ts and results are in PR description; no measurable overhead in steady-state.
Marta Kowalski (2026-02-23): Nit: rename "pause" to "suspend"? Consistency with other APIs? Evan: kept "pause" to align with async iterator semantics in TS/py; added comment in docs to highlight choice.
Priya Singh (2026-02-27): CI flaked on go fmt, please run gofmt and rebase. Evan: fixed formatting, added CI green run.
Diego Ramos (2026-03-01): Approve after test fixes. Marta Kowalski: Approved.

release_notes:
Aligned credential lifecycle and streaming ergonomics across Python, TypeScript, and Go SDKs. Introduced credential conduit abstraction, pauseable pullstream helpers, documented backoff defaults; bumped SDK versions (py:1.12.0, ts:2.7.0, go:1.9.0).
~~~~

**Contains the answer:** no

**Note:** 

## 17. qst_0006 / dsid_92cd5838a5434ce1b7b79926879b14d6

**Question:** In the draft spec about extending a routing policy engine for automated regional failover, what is the proposed priority order for evaluating different failure signals when deciding whether to shift traffic or fail over?

**Gold answer:** The draft proposes this canonical v1 signal priority order: (1) authoritative Reachability DOWN → FAILOVER (unless no healthy fallback), (2) fast/severe 5xx error burn → FAILOVER or PARTIAL_SHIFT depending on blast radius and capacity, (3) tail latency burn → PARTIAL_SHIFT first, escalating to FAILOVER if corroborated and sustained, (4) capacity exhaustion/hard gate → HOLD plus load shed (avoid shifting into constrained regions), and (5) control plane degradation → HOLD to avoid rapid flips/oscillation.

**Facts:**
- The draft spec proposes a canonical v1 priority order for evaluating failure signals when deciding whether to shift traffic or fail over.
- Highest priority is authoritative Reachability DOWN, which triggers FAILOVER unless there is no healthy fallback.
- Second priority is fast or severe 5xx error burn, which triggers FAILOVER or PARTIAL_SHIFT depending on blast radius and capacity.
- Third priority is tail latency burn, which triggers PARTIAL_SHIFT first and escalates to FAILOVER if corroborated and sustained.
- Fourth priority is capacity exhaustion or a hard gate, which triggers HOLD plus load shed to avoid shifting traffic into constrained regions.
- Fifth priority is control plane degradation, which triggers HOLD to avoid rapid flips or oscillation.

**Expected documents:**
- Draft Spec: Policy Engine Extensions for Regional Failover Automation

**Document:**

~~~~
Define failover trigger signal hierarchy (priority, dampening, acceptance tests)

body:
Background / problem
Today, region failover triggers are a mix of ad-hoc alerts and partially automated routing policies. We’ve had (a) false positives (staging + a couple prod near-misses), (b) slow detection for real regional impairment, and (c) inconsistent behavior between Hosted API and Dedicated routes.

This issue finalizes the trigger signal hierarchy, dampening/hold-down timers, and the acceptance tests that prove we can:
- detect real region impairment quickly,
- avoid failover on local/service-specific issues,
- avoid oscillation (flapping) under noisy signals,
- provide deterministic, auditable reasons for a decision.

Scope
- Define signal priority order + tie-breaks
- Define required corroboration rules (when a single signal is authoritative vs when we require 2+)
- Define dampening windows, hold-down timers, and minimum-stability criteria
- Define acceptance tests (unit + integration + staging drill) and sign-off checklist
- Align with dashboards/metrics labels to support on-call debugging

Non-goals
- Implement the region health service (ENG-2413)
- Implement burn alerts or metrics (ENG-2418)
- Rollback semantics (ADR-043 / ENG-2416) beyond what’s required to specify anti-flap constraints

Proposed signal hierarchy (final)
Priority is evaluated top-to-bottom. Higher priority signals can trigger failover even if lower-priority signals are “green,” subject to corroboration rules below.

1) Cross-region reachability (authoritative)
Definition: synthetic probes from at least 2 independent vantage points failing to establish TCP+TLS+HTTP/2 session to the region’s edge (or failing /healthz and a lightweight inference ping endpoint) within the probe timeout budget.
Trigger condition:
- Hard fail: >= 80% probe failure rate for 60s AND at least 2 distinct probe sources are failing (e.g., perf-canary + external vantage, or two independent PoPs).
- Soft fail: 40–80% probe failure rate for 120s requires corroboration from either 5xx burn OR elevated connect timeouts at gateway.
Why: reachability loss is the clearest “region cannot serve” indicator and is less subject to load-dependent distortions.

2) 5xx error burn (high-confidence)
Definition: SLO-style burn-rate computed on region-scoped request success for “served by region X” (not global DNS outcomes).
Trigger condition:
- Page-level: 14x burn over 5m OR 6x burn over 30m, with a minimum request volume floor (to avoid low-traffic skew): >= 200 req/min aggregated across Hosted API + Dedicated control-plane eligible endpoints.
Corroboration:
- For automatic regional failover, require either (a) reachability soft fail OR (b) tail latency burn (p99) OR (c) elevated gateway upstream reset/timeout ratio.
Notes:
- We explicitly exclude model-specific 5xx spikes (single model version) unless also seen in a region-aggregated “any model” view.

3) Tail latency burn (medium-confidence)
Definition: p99 end-to-end latency SLO burn (region-scoped) and p99 gateway upstream latency.
Trigger condition:
- 10x burn over 10m OR 4x burn over 30m, with volume floor >= 200 req/min.
Corroboration:
- Must be accompanied by either 5xx burn OR capacity headroom breach (see #4) OR reachability soft fail.
Notes:
- Tail latency alone can be caused by single tenant behaviors (large prompts, retries) and is therefore not authoritative.

4) Capacity exhaustion / headroom breach (gating + supporting)
Definition: fleet headroom signal: “available tokens/sec at SLO latency” and/or “queue wait time” crossing thresholds, plus autoscaling saturation indicators.
Use:
- Capacity is NOT a standalone trigger to fail over the entire region.
- Capacity can (a) corroborate latency/5xx signals, and (b) gate failover execution to avoid cascading overload in the target region.
Thresholds:
- Source region headroom < 5% sustained for 5m counts as corroboration.
- Target region must have >= 20% headroom for the impacted tier before executing automated failover, otherwise we enter degrade mode (load shed) instead of full flip.

5) Provider status / manual operator signal (manual override)
Definition: cloud provider incident confirmed OR explicit operator command.
Use:
- Manual override can bypass corroboration rules but MUST record an audit “manual_override=true” and the operator handle.

Dampening + anti-flap timers (final)
- Evaluation interval: 10s decision loop.
- Signal ingest freshness: reject a signal stream if last_updated > 30s; mark as “stale.” Stale signals cannot be used as positive evidence; they can only prevent “all clear.”
- Trigger dampening:
  - Reachability hard fail: 60s sustained before eligible.
  - Reachability soft fail: 120s sustained + corroboration.
  - 5xx burn: 2 consecutive evaluation windows (>= 20s apart) meeting burn threshold.
  - Latency burn: 3 consecutive evaluation windows meeting burn threshold.
- Hold-down after failover action (per route/tier): 20 minutes minimum before considering rollback or re-failover, unless reachability hard fail indicates the target region is now unreachable.
- Cooldown for repeated flips: max 1 automated flip per route/tier per 60 minutes (ties to ENG-2416/ENG-2426 hardening).

Corroboration matrix (quick reference)
- Reachability hard fail: no corroboration required (authoritative).
- Reachability soft fail: requires one of {5xx burn, latency burn, elevated gateway connect timeouts}.
- 5xx burn: requires one of {reachability soft fail, latency burn, elevated upstream resets/timeouts}.
- Latency burn: requires one of {5xx burn, capacity headroom breach, reachability soft fail}.
- Capacity headroom breach alone: never triggers; only supports/gates.

Do-not-failover scenarios (guardrails)
- Model-scoped impairment only (single model version) without region-wide error/latency symptoms.
- Control-plane only degradation where serving dataplane is healthy (e.g., inability to update routing policies). In this case, prefer degrade mode + manual routing change path.
- Target region fails capacity gate (headroom < 20% for impacted tier) AND we cannot shed load safely; prefer partial failover by tenant tier or keep traffic local with strong load shedding.

Acceptance criteria
1) Deterministic evaluation
- Given the same ordered signal set and timestamps, policy engine produces identical decision output.
- For every decision, we emit a reason code and evidence bundle reference (signal names + thresholds met + time sustained).

2) Unit tests (policy engine)
- Table-driven tests covering:
  - authoritative reachability hard fail
  - soft reachability + corroboration path
  - 5xx burn without corroboration does NOT trigger
  - latency burn without corroboration does NOT trigger
  - stale signal handling
  - volume floor behavior
  - tie-break ordering (reachability > 5xx > latency > capacity)

3) Integration tests (staging)
- Replay recorded signal streams via simulate endpoint (ENG-2428) for:
  - true positive: injected reachability loss in us-east triggers failover within <= 120s
  - false positive: transient 5xx spike from a single model does NOT trigger region failover
  - noisy probes: intermittent probe failures do NOT trigger without sustained threshold

4) Operational acceptance (on-call)
- Dashboards show the exact signals used, with an annotation for “eligible to trigger” and “trigger fired.”
- An on-call can answer within 5 minutes:
  - Why did it trigger?
  - Which signals were corroborating?
  - Were any signals stale/missing?

5) Success metrics (for game day readiness)
- Time-to-detect eligible impairment: <= 2 minutes for reachability hard fail scenario.
- No automated failover actions during 7 days of staging burn-in when injecting random single-service failures (synthetic).

Implementation notes / handoff
- This ticket is the spec + acceptance tests definition. Implementation lands across:
  - policy engine deterministic priority (PR-19812)
  - perf canary probes (ENG-2417)
  - SLO/burn metrics + alerts (ENG-2418)
  - region health aggregator (ENG-2413)

Open questions resolved
- Q: Should capacity be a standalone trigger? A: No; only corroboration + gating.
- Q: Is reachability always authoritative? A: Yes for hard fail; soft fail requires corroboration to avoid probe noise.
- Q: How to handle missing streams? A: Missing/stale signals cannot be used to trigger; they prevent “all clear” and should degrade confidence.

Definition of done
- ADR-042 updated with the final hierarchy + timers + corroboration matrix.
- Acceptance tests written down (this ticket) and referenced by ENG-2415/ENG-2416/ENG-2421.
- Observability alignment call with Allison/Sergio completed (labels + dashboard panels needed).


comments:
2025-12-18 (Miles Thornton): Creating as P0 since it blocks dry-run validation. We need a single source of truth for signal priority + dampening. Please keep Hosted API + Dedicated aligned; any deviation needs explicit rationale + per-tier config.
2025-12-20 (Ravi Menon): Drafted initial priority list based on brainstorm doc. Biggest debate: should capacity exhaustion be allowed to trigger? My leaning is ‘no’ due to risk of cascading overload; use it as gating/corroboration only.
2025-12-23 (Allison Grant): +1 to keeping capacity as a gating signal only. We can’t trust fleet metrics to be clean during partial control-plane incidents. Also want explicit stale-signal behavior; during the last rehearsal, missing probe stream would have flipped us to ‘unknown’ and we need deterministic outcomes.
2026-01-03 (Miles Thornton): Pulled in reachability as authoritative (hard fail) with corroboration for soft fail; aligns with architecture thread. Please ensure volume floors are specified for burn rates to avoid low-traffic false triggers on Dedicated small tenants.
2026-01-08 (Sergio Costa): For dashboards: we need a “decision trace” panel that shows (1) raw signals, (2) eligibility timers, (3) corroboration satisfied, (4) action recommended/executed. Also please keep failover_reason labels bounded (no free-form strings).
2026-01-10 (Ravi Menon): Updated spec with explicit dampening windows + hold-down timers. Added do-not-failover scenarios (model-scoped issues). Next: finalize acceptance tests and get sign-off from SRE + routing.
2026-01-14 (Rafael Mendes): On-call acceptance: the top question will be “is this regional or just one service?” Please ensure the matrix requires corroboration for 5xx/latency and that reachability probes have at least two independent sources.
2026-01-16 (Miles Thornton): Marking ready for review. This should be consistent with ADR-042. Any changes after this point should go through ADR update + explicit re-approval (to avoid moving targets before game day).
2026-01-20 (Ravi Menon): Shipped final hierarchy/timers to ADR-042 and added acceptance test checklist references. Closing as Done; follow-ups tracked in ENG-2415 (dry run outputs evidence bundle) and ENG-2418 (burn alerts).
~~~~

**Contains the answer:** conflict

**Note:** 

## 18. qst_0303 / dsid_087f003425fe4df58da9e234ac1ecf9e

**Question:** Which teams are required to sign off on the dedicated capacity intake rubric, and what two follow-up dependencies were noted for the next steps work?

**Gold answer:** The rubric requires sign-off from Solutions, Sales, Runtime Eng, Capacity Ops, and Security. The two follow-up dependencies noted were ENG-23145 (autoscaler safety checks) and PM-904321 (Console intake form redesign).

**Facts:**
- The dedicated capacity intake rubric requires sign-off from Solutions, Sales, Runtime Eng, Capacity Ops, and Security.
- A follow-up dependency for next steps work was ENG-23145 for autoscaler safety checks.
- A follow-up dependency for next steps work was PM-904321 for Console intake form redesign.

**Expected documents:**
- Dedicated capacity intake heuristic and stakeholder synthesis

**Document:**

~~~~
Enterprise dedicated capacity triage: SLA tiers, GPU tiering, and scaling prioritization rubric

description:
Summary:
This ticket captures the intake and prioritization rubric for enterprise requests for Dedicated capacity (reserved throughput, SLA targets, GPU class guarantees, and scaling policies). The goal is to provide a repeatable triage flow that product teams and solutions engineers can use to: 1) classify incoming requests, 2) recommend an initial capacity/SLAs/GPU tier, and 3) surface contractual and engineering blockers early.

Context and motivation:
Many recent enterprise leads ask for varying combinations of: hard latency SLOs, reserved throughput guarantees, guaranteed GPU hardware classes (e.g., H100 vs A100 vs L4), and bespoke autoscaling behavior. Currently triage is ad hoc: SEs escalate to PMs and infra teams case-by-case, increasing lead time and negotiation risk. We need a lightweight rubric that balances customer requirements, runtime constraints, and Redwood’s capacity economics.

Proposed triage rubric (high level):
- Intake form fields to capture: expected QPS, peak concurrent tokens/sec, 95/99 latency targets, required GPU class, acceptable fallback model variants, burst tolerance (minutes of burst), billing commitment (monthly/annual), and regulatory constraints.
- SLA tier mapping:
  * Tier S (Critical): 95%ile latency <100ms for single-turn gen at 128 tokens; guaranteed reserved throughput (RTPU) with contractual uptime SLA 99.95%; required for financial/healthcare regulated workloads.
  * Tier A (High): 95%ile latency <250ms; RTPU preferred but burst credits allowed; uptime SLA 99.9%.
  * Tier B (Standard): best-effort latency targets, reserved throughput optional, burst-first scaling, uptime SLA 99.5%.
- GPU class decision tree:
  * If model requires >32k context / large matrix ops or customer requires top-tier latency and deterministic FP16 results => recommend H100.
  * If throughput-sensitive but cost-sensitive => A100 or mixed pool with quantized variants.
  * If cost-first or chatty low-latency workloads (embedding/semantic) => L4 or equivalent.
- Scaling policy primitives to expose to customers: minimum reserved nodes, burst credit pool, regional fallbacks, and pre-warm windows.

Trade-offs and rationale:
- Reserved throughput (RTPU) vs burst credits: reserved capacity reduces variance and simplifies SLO guarantees but increases unit costs. We should recommend RTPU for Tier S and A customers with clear billing commitments. Tier B customers should default to burst credits.
- GPU guarantees increase procurement friction and can lengthen onboarding; require legal/ops signoff for H100 guarantees. Where possible, provide hardware-family guarantees with allowed substitutions and enforced latency SLAs rather than strict SKU-level promises.
- Autoscaling: we prefer continuous batching with warm caches; autoscaling should target sustained throughput rather than instantaneous QPS spikes. Provide explicit pre-warm options for onboarding windows.

Decisions made so far:
- Implement a mandatory intake form (SE/PM) capturing throughput, latency SLOs, acceptable fallbacks, and commitment level.
- Define three SLA tiers (S/A/B) as above for triage and initial pricing.
- Map hardware families instead of SKUs in contracts and require a GPU guarantee addendum for explicit SKU promises.

Open questions / engineering inputs needed:
- How to quantify RTPU units into node counts for each GPU family given variable model footprints and KV cache behavior? (ENG to provide throughput-per-node profiles per model class).
- Feasibility of offering guaranteed low-latency SLOs during global regional incidents (fallback behavior).
- Should we include a formal burst-credit marketplace (metered bursts) or just a fixed minute allocation per month?

Attachments / links:
- Intake form draft: https://drive.google.com/drive/fake-intake-draft
- Initial PRD outline: https://docs.google.com/document/fake-prd-dedicated-triage
- Engineering throughput profiles ticket: ENG-4821 (link: https://linear.app/redwood/issue/ENG-4821)
- Prior customer request examples: https://drive.google.com/drive/fake-customer-requests

Acceptance criteria:
- Intake form published in Confluence and linkable from SE playbook.
- Prioritization rubric doc published with SLA tier definitions and hardware-family mapping.
- Engineering runbook produced that converts RTPU units into node counts for the three canonical GPU families for small/medium/large model classes.
- SEs can produce a first-pass proposal (capacity + SLA tier + estimated monthly cost) within 3 business days of intake.

Next steps and timeline:
- Week 0 (this ticket): finalize intake fields and SLA tier definitions (owner: PM).
- Week 1: ENG to deliver throughput-per-node guidance for model classes (owner: ENG).
- Week 2: Legal to draft GPU guarantee addendum template (owner: Legal).
- Week 3: Publish SE playbook + intake flow and run a dry-run with two existing opportunities.

Acceptance / signoff requested from: Head of Solutions Engineering, Lead Runtime Engineer, Legal counsel on hardware guarantees.

Notes on risk and mitigation:
- Risk: Over-promising SKU-level guarantees -> mitigation: require ops/legal approval and prefer family-level guarantees.
- Risk: Underestimating cost impact of reserved capacity -> mitigation: show cost delta scenarios in the SE proposal template and require customer commitment level.

This ticket will be the canonical source for triaging enterprise Dedicated requests until a more automated console flow (self-serve RTPU purchase) is available.

comments:
2025-02-11 - Priya Nair: Drafted intake fields and SLA tiers; flagged ENG-4821 for throughput profiles.
2025-02-13 - Ethan Cole: Added GPU-family mapping and recommended family-level guarantees rather than SKU-level. Requested legal review.
2025-02-17 - Maya Chen (Solutions Eng): Ran intake dry-run with Contoso lead; recommended adding a 'peak burst minutes' numeric slider to intake.
2025-02-20 - Alex R. (Runtime): ENG can deliver per-model throughput-to-node table for base models and quantized variants by 2025-02-28.
2025-02-22 - Legal (J. Morales): Drafted GPU guarantee addendum template; flagged billing language and force majeure for hardware availability.

acceptance_criteria:
Intake form published and used by SE in two dry-runs
Rubric doc with SLA tiers and hardware-family mapping published
ENG throughput-to-node table delivered for small/medium/large model classes
SE can produce capacity + cost + SLA proposal within 3 business days
~~~~

**Contains the answer:** conflict

**Note:** 

## 19. qst_0021 / dsid_c6eb5450194c48a8b799fdfaae740890

**Question:** What is the expected turnaround time for security to approve access to a high risk internal tool role in Redwood's tool access governance process?

**Gold answer:** For high-risk roles requiring security review, the expected security approval turnaround time is 3 business days.

**Facts:**
- For high-risk internal tool roles requiring security review in Redwood's tool access governance process, the expected security approval turnaround time is 3 business days.

**Expected documents:**
- Cross-role Tool Access Governance and Self-Service Handbook

**Document:**

~~~~
success-paths-and-access-blueprint-2024

Overview
--------
This playbook defines the operating model for role enablement, first‑year tooling access, and career stage expectations at Redwood. It harmonizes People Ops workflows, the internal toolchain, and engineering/product role ladders so new hires and movers get the right access, learning path, and milestones with minimal friction.

Purpose
-------
- Reduce friction and time-to-impact for new hires and internal role changes.
- Centralize ownership and SLAs for access requests and provisioning.
- Provide a transparent, stage-based career enablement blueprint that aligns onboarding tasks with measurable milestones.

Scope
-----
Applies to: all full-time employees, contractors with >3 months engagement, and interns on multi-month rotations. Covers: provisioning for company systems (SSO apps, cloud accounts, repositories, internal dashboards), mandatory training, role-specific tool access, and first-year staged milestones.

Principles
----------
1) Least Privilege by Default: roles receive minimal default access; additional access is granted via documented approval flows.
2) Time-to-Impact Targets: new hires should reach baseline productivity within 30 days and role-level competence within 120 days.
3) Self-Serve When Safe: automated badges and access requests are preferred for low-risk tools; manual approvals retained for sensitive systems (KMS, billing, production clusters).
4) Stage-aligned Learning: onboarding tasks map to defined career stages and measurable outputs.

Role & Career Stage Matrix (summary)
----------------------------------
Columns: Role Family | Typical Entry Level | 30d Baseline | 120d Competency | Access Tier
| Engineering | SWE-I | Local dev environment, repo read + CI debug | Can ship small bugfixes, own a low-risk service | Tier 2 (dev infra, staging)
| Product | PM-I | Product wiki, analytics dashboards | Run small scope features end-to-end | Tier 1 (product analytics)
| Infra/SRE | SRE-I | Monitoring dashboards, dev clusters | Triage incidents, own runbooks | Tier 3 (prod oncall with approvals)
Notes: Tier 1 = non-sensitive business tooling; Tier 2 = staging infra and feature flags; Tier 3 = production infrastructure, KMS, billing.

Onboarding & Access Checklist (first 30 days)
-------------------------------------------
1. Pre-Start (People Ops): create SSO account, set up device stipend and hardware order, assign buddy and manager. Target: 5 days before start.
2. Day 0–3: account activation, MFA enrollment, company policies acknowledgement, baseline security training (30 min).
3. Day 3–10: toolchain setup: local dev environment, repo access, CI read, Slack & calendar groups. Badge provisioning: Developer-Basic / Product-Basic / Analyst-Basic.
4. Day 10–30: sandbox tasks, first PR or product write-up, mentor check-ins weekly, request additional scoped access (databases, staging) via Access Request form.

Access Request Flow (owners and SLAs)
-----------------------------------
- Low-risk (Tier 1)
  - Owner: People Ops 
  - Process: Self-serve portal (Internal Access Hub) -> auto-approval if role mapping matches.
  - SLA: 8 business hours for provisioning.
- Medium-risk (Tier 2)
  - Owner: Team Lead (Engineering/Product) + Infra approver
  - Process: Submit request in Access Hub -> Slack notification to approvers -> manual approval -> provisioning job.
  - SLA: 2 business days.
- High-risk (Tier 3)
  - Owner: Security + Product/Infra Manager
  - Process: Access Hub -> security review -> logged justification + training completion -> ephemeral credential issuance where possible.
  - SLA: 3–5 business days depending on context.

Example: request production DB read access (Tier 3)
1. Submit Access Hub form with justification, linked ticket or runbook entry.
2. Attach manager approval (email or Slack thread).
3. Security reviews logs, requests brief architecture note from requestor.
4. If approved: ephemeral read-only credentials issued for 12 hours; long-term access requires quarterly re-approval.

Request CLI snippet (for self-serve tooling)
------------------------------------------
# Authenticate via SSO and request a staging cluster role
redwood-iam login --sso
redwood-iam request-access --resource staging-cluster --role dev
# Returns: request_id and estimated SLA

Training & Role Ramp Curriculum
------------------------------
- Mandatory (all hires): Security Essentials (30m), Code of Conduct (15m), Data Handling Primer (20m).
- Role-specific 30d tracks: Engineering Setup & CI, Product Metrics 101, Analytics SQL primers.
- 120d stretch goals: own a small project, present a demo at team retro, pass a role-specific checklist review with manager.

Access Matrix (condensed table)
------------------------------
Service | Default for New Hire | Request Flow | Tier
staff-ldap | No | People Ops auto-provision | 1
repo-org | Read | Manager request for write | 2
staging-cluster | No | Team Lead approval -> infra provisioning | 2
prod-cluster | No | Security + Manager approval -> ephemeral creds | 3
billing-console | No | Finance approval required | 3
KMS/HSM | No | Security-only with audit justification | 3

Stage-based Milestones and Signals
----------------------------------
- Day 30 Signal: first merged PR or product spec, buddy sign-off on environment.
- Day 60 Signal: independent troubleshooting of a minor incident / ability to run central integration tests.
- Day 120 Signal: owns an end-to-end card, delivered and reviewed; manager checklist completed.

Escalation & Exceptional Cases
-----------------------------
- If a provisioning SLA is missed by >48 hours, the People Ops on-call (escalation channel #people-ops-escalations) is notified and a ticket is auto-created with urgency P2.
- For denied high-risk requests, Security will provide a written rationale and recommend mitigations (read-only, ephemeral, masked dataset).

Maintenance & Ownership
-----------------------
- People Ops: maintain baseline badges, onboarding timeline, and low-risk provisioning.
- Engineering Enablement: owns developer templates, CI keys, and local dev guides.
- Security: governs Tier 3 approvals, quarterly access reviews, and audit evidence.
- Team Leads: validate role competency milestones and sign access approvals for Tier 2 items.

Operational Metrics (tracked in Redwood Console)
---------------------------------------------
- Mean time to provision (by tier) — target: Tier1 < 8h, Tier2 < 48h, Tier3 < 72h.
- % of new hires reaching Day 30 signal — target: 90%.
- Quarterly access review completion rate — target: 100% for Tier3 scoped owners.

Frequently Asked Questions
-------------------------
Q: I need temporary production access to investigate a customer issue.
A: Open an urgent Access Hub request and tag your manager and security in the form. For high-severity incidents, on-call security provides emergency elevation (audited, ephemeral).

Q: How do I change roles internally and keep my progress?
A: Submit a Role Change form via People Ops; your new manager coordinates a tailored 30/120-day ramp that recognizes prior accomplishments. Access re-evaluated by role mapping.

Related pages
-------------
- path-to-impact-new-hire-120-day-ops-and-benefit-orientation-2023
- onboarding-toolchain-access-and-career-checkpoints-2025

Revision history & notes
-----------------------
- 2024-03-12: Initial draft and pilot with two teams (Eng Infra, Product Growth).
- 2024-09-01: Added CLI snippets and tightened Tier definitions after pilot feedback.
- 2025-06-10: Updated SLAs and added quarterly access review requirement.

Contact & Ownership
-------------------
Primary owner: People Ops (Maya Chen) — people-ops@redwood.example.com
Operational leads: Engineering Enablement (Leah Ortiz), Security (Diego Ramirez)

~~~~

**Contains the answer:** conflict

**Note:** 

## 20. qst_0051 / dsid_c0f720443e9e4c179b473fe216e6266d

**Question:** In the cost-aware model routing proposal, what telemetry fields were suggested to emit so the team can analyze routing decisions and tradeoffs between spend and quality?

**Gold answer:** Jess suggested emitting the following telemetry fields: route_decision, estimated_token_cost, chosen_variant, quality_score, fallback_trigger, and token_counts.

**Facts:**
- The proposal suggested emitting a telemetry field named route_decision.
- The proposal suggested emitting a telemetry field named estimated_token_cost.
- The proposal suggested emitting a telemetry field named chosen_variant.
- The proposal suggested emitting a telemetry field named quality_score.
- The proposal suggested emitting a telemetry field named fallback_trigger.
- The proposal suggested emitting a telemetry field named token_counts.

**Expected documents:**
- eng-platform

**Document:**

~~~~
eng-platform

Avery: Heads-up — I sketched a proposal for cost-aware routing that automatically falls back to cheaper model variants for lower tiers and region-specific capacity limits. Wanted engineering + billing + product eyes.

Kai: +1 to the idea. Can you paste the suggested routing config?

Avery: Sure — rough draft below. Key idea: per-customer-tier 'max_cost_per_request' and a ranked list of compatible variants. If primary variant is unhealthy or capacity-constrained, route to the next cheaper compatible one.

Avery: ```
route_policy: 
  - tier: free
    max_cost_per_request: 0.0015  # $/request budget cap
    variants: ["redwood-compact-8q", "redwood-int8-12b"]
    latency_slo_ms: 1200
  - tier: pro
    max_cost_per_request: 0.01
    variants: ["redwood-8b-quant", "redwood-14b-int8"]
    latency_slo_ms: 600
  - tier: enterprise
    variants: ["redwood-70b-fp16"]
    latency_slo_ms: 200
```

Mina: That config looks reasonable but we need telemetry hooks. We should emit per-request decision_reason and cost_estimate to trace so Console can show why a request hit variant X vs fallback Y.

Priya: +telemetry. Also need a knob for devs to opt-out per-route (some apps require specific model family). Add `force_model_family` flag at route level.

Luis: Two implementation questions: 1) where do we enforce cost cap — at the routing layer before claim, or post-inference as a billing adjustment? 2) what about token-budgeting for streaming requests?

Avery: My preference: enforce pre-claim check using a cheap cost estimator (based on expected tokens from prompt metadata and average completion tokens) so we avoid spinning up GPUs for requests that exceed cap. For streaming, do a rolling budget — if estimate crosses cap mid-stream, auto-fallback to cheaper variant or terminate with a structured error.

Nora: That pre-claim estimator will need regular calibration per-customer prompt patterns. We should surface per-route average token usage in Console and have an auto-suggest to relax caps for customers that keep hitting them.

billing-bot: FYI — any enforcement that drops or downgrades service for paid customers will change invoices. We need a clear mapping: if we fallback to a cheaper model automatically, charge the cheaper model price. If we fail the request due to cap, show a clear billing event code.

Priya: Agreed. For UX: Console should show a per-customer 'routing budget' widget with historical decisions, percent of traffic downgraded, and cost-savings estimate. Also allow enabling a "grace quota" that uses bursts of higher-cost variants for a short window.

Kai: On the infra side, fallback must be fast. Suggest we implement variant selection as part of the request admission path — check health + estimated cost + tier policy in one critical path. Keep decision logic small and cache policy lookups.

Luis: Also watch out for cascading fallbacks causing heavier variants to get overloaded. We need capacity-aware scoring: prefer fallbacks that actually have capacity in region. If none, try cross-region with latency penalty if customer's policy allows it.

Avery: Yes — scoring should be multi-dimensional: cost_score, latency_penalty, region_affinity, capacity_score. We'll compute a composite score and pick highest. Default tie-breaker: cheapest within SLO.

Mina: For telemetry, add these fields: decision_reason (primary|fallback|capacity|cost_cap), chosen_variant, estimated_cost, actual_cost, tokens_in, tokens_out, latency_ms. Keep them in tracing and a separate per-route aggregation feed for Console.

Nora: For the rollout: ops team, can we try this behind a feature flag for 5% of free tier traffic in us-west first and monitor rollback triggers?

deploy-bot: deployment queued: feature-flag 'tiered-cost-routing' -> canary 5% on us-west (eng-platform) 

Luis: Rollout triggers: >2x error rate, >15% latency regression for pro, or >30% of free-tier requests failing pre-claim. Also monitor billing mismatch events.

Priya: Need product acceptance criteria too: Console surfaces downgraded rate, per-request decision log, and an override toggle per customer.

Avery: One more internal API debate — should policy be defined in Platform Config service (central) or be part of Account service (per-customer)? Central makes it easier to reason about global defaults, per-customer overrides in Account would be lower-latency for admission checks. Thoughts?

Kai: I'd keep the policy in a central store but use a local hot-cache populated with per-customer overrides. That gives single source of truth and fast reads. We'll need an efficient invalidation stream.

Mina: +1. We can piggyback on existing config-change stream (Kafka) and add a small merkle-based version to avoid sending full blobs.

billing-bot: Also add `billing_policy_version` in trace so we can reconcile charge decisions later.

Nora: For the Console UX when a customer gets downgraded, how do we explain? Prefer a short message: "Your request used a cost-optimized model variant because your plan's per-request budget was reached. Upgrade to Pro for higher-fidelity models." Link to docs.

Priya: We'll mock the widget: include chart, recent decisions, toggle for grace quota, and a button to request temporary override.

Avery: OK next steps I propose:
1) Eng: prototype admission-layer estimator + scoring in a canary branch (Kai, Luis)
2) ML infra: add capacity signals + variant pricing table (Mina)
3) Billing: define billing contract for fallback and cap failures (billing team)
4) Product/Console: mockups & acceptance (Priya, Nora)
5) Launch canary 5% free tier us-west, monitor telemetry and rollback triggers (deploy-bot will run)

Kai: Assigning tasks in linear now. I'll start a PR with the routing decision proto and a lightweight estimator function.

Mina: I'll add the telemetry schema and wire the estimated_cost/actual_cost fields.

Luis: I'll draft the capacity-aware scoring algorithm and a small simulation to validate non-cascading behavior.

Avery: Thanks all. If nobody objects, I'll start the feature flag and schedule the canary for tomorrow morning.

Priya: No objections from product. :thumbsup:

Nora: Sounds good. Please include a short blurb for CS so they can prep customer comms if we see a lot of downgrade requests.

Kai: PR opened: https://git.internal/redwood/routing/pulls/452 — includes proto + basic estimator.

Mina: Telemetry schema PR: https://git.internal/redwood/telemetry/pulls/128

Avery: Will post results of the canary in this thread.

deploy-bot: canary started: tiered-cost-routing -> 5% us-west at 2024-11-02T09:15:23Z

Avery: Canary initial metrics after 15m: downgraded_rate_free=4.8%, avg_estimated_saving_per_request=$0.0011, no increase in pro latency. Monitoring logging for estimator accuracy.

Luis: Simulation matches early canary: cascading fallback probability <0.5% with current capacity weights.

Mina: Logged a small estimator bias on long prompts, adjusting calibration.

Priya: Great — keep Console rollout on hold until we have a full hour of stable metrics.

Avery: Will report back. Thanks team!

~~~~

**Contains the answer:** part

**Note:** 

## 21. qst_0277 / dsid_3d9c92fc4a154f969a1754c78a53dd97

**Question:** For the mid sized software company building outbound sales chat reps that trigger actions in email, calendar, and a CRM, what latency targets did they set for live token streaming and for the full message to action acknowledgement flow during their planned short evaluation?

**Gold answer:** They targeted live streaming token latency of p50 under 150 ms (with <200 ms mentioned as an earlier requirement), and an end-to-end user message → tool call → action acknowledgement latency of p95 under 800 ms during the planned 2-week evaluation.

**Facts:**
- They targeted live streaming token latency with p50 under 150 ms.
- They had mentioned an earlier live streaming token latency requirement of under 200 ms.
- They targeted end-to-end user message to tool call to action acknowledgement latency with p95 under 800 ms.
- These latency targets were set during a planned 2-week evaluation.

**Expected documents:**
- EchoHarbor Sales Automation

**Document:**

~~~~
NovaSignal Engage

overview:
Mid-market SaaS (B2B outbound sales automation). Product team evaluating Redwood Hosted API for low-latency outbound chat agents with runtime tool-calling into CRM/email/calendar. Primary goal: replace brittle Lambda+3rd-party LLM infra with unified low-latency runtime and cheaper per-agent economics.

use_case_summary:
Primary workload: outbound SDR chat assistant that runs in the rep UI. Must support: streaming responses (token-by-token), tool calling for: 1) push/pull to Salesforce, 2) send email drafts via Gmail API, 3) create/update Google Calendar events.
Latency SLOs: first token within 120-200ms for interactive feel; end-to-end action (tool call + confirmation) <500ms for most flows.
Scale: target 30-75 concurrent active agents during peak; average session length ~45-90s. Cost sensitivity: care about per-agent tail costs; want batching/caching suggestions from Redwood Optimize.
Failover requirements: graceful fallback to smaller model variant for capacity and regional routing for EU customers.

poc_plan:
Week 1: Hosted API onboarding + sample integration (streaming + single tool call).
Week 2: Run synthetic load (50 concurrent agents) capture p95/p99 latency, error modes, partial token streaming behavior.
Week 3: Integrate Salesforce & Gmail actions end-to-end; run sign-off flows.
Deliverables: latency report, token cost estimate, suggested Dedicated sizing for expected sustained load, integration checklist for security.
Success criteria: p95 stream latency <250ms and tool-call action latency <600ms; integration passes basic SRA checks.

next_step:
Run 2-week POC on Hosted -> measure 95th pct latency for streaming + tool-calls; pricing review with finance; security SRA

blockers:
security_review_pending
procurement_terms
latency_slo_clarification
data_residency_confirm

recent_activity:
- 2026-02-10: Demo with AE (Maya) + SE (Ravi) — showed streaming & tool-call flow.
- 2026-02-04: Security screening questionnaire sent to security@novasignal.ai; SRA kickoff scheduled.
- 2026-01-28: Intro call; business case reviewed (agent uplift + time-to-action).
- 2026-01-15: Internal engineering sync: confirm integration points for Gmail/Calendar/Salesforce APIs.

sales_notes:
- AE notes: strong product-led motion, engineers excited about SDKs.
- Quoted: 'Need the agent to feel real-time — reps will abandon if responses lag.'
- Pricing ask: show Hosted TCO first, then Dedicated commit for steady-state.
- Procurement: legal wants data residency/processing clause clarified before QBR.
- Engineering asks: kernel-level quantization support, KV cache behavior, event webhook reliability.
- Next demo: dedicated latency deep-dive with runtime engineer (Ravi) and infra lead (Tom from NovaSignal) — scheduled tentatively after POC metrics.
~~~~

**Contains the answer:** no

**Note:** 

## 22. qst_0134 / dsid_138a982ca16140a89152a5109f218dd4

**Question:** What was the suspected root cause behind the brief p99 latency spikes on the hosted chat inference route during small burst traffic?

**Gold answer:** The leading suspicion was a KV-cache eviction storm-likely triggered by an eviction-boundary bug where a single long-context request causes aggressive shard invalidation, dropping cache hit-rate and forcing expensive cold-start decoding. This tail-latency spike may be compounded by bursty tiny micro-batches and occasional GPU memory fragmentation stalls on a worker.

**Facts:**
- The suspected root cause of the brief p99 latency spikes was a KV-cache eviction storm on the hosted chat inference route during small burst traffic.
- The KV-cache eviction storm was believed to be triggered by an eviction-boundary bug where a single long-context request causes aggressive shard invalidation, reducing cache hit rate and forcing expensive cold-start decoding.

**Expected documents:**
- Latency Sculptor — daily notes and triage

**Document:**

~~~~
padding-driven batcher holdback for short requests causing p99 latency spikes

description:
Issue summary: BrightChat reported sudden p95/p99 latency regressions and intermittent 504s during a marketing-driven burst. The increase was concentrated on short-request traffic (<= 32 tokens). Impact: Customer-facing chat UI experienced delayed first-token times and several user timeouts, causing user-visible errors and an increase in support tickets. Environment: prod / us-east (dedicated cluster), serving runtime v2.13.1, batcher v1.8.0. Observed window: 2026-03-11 16:10 - 17:05 UTC.

Expected behavior: Short, single-turn inference requests should be batched quickly and served under SLO; p99 should not spike above slotted SLOs during short bursts.

Actual behavior: p95 remained acceptable but p99 increased to ~1.2s (baseline ~180ms) for short requests; a tail subset experienced >3s and occasional 504s. Spikes correlate with mixed traffic—short requests interleaved with long-sequence generation from same tenant.

Notes: This ticket focuses on batch formation behavior observed as a holdback/delay where batcher waits for compatibility/padding alignment rather than dispatching a small immediate batch for short sequences.

steps_to_reproduce:
On a dedicated cluster with mixed workload (short queries <=32 tokens and long queries >=512 tokens), send a burst of short queries from multiple connections while 2-4 long generations are active.
Observe batch formation logs and metrics (batch.wait_ms, batch.max_seq, batch.pad_tokens).
Measure per-request first-token latency and p95/p99 over the burst window.
Verify that short requests are sometimes held for extra batch_fill_timeout windows instead of being dispatched immediately as small batches.

logs:
2026-03-11T16:15:02.112Z TRACE batcher: candidate_batch[id=8423] size=4 max_seq=640 pad_to=640 wait_ms=18
2026-03-11T16:15:02.130Z DEBUG batcher: received short_req conn=9 seq_len=12 enqueued_at=2026-03-11T16:14:59.987Z
2026-03-11T16:15:02.141Z WARN scheduler: dispatch_delay conn=9 wait_total_ms=2134 reason=pad_aligned_wait
2026-03-11T16:15:04.256Z ERROR api: request_id=rc-73a timeout after 3000ms (returned 504)

investigation_notes:
SRE replicated on staging by replaying production traffic sample; p99 tail reproduced when we mix short and long sequences concurrently.
Batcher heuristic uses max_seq_in_window to compute pad_to and holds small sequences until compatible larger sequences arrive to avoid padding inefficiency; this creates head-of-line padding waits for short sequences.
Telemetry: batch.wait_ms distribution shows a bimodal pattern. Short-req quantile (<=32 tokens) had median wait 6ms but p99 wait 1200ms during bursts.
Correlated with continuous batching config: min_batch_fill_timeout_ms=12, max_batch_size=32, adaptive_padding=true, per-tenant routing disabled.
Traces: linked trace ids: trace-prod-20260311-rc73a, trace-prod-20260311-rc7d9. See dashboard: https://console.redwood/internal/dashboards/batcher-waits?range=2026-03-11T16:00/2026-03-11T17:00

comments:
Support (Aisha): Customer reported p99 jumps and some 504s at 16:15 UTC during a marketing spike. They observed the issue only on the dedicated cluster in us-east.
SRE (Miguel): Reproduced in staging by replaying mixed-length trace. Hypothesis: batcher is preferring to align to a large max_seq (padding) causing short requests to wait; will test lowering min_fill timeout and disabling adaptive_padding as a temporary mitigation.
Customer (BrightChat ops): Happy to try tunable changes; prefer a config we can control per-tenant while long-term root cause is fixed.
Eng (Nina Patel): Adding engineering to implement fast-path for short sequences (dispatch immediately if queue has only short sequences or connection-level hint provided). Punted to sprint 86. Related PR will include metrics to verify fix.
SRE (Miguel): Applied tenant-level override: min_batch_fill_timeout_ms=8 and adaptive_padding=false for BrightChat at 16:55 UTC. Short-sequence p99 dropped back towards baseline within 5 minutes; no further 504s observed. Awaiting customer confirmation of UX improvement.

resolution:
Workaround applied: tenant override to reduce min_batch_fill_timeout_ms and disable adaptive_padding for BrightChat. Customer observed reduced p99 and no further timeouts. Engineering will implement a short-request fast-path and an opt-in per-tenant batching profile to prevent padding-driven holdbacks. Follow-up task (INT-4782) created for scheduling code change and canary rollout.
~~~~

**Contains the answer:** no

**Note:** 

## 23. qst_0050 / dsid_9e1498cda40f4c78ba4c55b1699c6fec

**Question:** What is the proposed HTTP header scheme for attributing API traffic to quickstart templates, including how the header value is formatted and the opt-in header?

**Gold answer:** The proposal is to tag template-originated API traffic with an optional header `X-Redwood-Template`, whose value is formatted as `<template_name>@<template_version>;<language>` (e.g., `rag-agent@1.1.0;python`). An additional opt-in header `X-Redwood-Template-Opt-In` is set to `true` or `false`.

**Facts:**
- API traffic originating from quickstart templates is tagged with an optional HTTP header named X-Redwood-Template.
- The X-Redwood-Template header value is formatted as <template_name>@<template_version>;<language> (for example, rag-agent@1.1.0;python).
- An additional opt-in header named X-Redwood-Template-Opt-In is included and is set to true or false.

**Expected documents:**
- Quickstarts Adoption KPIs (Hosted API) — draft sheet

**Document:**

~~~~
Quickstart templates (RAG + agents): launch approval + resourcing asks

From: Alex Martinez <alex@redwoodinference.com>
To: Nikhil Sharma <nikhil@redwoodinference.com>, Allison Grant <allison@redwoodinference.com>, Christine Wong <christine@redwoodinference.com>
Cc: Monica Patel <monica@redwoodinference.com>, Talia Benson <talia@redwoodinference.com>, Elliot Price <elliot@redwoodinference.com>
Date: Wed, Feb 12, 2025 at 9:14 AM PST
Subject: Quickstart templates (RAG + agents): launch approval + resourcing asks

Team —

We’re at the point where the template work is real enough that we need a crisp go/no-go path and explicit owners for the launch-critical pieces.

Goal: ship v1 “RAG + agents” templates (Python + TypeScript) that are production-minded by default (retries/timeouts, streaming robustness, safe defaults, OTel hooks + dashboards, docs walkthrough + troubleshooting).

Proposed timeline (please sanity check):
- Internal beta: week of Feb 24
- Public docs + CLI + repo release: target week of Mar 17 (can slide a week if SRE/Obs needs more time)

Approval / resourcing asks:
1) Support coverage for beta + first 2 weeks post-launch
   - We need an on-point owner for template-related tickets (streaming disconnects, 401/429, collector misconfig, tool schema failures).
   - Ask: SRE + Support to commit to a lightweight oncall rotation for “template launch” (not 24/7, but same-day response for launch week).

2) KPI ownership and telemetry sign-off
   - PMs: can you confirm who owns the activation dashboard + definitions for “time-to-first-success” and template-tagged traffic?
   - We have engineering hooks ready to implement, but we need final event definitions and a privacy-safe tagging stance.

3) SRE/Obs readiness
   - Allison/Christine: need explicit sign-off on OTel attribute conventions (cardinality) + recommended alerts/SLO defaults included in the “observability pack” integration.
   - Also need guidance on what we consider “minimum viable trace completeness” for supportability.

Attachments:
- Quickstart-Templates-Launch-Brief-v0.6.pdf
- Template-Release-Readiness-Checklist-v0.3.docx

If we can align by EOW, we’ll lock the launch plan and avoid death-by-a-thousand last-minute changes.

Thanks,
Alex

—
Alex Martinez
Executive Sponsor, Developer Experience
Redwood Inference


From: Nikhil Sharma <nikhil@redwoodinference.com>
To: Alex Martinez <alex@redwoodinference.com>, Allison Grant <allison@redwoodinference.com>, Christine Wong <christine@redwoodinference.com>
Cc: Monica Patel <monica@redwoodinference.com>, Talia Benson <talia@redwoodinference.com>, Elliot Price <elliot@redwoodinference.com>
Date: Wed, Feb 12, 2025 at 11:02 AM PST
Subject: Re: Quickstart templates (RAG + agents): launch approval + resourcing asks

Agree on pushing this into a clear go/no-go.

On KPI ownership: Hosted API PM team will own the definition + dashboard for “time-to-first-success” and adoption funnel. I’ll take point for the final spec, but I’ll ask Logan to be the analytics liaison once we agree on the event names.

Privacy: strong preference that template tagging is opt-in and does not include anything user-provided (no prompts, no file names, no tool args). Happy to review the header/tag proposal once Monica shares the exact shape.

Re: timing — Mar 17 seems feasible if the “template-tagged traffic” path doesn’t get blocked by proxies again. If it does, we should be ready to ship without telemetry tagging and backfill.

Nikhil


From: Allison Grant <allison@redwoodinference.com>
To: Alex Martinez <alex@redwoodinference.com>, Nikhil Sharma <nikhil@redwoodinference.com>, Christine Wong <christine@redwoodinference.com>
Cc: Monica Patel <monica@redwoodinference.com>, Talia Benson <talia@redwoodinference.com>, Elliot Price <elliot@redwoodinference.com>
Date: Wed, Feb 12, 2025 at 12:19 PM PST
Subject: Re: Quickstart templates (RAG + agents): launch approval + resourcing asks

From Observability side, I’m aligned with the goals and the timeline, with two conditions:

1) Attribute cardinality: we need a hard rule in the templates to avoid user-derived high-cardinality fields.
   - OK: model, route, status_code, template_version, deployment_mode
   - Not OK: prompt text, raw tool args/results, user_id, request payload bodies

2) “Minimum viable trace completeness”:
   - Every request must emit a top-level span and capture request_id / correlation_id.
   - For the RAG path, we need child spans for retrieval + generation (at least), and a tool span per tool call.

We can commit to a review + sign-off by Feb 28 if the implementation is ready by then.

Allison


From: Christine Wong <christine@redwoodinference.com>
To: Alex Martinez <alex@redwoodinference.com>, Allison Grant <allison@redwoodinference.com>, Nikhil Sharma <nikhil@redwoodinference.com>
Cc: Monica Patel <monica@redwoodinference.com>, Talia Benson <talia@redwoodinference.com>, Elliot Price <elliot@redwoodinference.com>
Date: Wed, Feb 12, 2025 at 1:07 PM PST
Subject: Re: Quickstart templates (RAG + agents): launch approval + resourcing asks

+1 to Allison’s points.

On support coverage: I can commit SRE to:
- A launch readiness review (runbook, known failure modes, rollback plan) the week of Mar 10
- A designated SRE reviewer for the internal beta week (Feb 24)

But I can’t promise “same-day response” without a clear scope of what routes to SRE vs Support vs DevEx. Suggest we draft:
- an escalation matrix (what’s a Sev2 for template users?)
- a one-pager runbook for common issues (collector misconfig, streaming disconnect behind proxies, 429 backoff)

If DevEx owns first-line triage, SRE can be on the hook for infra/product issues that look systemic.

Christine


From: Monica Patel <monica@redwoodinference.com>
To: Alex Martinez <alex@redwoodinference.com>
Cc: Nikhil Sharma <nikhil@redwoodinference.com>, Allison Grant <allison@redwoodinference.com>, Christine Wong <christine@redwoodinference.com>, Talia Benson <talia@redwoodinference.com>, Elliot Price <elliot@redwoodinference.com>
Date: Thu, Feb 13, 2025 at 9:41 AM PST
Subject: Re: Quickstart templates (RAG + agents): launch approval + resourcing asks

Adding details so we can close the loop:

Telemetry/tagging proposal (opt-in):
- Header: X-Redwood-Template (value: rag-agent-python@<version> / rag-agent-ts@<version>)
- Also set a client-side attribute template.name + template.version in spans/metrics
- Default OFF; enabled via env var (REDWOOD_TEMPLATE_TELEMETRY=1)

This is specifically to measure template adoption + success metrics without touching prompt content.

For the escalation matrix Christine mentioned: I can draft a first pass and share with Priya/Dev (Support) for routing.

Monica


From: Alex Martinez <alex@redwoodinference.com>
To: Christine Wong <christine@redwoodinference.com>, Allison Grant <allison@redwoodinference.com>, Nikhil Sharma <nikhil@redwoodinference.com>
Cc: Monica Patel <monica@redwoodinference.com>, Talia Benson <talia@redwoodinference.com>, Elliot Price <elliot@redwoodinference.com>
Date: Thu, Feb 13, 2025 at 2:26 PM PST
Subject: Re: Quickstart templates (RAG + agents): launch approval + resourcing asks

This is heading the right direction.

Decisions / next steps:
- KPI ownership: Nikhil owns KPI definitions + dashboard. Monica to implement opt-in header + span attrs once PM signs off.
- Observability sign-off: Allison to review attribute set + trace completeness by Feb 28.
- SRE support: We’ll do the escalation matrix + runbook so SRE coverage is scoped and not a blank check.

Asks:
1) Christine — can you nominate the SRE reviewer for the internal beta week by Tue (Feb 18)?
2) Allison — please share the “do/don’t” list for attributes as a short snippet we can drop into template README + code comments.
3) Nikhil — can you confirm whether “time-to-first-success” is defined as (first successful response) or (first app deploy) for v1? We need to instrument the right steps.

Talia — can you help schedule a 30-min go/no-go meeting for Mar 13 with this group + Support rep (Priya or Dev)?

Alex


From: Talia Benson <talia@redwoodinference.com>
To: Alex Martinez <alex@redwoodinference.com>
Cc: Nikhil Sharma <nikhil@redwoodinference.com>, Allison Grant <allison@redwoodinference.com>, Christine Wong <christine@redwoodinference.com>, Monica Patel <monica@redwoodinference.com>, Elliot Price <elliot@redwoodinference.com>
Date: Fri, Feb 14, 2025 at 3:06 PM PST
Subject: Re: Quickstart templates (RAG + agents): launch approval + resourcing asks

Scheduled:
- Feb 19 (Wed) 10:00–10:30am PT: KPI definition review (Alex/Nikhil/Monica)
- Feb 27 (Thu) 1:00–1:45pm PT: Observability + SRE review (Allison/Christine/Monica)
- Mar 13 (Thu) 11:00–11:30am PT: Launch go/no-go (adds Support)

I’ll also start a single-page “launch readiness tracker” with owners and due dates based on the checklist attachment.

Talia

—
Talia Benson
Program Manager, Developer Experience
Redwood Inference
~~~~

**Contains the answer:** conflict

**Note:** 

## 24. qst_0148 / dsid_6056818260fd4c2587ccd1a6a1c58339

**Question:** In the recent SDK update that added typed streaming errors and a reconnecting iterator API across Python, TypeScript, and Go, what package versions were released for each SDK?

**Gold answer:** The update released SDK versions Python 1.8.0, TypeScript 2.3.0, and Go v0.9.1.

**Facts:**
- The SDK update released Python SDK version 1.8.0.
- The SDK update released TypeScript SDK version 2.3.0.
- The SDK update released Go SDK version v0.9.1.

**Expected documents:**
- typed errors + ergonomic iterable reconnect API across SDKs

**Document:**

~~~~
align-reauth-to-heartbeat-add-typed-stream-decorators-and-bump-sdks

description:
Context and motivation: Several customer incidents showed token refreshs firing independently of the streaming heartbeat, which caused unnecessary reauth churn on long-lived streaming sessions. At the same time, language SDKs lacked a small set of ergonomically-consistent stream helpers that made consumer code resilient to brief reauth windows and restartable on transient transport errors. This PR introduces a small session shim that aligns reauth scheduling to the connection heartbeat (reduces mid-stream churn), plus typed stream decorators for Python/TypeScript and a StreamHandler pattern for Go.

What this PR does (single-string body): - Introduces heartbeat-aligned reauth scheduler: schedules refresh attempts in a jittered window relative to the latest successful heartbeat, and stalls aggressive refresh attempts if a stream heartbeat indicates the session is active. This reduces unnecessary credential swaps during healthy streams. - Adds Python async decorator @resilient_stream to wrap AsyncIterator/AsyncGenerator consumers with transparent reattach+resume semantics and exponential backoff profiles. - Adds TypeScript typed async generator decorators (resilientGenerator) with streaming-friendly retry presets and a small examples folder. - Adds Go StreamHandler interface + resilient reconnect helper that encapsulates credential refresh hooks and backoff wiring. - Bumps SDK versions: python -> 2.5.0 (minor), typescript -> 1.13.0, go -> v1.9.2. - Tests: unit and integration tests covering scheduling windows and stream decorator resume semantics. - Docs: migration guide and small examples demonstrating patterns.

Checklist: - [x] Design review (ENG-5123) - [x] Unit tests for scheduler and decorators - [x] Integration tests against ephemeral testbed - [x] Docs + migration guide - [x] SDK version bumps and release notes - [x] CI green (some flaky tests retried)

Commit summary (high level): feat: add scheduler/sessions shim; feat: language-specific stream helpers; chore: sdk bumps; test/docs. See commits array for messages.

Files changed (high level): See changed_files array; main functional changes are under sdk/* and docs/examples. The session shim is in sdk/*/cred/scheduler and the language helpers are under their respective streaming/ directories.

Review conversation summary: - Anders flagged a potential race between heartbeat updates and background refresh; I added a compare-and-update guard and extended unit tests to cover concurrent heartbeat pings. - Priya asked to normalize retry presets across languages; added a shared presets table and documented differences in the migration guide. - Diego requested stronger logs at INFO level for refresh attempts; added structured logs to Python and TS helpers and a traced span in Go.

CI: Full matrix run (py/ts/go) initially had two flaky integration tests on the TS generator; reran and they passed. All checks green at merge time.

Migration notes: Consumers using long-lived streams should prefer the new decorators/handler. For Python: decorate your async generator with @resilient_stream(backoff_profile='conservative') and remove manual reauth scheduling. For TS: wrap your async generator via resilientGenerator(...) helper. For Go: implement the StreamHandler interface and use stream.ReconnectWrap to get automatic reconnect and credential refresh coordination.

Why this change is safe: Scheduler defaults preserve previous refresh frequency for non-streaming sessions; stream-aligned behavior is opt-in via the new SessionConfig.wait_for_heartbeat flag (default true for streaming helpers). SDK bumps are minor and do not change runtime APIs except for the addition of these helpers and a small credential scheduler option.

Merge outcome: squash and merge.


review_comments:
Anders Holt: Can heartbeat updates and the refresh ticker race? If the heartbeat arrives while a refresh is in flight we could be renewing unnecessarily.
Maya Chen (author): Added a compare-and-set on the session.last_heartbeat timestamp and short-circuiting if last_heartbeat > refresh_start_time. Added unit test test_concurrent_heartbeat_refresh.
Priya Kapoor: Please make retry presets consistent across languages and document any language-specific tradeoffs.
Maya Chen: Introduced presets.json and documented differences in docs/sdk/streaming-decorators.md. Presets are implemented as first-class objects in TS/Python and as config structs in Go.
Diego Ruiz: Add an INFO log for refresh attempts so we can correlate in prod.
Maya Chen: Added structured logs and an optional trace/span name configuration (session.trace_name).

release_notes:
Introduced heartbeat-aligned reauth scheduler to reduce mid-stream credential churn; added resilient stream decorators for Python and TypeScript and a StreamHandler pattern for Go; bumped SDK versions (py 2.5.0, ts 1.13.0, go v1.9.2). See docs/sdk/upgrade-2.5.0.md for migration steps.

suggested_migration:
Python: use @resilient_stream on long-lived async generators; TypeScript: wrap generators with resilientGenerator; Go: implement StreamHandler and call stream.ReconnectWrap. Update session config to opt into heartbeat-aligned refresh behavior if you rely on manual refresh scheduling.
~~~~

**Contains the answer:** no

**Note:** 

## 25. qst_0100 / dsid_1098d45972f24b0ba7ef095467ba1f04

**Question:** What change was applied to reduce the latency spike caused by a KV cache and continuous batching regression on the us-west-2 inference production cluster?

**Gold answer:** They hotpatched the affected model routes to disable continuous batching and tightened batching limits (e.g., lowering max_batch_tokens from 4096 to 2048 and batch_timeout_ms from 15 to 5), which quickly reduced queue depth and brought p95 latency back down.

**Facts:**
- A hotpatch was applied to the affected model routes on the us-west-2 inference production cluster.
- The hotpatch disabled continuous batching on the affected model routes.
- The hotpatch tightened batching limits, including lowering max_batch_tokens from 4096 to 2048.
- The hotpatch tightened batching limits, including lowering batch_timeout_ms from 15 to 5.

**Expected documents:**
- incidents

**Document:**

~~~~
incident-bot: :rotating_light: SEV2 alert — sudden KV cache footprint surge and paging on inference fleet in us-west-2. Elevated 95/99 p90 latency and OOM-ish eviction churn. auto-triage: possible correlation with last night’s quant/kernel rollout to awq-int8 variant.

alex: seeing it on dashboards too. p95 gen latency jumped from ~120ms -> 1.8s for a subset of routes. paging reads/sec up ~10x, disk IO saturated on multiple pods. :eyes:

devon: root cause hypothesis: AWQ int8 kernel increases KV cache per-entry size due to different kv layout + kernel selection fallback causing duplicate caches. Combined with continuous batching config (max_batch_tokens=2048) we might be retaining much bigger KV for long-lived sessions.

lily: customers affected: heavy-chat customers and a few dedicated tenants. AcmeCorp reported timeouts. Revenue-impacting? small fraction but replicated across many routes so tail latencies rising. 

anya: error rate spike: 0.4% -> 2.7% 5xxs on text-generation endpoints. Autoscale partially absorbing traffic but paging is increasing cost and causing extra latency.

alex: can we get a quick snapshot of KV sizes by model and quant path? running query on telemetry now.

eng_oncall: paste of telemetry snippet: 
```
model  awq-int8   avg_kv_bytes  ->  3.2MB (baseline fp16: 0.9MB)
model  gptq-4bit  avg_kv_bytes  ->  1.1MB
overall cache_entries   ->  +420% vs yesterday
disk paging rate -> 5.3k/sec (baseline 420/sec)
```

devon: that matches my local reproducer — AWQ int8 currently stores kv as 32-bit aligned blocks due to kernel layout, so footprint ~3-4x.

opsbot: deploy-bot: `deploy/infra/quant-kernel/awq-int8` rolled out 2026-03-14T02:12Z to us-west-2

lily: immediate mitigations we can try in parallel:
- rollback awq-int8 kernel to previous kernel variant on affected nodes (fast)
- lower continuous batching max_batch_tokens / increase batch timeout to force smaller kv lifetimes
- reduce per-pod kv_cache_max_entries temporarily
- route traffic away from affected capacity to fallback region (canary only)

alex: I'll prepare a rollback. devon, can you test a quick config change: set kv_cache_max_entries=500 and batch.max_tokens=1024 on a small subset? want to see if eviction stabilizes.

devon: doing that now on canary pool id=c-cache-02. will watch evictions and p95.

[5m later]

devon: canary results: evictions dropped 72%, p95 down to ~300ms (from 1.8s), paging rate down to 900/sec. Looks promising.

lily: recommend full rollback of awq-int8 on all serving nodes in us-west-2 and apply temporary kv_cache_max_entries=800 cluster-wide until we fix kernel.

anya: notifying impacted customers now. pinged AcmeCorp support and put status update on status.redwood.example.

pagerduty: @pagerduty incident assigned to eng-sre oncall — high severity.

eng_oncall: initiating rollback now. Command:
```
kubectl -n inference set image ds/quant-kernel quant-kernel=quant-kernel:v2026.03.13-prev --selector=region=us-west-2
```

opsbot: rolling restart triggered. patch applied to 12/24 pods so far. expected 8m to complete.

[10m later]

alex: rollback completed across us-west-2. metrics slowly normalizing. p95 at 160ms, paging back to baseline, evictions normalized.

devon: rolling back also restored previous kernel selection path; need to investigate why awq-int8 caused duplicate cache allocations when certain kernels fallback to host path. likely a kernel metadata mismatch bug.

lily: status update for customers: "Mitigated — rollback of recent quant/kernel change. We’re performing a deep postmortem and will follow up with timeline and remediation steps." :thumbsup:

incident-bot: SEV2 -> Mitigated. Moving to monitoring mode. :white_check_mark:

alex: handoff: i'm off in 25m. lily, can you take primary for postmortem + customer comms? I'll add notes to incident doc.

lily: taking handoff. I'll open postmortem draft and assign follow-ups. immediate action items:
- add regression test for kv footprint across quant paths (int8/awq/gptq) with realistic prompts
- add telemetry alert for sudden avg_kv_bytes increase (>2x baseline)
- add canary gate for kernel rollouts that measures KV footprint on canary nodes before full rollout
- consider adding memory-friendly kernel path that enforces 4bit packing for kv

anya: also add a runbook tweak: when paging spike + eviction churn, prefer kernel rollback + tighten batch config as first steps.

devon: i'm going to reproduce kernel layout discrepancy locally and submit a PR to kernel selection to avoid duplicate allocations. will include instrumented flags.

alex: quick note — we saw continuous batching config amplified the issue. longer-lived large batches kept larger kvs resident. we should consider defaults that cap per-session kv retention when using aggressive quant paths.

lily: agreed. final notes: incident duration ~1h 30m. impacted routes ~8% of production traffic, primary cause: AWQ-int8 kernel rollout caused KV footprint increase x3 on that quant path combined with continuous batching config leading to paging and evictions. Mitigation: rollback kernel + temporary kv/batch config adjustments. Next: postmortem, tests, canary gating, and customer follow-up.

eng_oncall: handing off to lily for postmortem. tagging participants for follow-up: @devon @alex @anya @opsbot

lily: acknowledged. I'll prepare postmortem doc and schedule a 30m sync tomorrow to go over fixes. :calendar: 

end-of-thread-bot: thread closed for updates; reopen if metrics flare.

incident-bot: :rotating_light: SEV2 alert — sudden KV cache footprint surge and paging on inference fleet in us-west-2. Elevated 95/99 p90 latency and OOM-ish eviction churn. auto-triage: possible correlation with last night’s quant/kernel rollout to awq-int8 variant.

alex: seeing it on dashboards too. p95 gen latency jumped from ~120ms -> 1.8s for a subset of routes. paging reads/sec up ~10x, disk IO saturated on multiple pods. :eyes:

devon: root cause hypothesis: AWQ int8 kernel increases KV cache per-entry size due to different kv layout + kernel selection fallback causing duplicate caches. Combined with continuous batching config (max_batch_tokens=2048) we might be retaining much bigger KV for long-lived sessions.

lily: customers affected: heavy-chat customers and a few dedicated tenants. AcmeCorp reported timeouts. Revenue-impacting? small fraction but replicated across many routes so tail latencies rising. 

anya: error rate spike: 0.4% -> 2.7% 5xxs on text-generation endpoints. Autoscale partially absorbing traffic but paging is increasing cost and causing extra latency.

alex: can we get a quick snapshot of KV sizes by model and quant path? running query on telemetry now.

eng_oncall: paste of telemetry snippet: 
```
model  awq-int8   avg_kv_bytes  ->  3.2MB (baseline fp16: 0.9MB)
model  gptq-4bit  avg_kv_bytes  ->  1.1MB
overall cache_entries   ->  +420% vs yesterday
disk paging rate -> 5.3k/sec (baseline 420/sec)
```

devon: that matches my local reproducer — AWQ int8 currently stores kv as 32-bit aligned blocks due to kernel layout, so footprint ~3-4x.

opsbot: deploy-bot: `deploy/infra/quant-kernel/awq-int8` rolled out 2026-03-14T02:12Z to us-west-2

lily: immediate mitigations we can try in parallel:
- rollback awq-int8 kernel to previous kernel variant on affected nodes (fast)
- lower continuous batching max_batch_tokens / increase batch timeout to force smaller kv lifetimes
- reduce per-pod kv_cache_max_entries temporarily
- route traffic away from affected capacity to fallback region (canary only)

alex: I'll prepare a rollback. devon, can you test a quick config change: set kv_cache_max_entries=500 and batch.max_tokens=1024 on a small subset? want to see if eviction stabilizes.

devon: doing that now on canary pool id=c-cache-02. will watch evictions and p95.

[5m later]

devon: canary results: evictions dropped 72%, p95 down to ~300ms (from 1.8s), paging rate down to 900/sec. Looks promising.

lily: recommend full rollback of awq-int8 on all serving nodes in us-west-2 and apply temporary kv_cache_max_entries=800 cluster-wide until we fix kernel.

anya: notifying impacted customers now. pinged AcmeCorp support and put status update on status.redwood.example.

pagerduty: @pagerduty incident assigned to eng-sre oncall — high severity.

eng_oncall: initiating rollback now. Command:
```
kubectl -n inference set image ds/quant-kernel quant-kernel=quant-kernel:v2026.03.13-prev --selector=region=us-west-2
```

opsbot: rolling restart triggered. patch applied to 12/24 pods so far. expected 8m to complete.

[10m later]

alex: rollback completed across us-west-2. metrics slowly normalizing. p95 at 160ms, paging back to baseline, evictions normalized.

devon: rolling back also restored previous kernel selection path; need to investigate why awq-int8 caused duplicate cache allocations when certain kernels fallback to host path. likely a kernel metadata mismatch bug.

lily: status update for customers: "Mitigated — rollback of recent quant/kernel change. We’re performing a deep postmortem and will follow up with timeline and remediation steps." :thumbsup:

incident-bot: SEV2 -> Mitigated. Moving to monitoring mode. :white_check_mark:

alex: handoff: i'm off in 25m. lily, can you take primary for postmortem + customer comms? I'll add notes to incident doc.

lily: taking handoff. I'll open postmortem draft and assign follow-ups. immediate action items:
- add regression test for kv footprint across quant paths (int8/awq/gptq) with realistic prompts
- add telemetry alert for sudden avg_kv_bytes increase (>2x baseline)
- add canary gate for kernel rollouts that measures KV footprint on canary nodes before full rollout
- consider adding memory-friendly kernel path that enforces 4bit packing for kv

anya: also add a runbook tweak: when paging spike + eviction churn, prefer kernel rollback + tighten batch config as first steps.

devon: i'm going to reproduce kernel layout discrepancy locally and submit a PR to kernel selection to avoid duplicate allocations. will include instrumented flags.

alex: quick note — we saw continuous batching config amplified the issue. longer-lived large batches kept larger kvs resident. we should consider defaults that cap per-session kv retention when using aggressive quant paths.

lily: agreed. final notes: incident duration ~1h 30m. impacted routes ~8% of production traffic, primary cause: AWQ-int8 kernel rollout caused KV footprint increase x3 on that quant path combined with continuous batching config leading to paging and evictions. Mitigation: rollback kernel + temporary kv/batch config adjustments. Next: postmortem, tests, canary gating, and customer follow-up.

eng_oncall: handing off to lily for postmortem. tagging participants for follow-up: @devon @alex @anya @opsbot

lily: acknowledged. I'll prepare postmortem doc and schedule a 30m sync tomorrow to go over fixes. :calendar: 

end-of-thread-bot: thread closed for updates; reopen if metrics flare.
~~~~

**Contains the answer:** no

**Note:** 

## 26. qst_0100 / dsid_863feaa00cb84673a27e93d2e2c9dac9

**Question:** What change was applied to reduce the latency spike caused by a KV cache and continuous batching regression on the us-west-2 inference production cluster?

**Gold answer:** They hotpatched the affected model routes to disable continuous batching and tightened batching limits (e.g., lowering max_batch_tokens from 4096 to 2048 and batch_timeout_ms from 15 to 5), which quickly reduced queue depth and brought p95 latency back down.

**Facts:**
- A hotpatch was applied to the affected model routes on the us-west-2 inference production cluster.
- The hotpatch disabled continuous batching on the affected model routes.
- The hotpatch tightened batching limits, including lowering max_batch_tokens from 4096 to 2048.
- The hotpatch tightened batching limits, including lowering batch_timeout_ms from 15 to 5.

**Expected documents:**
- incidents

**Document:**

~~~~
KV cache eviction/paging storm in us-west-2 driven by aggressive continuous-batching config change (max_num_seqs); dynconf rollback-limits and kvcache cap applied via canary then full rollout; evictions and 5xx restored; customers notified; follow-ups: guardrails, auto-throttle, testing improvements.

incident-bot: ALERT: us-west-2 cont-batch: KV page-faults and evictions spike detected > sustained for 3m; 5xxs climbing to 2.8%; invoking contbatch-paging playbook :warning:

maya (oncall): Acknowledged. pinging runtime + sre. which release changed batch params recently?

liam (eng-runtime): We shipped a performance tuning 4h ago that bumped `continuous_batch.max_num_seqs` to 96 for higher throughput on multi-turn flows. It passed smoke but not long-horizon sims.

olivia (sre): Host-level swap activity on gpu-17 observed, OOM-kernel evict events. `kvcache.evictions_per_min` ~3600 on some nodes. Looks like kvcache working set overflow -> eviction storm.

raja (eng-ml): Explanation: raising max_num_seqs increases active KV per batch. If `max_batch_tokens` is large simultaneously, per-batch KV grows superlinearly and can exceed memory fragmentation thresholds => paging.

maya (oncall): Immediate mitigation proposal: apply dynamic config limiting to reduce blast radius, cap kvcache active pages, and run a small canary. Plan: 1) dynconf set contbatch.max_num_seqs=24 2) dynconf set contbatch.max_batch_tokens=1024 3) kvcache.max_active_pages=1500. Canary pool-3 (3% traffic) first.

liam (eng-runtime): I can push dynconf. preparing commands:
```
# apply conservative dynamic limits
dynconf set prod-us-west-2 contbatch.max_num_seqs 24 --reason "incident mitigation 2611112222"
dynconf set prod-us-west-2 contbatch.max_batch_tokens 1024 --reason "incident mitigation 2611112222"
dynconf set prod-us-west-2 kvcache.max_active_pages 1500 --reason "incident mitigation 2611112222"
```

deploy-bot: dynconf change submitted by liam, change-id=dc-92011, targeting pool-3. CI quickchecks OK.

cicd-bot: Canary live. Auto-monitoring enabled (latency/error/evictions).

liam (eng-runtime): Canary metrics after 45s: canary nodes `kvcache.evictions_per_min` down from ~3.6k -> ~80. p99 gen latency reduced by ~700ms. No regression in throughput for canary.

olivia (sre): Good. initiating linear rollout across remainder of us-west-2 with 10% steps. Watching for swap churn to subside.

tess (support): FYI: we already have inbound tickets from two dedicated customers in us-west-2 reporting "responses timing out". Notified account teams and sent short customer-facing note.

maya (oncall): Keep customers updated: "Mitigation in progress, we expect improved latency within 20 minutes; we'll follow up with root cause and next steps."

liam (eng-runtime): Rollout complete. Cluster-level metrics: evictions back to normal baseline ~150/min, 5xx dropped to 0.4%.

olivia (sre): Confirming no node-level OOMs after changes. Marking incident as mitigated. Will keep monitoring for 1h before fully closing.

raja (eng-ml): Action items: run a battery of synthetic multi-turn dialogs in staging with new traffic shapes, and publish recommended safe defaults for `max_num_seqs` and `max_batch_tokens` per model family. Also add a per-batch KV payload metric so we can alarm on large KV batches early.

liam (eng-runtime): Engineering follow-ups: 1) add dynamic guardrail that automatically reduces `max_num_seqs` if `kvcache.evictions_per_min > 1000` for >60s, 2) backfill longer regression test in CI that simulates high seq-count workloads, 3) update rollout checklist to include kvcache stress test when changing cont-batch params. I'll open PRs.

product-anna: Any customer SLA exposure?

tess (support): Two customers impacted with increased latency and intermittent failures during 18m window. Support has filed severity cases; no billing credits yet — will coordinate if SLA threshold met.

maya (oncall): Incident timeline for postmortem: detection -> 02m, mitigation plan decided -> 05m, canary up -> 08m, rollback-limits applied -> 10m, full rollout -> 25m. Total customer-facing impact ~18m.

olivia (sre): Postmortem owner assigned. Proposed summary: cont-batch misconfiguration (aggressive max_num_seqs) combined with large max_batch_tokens triggered KV cache working-set blowup and eviction storm. Mitigations: conservative dynamic limits + kvcache cap + staged rollout. Next steps: metric guardrails, auto-throttle, test infra updates, safe defaults documentation.

liam (eng-runtime): PRs and dashboards will be linked in postmortem. draft PR link: https://git.internal/repo/contbatch/PR-4927

maya (oncall): Handing follow-up to @olivia. I'll finish incident log and customer notes. Thanks all.

incident-bot: Incident marked mitigated (2611112222) by olivia. Duration: 00:25:44. Add postmortem when ready.
~~~~

**Contains the answer:** no

**Note:** 

## 27. qst_0433 / dsid_735a380cd7484549a91a4de35e8919f4

**Question:** What is Redwood Inference's end-to-end process for rotating secrets and credentials used by production services (including emergency rotation)?

**Gold answer:** For planned rotation, the owning service team identifies the secret (Vault path) and **all consumers** via the Credential Dependencies inventory, confirms tier/cadence and access, then rotates using a repeatable pattern: preferably **dual-valid overlap** (generate new credential → write as a new Vault version without deleting old → deploy/update consumers to read latest and, if applicable, accept old+new → monitor auth/health for ≥30 minutes (≥60 for Tier 0) → disable/deprecate the old credential at the issuer → remove the old Vault version after the overlap window, default 7 days) or, if overlap isn't possible, a **cutover** (scheduled change window → change issuer-side credential → immediately update Vault → restart/redeploy all consumers → validate/rollback if needed). After any rotation, they complete the verification checklist (ensure all rollouts/reloads completed, monitor auth/dependency metrics, run critical canaries, confirm audit logs and that any break-glass access is revoked) and record the event in a change record.

For **emergency rotation** (suspected compromise/exposure/anomalies), an incident is opened and "emergency secret rotation" is declared (secret names/paths only), break-glass may be used via the approved workflow for **time-limited (60 min)** Tier 0/1 rotate access with full audit logging; the IC/Security/SRE prioritize and rotate **Tier 0 then Tier 1**, selecting dual-valid where possible or cutover otherwise, updating issuer + Vault and restarting/redeploying all consumers, pausing to reassess if impact worsens, recording exact timestamps, then revoking break-glass immediately and documenting rotated secrets/services plus any follow-up rotations (derived/cached tokens) in the incident timeline and post-incident summary for Security review.

**Facts:**
- For planned rotation, the owning service team identifies the secret (Vault path) and all consumers via the Credential Dependencies inventory.
- For planned rotation, the owning service team confirms tier and cadence and access before rotating.
- Preferred planned rotation method is dual-valid overlap: generate a new credential, write it as a new Vault version without deleting the old, deploy/update consumers to read the latest and if applicable accept both old and new, monitor authentication and service health for at least 30 minutes (at least 60 minutes for Tier 0), then disable or deprecate the old credential at the issuer, and remove the old Vault version after the overlap window (default 7 days).
- If overlap is not possible, planned rotation uses a cutover: schedule a change window, change the credential at the issuer, immediately update Vault, restart or redeploy all consumers, and validate with rollback if needed.
- After any rotation, the team completes a verification checklist that includes ensuring all rollouts/reloads completed, monitoring auth/dependency metrics, running critical canaries, confirming audit logs, and revoking any break-glass access.
- After any rotation, the rotation event is recorded in a change record.
- For emergency rotation (suspected compromise, exposure, or anomalies), an incident is opened and emergency secret rotation is declared using secret names/paths only.
- During emergency rotation, break-glass access may be used via the approved workflow for time-limited (60 minute) Tier 0/1 rotate access with full audit logging.
- During emergency rotation, IC/Security/SRE prioritize rotating Tier 0 then Tier 1.
- During emergency rotation, they use dual-valid overlap where possible or cutover otherwise, update the issuer and Vault, and restart/redeploy all consumers.
- During emergency rotation, they pause to reassess if impact worsens and record exact timestamps.
- After emergency rotation, break-glass access is revoked immediately and the rotated secrets/services and any follow-up rotations (derived/cached tokens) are documented in the incident timeline and post-incident summary for Security review.

**Expected documents:**
- Secret management standard (production)
- Break-glass and emergency access (production)
- Production secret rotation runbook
- Control plane credential dependencies (inventory)
- Emergency secret rotation during an incident
- Post-rotation verification checklist (production credentials)

**Document:**

~~~~
Secrets rotation & evidence automation playbook

Overview:
This playbook captures the operational procedures, automation recipes, and audit-evidence requirements for rotating and vaulting secrets at Redwood. It also documents how we export Vault/audit events to the SIEM, how RBAC v2 policies map to approver flows, and emergency (break-glass) steps.

Purpose and scope:
- Purpose: Reduce blast radius from credential compromise by enforcing automated rotation, short TTLs where possible, and deterministic evidence capture for compliance.
- Scope: All machine/service secrets managed in HashiCorp Vault (including transit-wrapped private keys), cloud provider service principals stored in Vault, long-lived API keys in approved vault paths, and vault agent caches used on-host. Excludes ephemeral developer local tokens not in Vault.

High-level lifecycle (policy summary):
- Ephemeral credentials: TTL <= 1 hour, created by short-lived role with mTLS or OIDC attachment.
- Service credentials: Rotate every 30 days by default; sensitivity-based exceptions (e.g., infra root creds) rotate every 7 days and require 2 approvers.
- Human API keys: Prohibited in production; must be scoped to nonprod and logged to named path that triggers rotation.
- Break-glass tokens: Single-purpose, timeboxed (max 4 hours), must be created via the emergency flow and logged with evidence.

RBAC v2 mapping to vault policies and approvals:
- RBAC groups are authoritative: infra-svc, platform-deploy, analytics-svc, security-ops, compliance.
- Mapping: Vault path policies attach to groups via role bindings. Approver tiers:
  * Tier 1 (automatic) — rotation tasks triggered by scheduler for low-sensitivity paths.
  * Tier 2 (manager approval) — for sensitive infra/service paths. Requires 1 approver from security-ops or platform-deploy.
  * Tier 3 (two approvers) — break-glass, root-level changes, or rotation of root service principals.
- Implementation note: Use our RBAC v2 service to generate a signed approval token which Vault consumes via a short-lived approle. Approval tokens are included in the rotation job invocation for auditability.

Automated rotation workflow (recommended):
1) Detection/Triggering:
   - Scheduled rotation job runs in k8s CronJob (rotation-controller) which queries the credential inventory for paths due for rotation.
   - Manual trigger via Confluence/GitHub workflow for ad-hoc rotations.
2) Preflight checks:
   - Check consumer list (from credential inventory) to ensure consumers can accept new credentials.
   - Ensure there is a rollback plan: create a standby credential using UUID tag (standby-<ts>).
3) Approvals:
   - If the path requires Tier 2/3, issuance of approval token via RBAC service required. Record approver IDs and approval timestamp.
4) Rotation step (example for an AWS IAM key stored in Vault):
   - Vault CLI: vault write aws/rotate-access-key name=<role-name> 
   - For custom integrations, call the provider API (aws iam create-access-key) and write secret into vault kv v2 mount with metadata: rotated_by, rotation_id, previous_version, consumers.
   - Post-rotate smoke tests: run a consumer integration test (sample call against staging endpoint) and mark success/failure.
5) Cleanup and commit:
   - Deactivate previous secret only after successful smoke. Tag previous version with archived=true and retention TTL for audit = 180 days.

Break-glass (emergency access) flow (operational):
- Goal: Provide immediate access while ensuring audit trail and timeboxing.
- Preconditions: Incident ticket created in Jira with P0 classification; security-ops lead on call.
- Steps:
  1) Create emergency session via emergency console (https://internal.emergency.redwood) which requires SSO MFA and a one-time justification text.
  2) System issues an ephemeral vault token (TTL 4h) scoped to minimal required path. Token is wrapped (response wrapping) and the wrapper token is stored in a WORM evidence bucket at s3://redwood-evidence/breakglass/<incident-id> with retention and immutability flag.
  3) Operator unwraps token client-side and performs required action. All Vault API calls during the emergency session are tagged with incident_id in metadata.
  4) After activity, operator files postmortem and a request to extend/retire any changed secrets. The emergency token is explicitly revoked.
- Quick commands (examples):
  # Request emergency token (internal API)
  curl -X POST https://internal.emergency.redwood/api/request-token -H "Authorization: Bearer $SSO_JWT" -d '{"incident_id":"INC-1234","justification":"recovery for data plane outage"}'

  # Unwrap (once received)
  vault unwrap <wrapper-token>

  # Revoke immediately when done
  vault token revoke <token-id>

Audit log schema (Vault -> SIEM)
- We ship a canonical audit schema to the SIEM. Minimal required fields (these must be present for each event):
  * audit.event_id (uuid)
  * audit.timestamp (ISO8601)
  * actor.principal (username or svc account)
  * actor.auth_method (approle/oidc/ldap)
  * action (e.g., kv.write, auth.login, sys.rotate, sys.unwrap)
  * resource.path (vault mount + path)
  * resource.version (kv v2 version where applicable)
  * result (success|failure)
  * request_id (vault request id / correlation id)
  * approver_ids (comma list) — if rotation included approval token
  * incident_id (optional) — if part of break-glass
- Additional fields for compliance: geo.ip, user_agent, caller_host, token_ttl_remaining.
- Storage policy: raw audit logs kept 365 days; parsed SIEM events indexed for 420 days.

SIEM export and useful queries (Splunk example):
- Export: syslog shipper runs on Vault node -> Filebeat -> Kafka -> SIEM ingestion. Use structured JSON to avoid parsing ambiguity.
- Example Splunk query: find all unwraps in the last 24h
  index=vault_audit action=sys.unwrap | stats count by actor.principal, resource.path, result | where count>0
- Find rotations that failed smoke tests in last 7 days:
  index=vault_audit action=sys.rotate OR action=integration.rotate | search result=failure | table _time, audit.event_id, actor.principal, resource.path, request_id
- Query for emergency tokens used longer than 4 hours (indicates policy violation):
  index=vault_audit event_type=token_activity | where token_request_ttl > 4h AND incident_id=* | table _time, actor.principal, token_id, token_request_ttl

Evidence automation steps (how to capture and retain):
1) On any rotation (automated or manual) output a compact evidence bundle: rotation_id.json containing: {rotation_id, path, rotated_by, approvers, smoke_result, before_version, after_version, artifacts: [s3 paths]}. This file should be written to s3://redwood-evidence/rotations/<year>/<rotation_id>.json and checksum recorded in the SIEM event.
2) For break-glass events write: breakglass-<incident-id>.tar.gz containing: vault-audit-slice.log, wrapper-token-metadata.json, operator-activity.log. Upload to WORM bucket with immutability flag and attach to Jira incident.
3) Automation components:
   - rotation-controller writes evidence bundle after successful rotate
   - evidence-uploader service verifies checksums and posts a signed manifest to SIEM (index:vault_evidence_manifest)
   - retention automation marks archives for legal hold based on incident tags

Operational playbook checklist (short):
- [ ] Confirm credential inventory entry exists and lists consumers
- [ ] Confirm smoke test coverage and run smoke pre-rotate
- [ ] If required, obtain approval token and attach to rotation job
- [ ] Rotate secret and run post-rotate smoke tests
- [ ] Publish evidence bundle to WORM bucket and record manifest in SIEM
- [ ] Update inventory with new version and archive previous version

Troubleshooting notes / common gotchas:
- Consumer regression: fallback plan is to re-activate previous version (standby token) and open rollback ticket immediately.
- Wrapped tokens mis-unwrapped: wrapper tokens are single-use. If the operator loses the wrapper, escalate to security-ops for token reissue; ensure incident logs and justification.
- SIEM parsing gaps: ensure Filebeat JSON codec is configured with kv_v2 and no multiline squash for Vault JSON.

Open questions / things to finalize (TODOs):
- Decide canonical TTL for Tier 2 service accounts (30d vs 14d) — input from platform required (TODO: tag platform-deploy).
- Finalize the RBAC v2 approval token format and signing key rotation cadence (security-ops).
- Determine if we can reduce raw audit retention to 180 days for cost savings while preserving compliance via evidence bundles.

References and links:
- Confluence: Vault Policy Index (linked above)
- Jira: JIRA-SEC-2345 for RBAC v2 implementation epic
- Infra PR: github.com/redwood-inference/infra PR #981 (rotation-controller changes)

Notes to reviewers:
- This is intended as a working playbook and reference for runbook automation; expect iterative updates as RBAC v2 lands and the approval-token flow is standardized. Some command examples assume operator access to the internal emergency console and to vault CLI with the proper environment variables (VAULT_ADDR, VAULT_TOKEN).

---
Author: Lena Ortiz (security)
Last review: 2025-11-20 by Sanjay Patel

~~~~

**Contains the answer:** conflict

**Note:** 

## 28. qst_0184 / dsid_57d59f35a6c74ded9200b73fa09cdb7b

**Question:** When is the 60 to 90 minute technical deep dive scheduled with the healthcare client about running model serving inside their own isolated network, and what is the time window in Pacific time?

**Gold answer:** The 60-90 minute technical deep dive (private hosting architecture review) is scheduled for Tuesday, October 24, 2028, from 10:00 to 11:15 AM Pacific Time.

**Facts:**
- The 60 to 90 minute technical deep dive is scheduled for Tuesday, October 24, 2028.
- The technical deep dive is scheduled from 10:00 AM to 11:15 AM Pacific Time.

**Expected documents:**
- CytoHealth — schedule private hosting architecture review

**Document:**

~~~~
Next steps & network/air-gap details — CedarCare Private Deployment

['From: Sergio Alvarez <sergio.alvarez@redwood.com>
To: Albert Kim <albert.kim@cedarcare.com>
Cc: Monica Patel <monica.patel@redwood.com>, Vanessa Ortiz <vanessa.ortiz@redwood.com>
Date: Sun, 12 Jul 2026 15:12:00 -0700
Subject: Next steps & network/air-gap details — CedarCare Private Deployment

Hi Albert — thanks again for carving out time today. Quick recap from our discovery and a proposed set of next steps so we can line up the technical deep-dive with your network team.

Top pain points you shared
- Data residency and regulatory constraint: logs and PHI must remain on-prem and be purged per retention schedule.
- Air-gapped / limited egress: no general internet egress from the inference cluster; only approved outbound endpoints during maintenance windows.
- Long change windows and strict change control: any software install needs formal CAB approval and a defined rollback plan.
- Performance predictability: 99th percentile latency targets for charting/triage workloads.

Goals we agreed on
- Private deployment inside CedarCare VPC or fully air-gapped on-prem appliance depending on security signoff.
- Integration with your KMS/HSM for key management and customer-controlled encryption at rest.
- A technical deep-dive with your networkops + our solutions engineer to validate firewall rules, NAT/peering options, and data flows.

Immediate asks from our side
1) Can you share a network diagram (VLANs, firewalls, egress proxies) and the document your security team uses for third-party deployments?
2) Confirm whether outbound access to a few specific Redwood endpoints (for metrics and optional model pulls) is permitted, or whether you need a fully offline install.
3) Preferred windows for a 60–90 minute technical deep-dive (we suggested 2026-07-15 morning PT below).

Attachments: redwood-private-networking-checklist.pdf (network port list, cert instructions, sample ACLs).

Proposed next steps
- Send the checklist and an offline install brief (attached).
- Schedule the deep-dive with networkops and procurement to discuss lead times and procurement requirements.
- If air-gapped install is required, we’ll provide an offline bundle and a runbook for CAB.

Thanks — I’ll follow up with a calendar invite once I have your availability and the network diagram.

— Sergio Alvarez
Account Executive | Redwood Inference
sergio.alvarez@redwood.com | +1 (415) 555-0198
redwood.com
', "From: Albert Kim <albert.kim@cedarcare.com>
To: Sergio Alvarez <sergio.alvarez@redwood.com>
Cc: IT Network Team <networkops@cedarcare.com>, Procurement <procurement@cedarcare.com>
Date: Sun, 12 Jul 2026 17:05:00 -0700
Subject: Re: Next steps & network/air-gap details — CedarCare Private Deployment

Sergio — thanks for the clear recap. This matches our notes from today.

Clarifications from our side:
- We do need data to stay in-region and have strict controls on PHI. Any persistent logs or metrics that could contain identifiers must be configurable to stay on-prem.
- For initial evaluation we can allow outbound to a tightly controlled set of endpoints (we'll validate the FQDN/IPs), but production must support an air-gapped option.
- KMS: we use an HSM-backed KMS (Thales). We'll need to understand certificate exchange and key rotation procedures.

I've attached our internal network requirements doc (cedarcare-internal-network-requirements.docx) and looped in networkops and procurement to this thread. They'll review and propose time slots for the technical meeting.

Can you also send an estimated lead time for an air-gapped delivery and a ballpark professional services estimate for the initial integration? Procurement will need those figures to start the internal approval.

Thanks,
Albert
Albert Kim
Director, Digital Platform | CedarCare Health
albert.kim@cedarcare.com
", 'From: Monica Patel <monica.patel@redwood.com>
To: Albert Kim <albert.kim@cedarcare.com>, Sergio Alvarez <sergio.alvarez@redwood.com>
Cc: Vanessa Ortiz <vanessa.ortiz@redwood.com>
Date: Mon, 13 Jul 2026 09:30:00 -0700
Subject: Re: Next steps & network/air-gap details — CedarCare Private Deployment

Hi Albert — Monica from Solutions Engineering here. Appreciate the details — adding some technical context so networkops has a starting checklist.

High-level network/ops notes (for the deep-dive):
- Preferred: VPC-deployed private endpoint model (peered VPC with restricted routing). Typical ports: 443 (TLS) outbound to allow model pulls/metrics; 22 only for controlled support windows (jumpbox).
- Air-gapped option: we provide an "offline bundle" (container images + model artifacts + install playbook). Requires the following from your infra team: an appliance host with 1 Gbps NIC, 2 TB free for model artifacts (depending on model family), and an approved SAN for persistent KV cache.
- KMS/HSM: we support PKCS#11-backed HSM integration and can do offline key exchange. Need to confirm Thales model for exact steps.
- Metrics & telemetry: we can limit telemetry to an internal push to a customer-hosted metrics endpoint; nothing leaves your network unless explicitly allowed.

Attachments: private-deploy-offline-instructions.txt (offline bundle checklist and CAB runbook).

Available slots for a 60–90 minute technical deep-dive (PT):
- Thu 2026-07-15 09:00–10:30
- Thu 2026-07-15 13:00–14:30
- Fri 2026-07-16 10:00–11:30

I\'ve also created a tentative calendar link for the meeting: https://cal.com/redwood/tech-deep-dive-cedarcare — pick a slot and I\'ll send the invite.

Quick note on timelines: an air-gapped delivery (offline bundle + on-site install by our services team) is typically 4–6 weeks from signed SOW, assuming hardware is provisioned. Ballpark PS estimate: $45k–90k depending on scope (integration, CAB support, onsite). We can tighten after the deep-dive.

Happy to join the technical call and cover install/runbook details.

— Monica Patel
Solutions Engineer | Redwood Inference
monica.patel@redwood.com
', 'From: Albert Kim <albert.kim@cedarcare.com>
To: Sergio Alvarez <sergio.alvarez@redwood.com>, Monica Patel <monica.patel@redwood.com>
Cc: IT Network Team <networkops@cedarcare.com>, Procurement <procurement@cedarcare.com>
Date: Mon, 13 Jul 2026 15:10:00 -0700
Subject: Re: Next steps & network/air-gap details — CedarCare Private Deployment

Thanks Monica/Sergio — that is very helpful.

Networkops and procurement are aligned to join the deep-dive. Procurement asked for the PS ballpark as you noted and a formal SOW/quote after the technical call.

We can do Thu 2026-07-15 13:00–14:30 PT. I will invite networkops (networkops@cedarcare.com) and procurement (procurement@cedarcare.com) and add our security lead. For the meeting please have:
- A short slide (2–3) summarizing the air-gapped install flow and CAB steps.
- The list of required firewall rules and any sample ip/FQDNs we should pre-approve.
- The offline bundle runbook and an estimated lead time.

I will also send an initial DocuSign placeholder once we have internal alignment (link below).

Forwarded message below for internal context:

> On Sun, Jul 12, 2026 at 15:12, Sergio Alvarez <sergio.alvarez@redwood.com> wrote:
> > Hi Albert — thanks again for carving out time today. Quick recap from our discovery and a proposed set of next steps so we can line up the technical deep-dive with your network team.
> > ...

See you on Thursday — Albert.

Albert Kim
Director, Digital Platform | CedarCare Health
']
~~~~

**Contains the answer:** no

**Note:** 

## 29. qst_0053 / dsid_0f7de237f25e42c98c53c0924606161d

**Question:** What metric label allowlist and caps did the SRE team decide for v1 shadow traffic metrics to prevent high-cardinality issues (including limits for route and experiment labels)?

**Gold answer:** For v1 shadow traffic *metrics* (time-series), the team set this metric-label allowlist:

**A) Always allowed (low-cardinality):** deployment_mode, region, model_id, quant_profile, rubric_version, metric_name (from a fixed bundle), variant (control|shadow), outcome_class.

**B) Allowed only with guardrails (capped/bucketed):**
- route_id: only top **50 routes per tenant per day**, otherwise route_id="__other__" (and can be dropped entirely under cardinality protection mode)
- rollout_id: limited to active rollouts
- experiment_id: max **10 active experiments per tenant**, otherwise experiment_id="__inactive__"
- prompt_tokens_bucket: coarse buckets.

**C) Explicitly forbidden as metric labels (event-only):** tenant/customer identifiers, request_fingerprint/request_id/trace_id, prompt_id/prompt_hash, headers/custom tags, raw error strings, and model_version/build IDs.

**Facts:**
- For v1 shadow traffic time-series metrics, the SRE team defined a metric-label allowlist to prevent high-cardinality issues.
- Always-allowed low-cardinality labels were: deployment_mode, region, model_id, quant_profile, rubric_version, metric_name (from a fixed bundle), variant (control or shadow), and outcome_class.
- route_id was allowed only with guardrails: keep only the top 50 routes per tenant per day, otherwise set route_id to __other__ (and route_id can be dropped entirely under cardinality protection mode).
- rollout_id was allowed only with guardrails: limited to active rollouts.
- experiment_id was allowed only with guardrails: maximum 10 active experiments per tenant, otherwise set experiment_id to __inactive__.
- prompt_tokens_bucket was allowed only with guardrails: use coarse buckets.
- Explicitly forbidden as metric labels (event-only) were: tenant or customer identifiers, request_fingerprint/request_id/trace_id, prompt_id/prompt_hash, headers or custom tags, raw error strings, and model_version/build IDs.

**Expected documents:**
- eng-sre

**Document:**

~~~~
ADR: Shadow Traffic Telemetry Data Model + Cardinality Guardrails (v1)

## Status
**Accepted** (v1 for Beta + GA). Any changes to required fields or dimension allowlists require Observability + SRE review.

## Context
Shadow traffic duplicates a sampled subset of production requests to one or more shadow variants (model/version/quantization/prompt/routing policy) and evaluates outputs asynchronously. We need:
- Reliable pairing of control + shadow responses for quality deltas.
- Enough dimensions to power Console drilldowns and regression alerts.
- Strict controls to prevent high-cardinality blowups in metrics, logs, and analytics tables.

This ADR defines the event schemas emitted by the data plane and scoring pipeline, the required dimensions (tags/labels) permitted for aggregation, and enforcement rules.

## Decision
We will emit **two canonical telemetry event types** for shadow traffic in v1:
1) `shadow.pair.v1` — a single “pair summary” event that represents one mirrored request and its outcomes (control + shadow). This event is the backbone for latency/cost deltas, routing health, and join keys for scoring.
2) `shadow.score.v1` — a scoring result event for a pair/variant/rubric-version, containing a **bounded, allowlisted** set of quality metrics.

We explicitly **separate artifacts (prompt/response content)** from telemetry events. Telemetry carries **references** only (content is handled by the redaction/retention pipeline; see related policy page).

We will enforce:
- A **dimension allowlist** for aggregation labels.
- **Hard limits** on value length and uniqueness per window.
- An explicit ban on free-form tags (e.g., customer-provided metadata, prompt IDs) as metric labels.

## Goals / Non-goals
### Goals
- Power Console “Shadow Experiments” views: aggregate deltas with filters, confidence intervals, example sampling.
- Support SRE alerting for missing/lagging scoring and shadow path failures.
- Work across Hosted, Dedicated, and Private deployments with consistent fields.

### Non-goals (v1)
- Arbitrary ad-hoc breakdowns on customer-provided metadata.
- Storing raw prompts/responses in the telemetry system.
- Perfect one-to-one parity with every existing inference event field (we intentionally keep this minimal).

## Event Types
### 1) `shadow.pair.v1` (emitted by routing/data plane)
**When emitted:** once per mirrored request per shadow target, when the shadow attempt is finished (success, timeout, dropped, etc.).

**Primary uses:** pairing, routing health, overhead measurement, join key for scoring.

**Required identifiers**
- `pair_id` — stable identifier for this control+shadow comparison unit.
- `req_fp` — deterministic request fingerprint (HMAC-based; used for bucketing/variance control). Not used as a metric label.

**Schema (logical; serialized as a flat event payload)**
Fields marked (L) are allowed as metric labels. (F) are allowed as filters in analytics tables/Console queries but must NOT be exported as metric labels.

- `event_name`: "shadow.pair.v1" (required)
- `event_ts`: RFC3339 timestamp (required)
- `tenant_id` (L, required) — Redwood tenant/workspace ID (internal UUID)
- `deployment_mode` (L, required) — one of: `hosted`, `dedicated`, `private`
- `region` (L, required) — canonical region code (e.g., `us-east-1`, `eu-west-1`)
- `route_id` (L, required) — stable route identifier (NOT raw path). Cardinality bounded by control plane.
- `request_type` (L, required) — `chat`, `completions`, `embeddings`, `rerank`
- `streaming` (L, required) — `true|false`
- `experiment_id` (L, required) — shadow experiment identifier (UUID). For “route-level shadow policy without experiment UI”, use a generated ID owned by control plane.
- `control_variant_id` (L, required) — stable string ID (e.g., `control` or rollout variant key)
- `shadow_variant_id` (L, required) — stable variant key (e.g., `candidate-a`)
- `control_model_id` (L, required) — Redwood model identifier (catalog ID)
- `shadow_model_id` (L, required) — Redwood model identifier
- `control_model_build` (F, optional) — internal build/version string; allowed in analytics only
- `shadow_model_build` (F, optional) — internal build/version string; allowed in analytics only
- `pair_id` (F, required) — derived from (`experiment_id`, `shadow_variant_id`, `req_fp`, `day_bucket`) to cap long-term uniqueness
- `req_fp` (F, required) — HMAC(tenant_secret, normalized_request_fields)
- `shadow_dispatch_outcome` (L, required) — `mirrored`, `skipped_sampling`, `dropped_circuit_open`, `dropped_backpressure`, `disabled_policy`, `invalid_request`
- `shadow_result_outcome` (L, required) — `ok`, `timeout`, `error`, `cancelled_stream`, `rate_limited`
- `control_result_outcome` (L, required) — `ok`, `timeout`, `error`, `rate_limited`
- `shadow_http_status_family` (L, optional) — `2xx|4xx|5xx` (only when applicable)
- `control_http_status_family` (L, optional) — `2xx|4xx|5xx`
- `shadow_latency_ms` (required)
- `control_latency_ms` (required)
- `shadow_tokens_in` (optional)
- `shadow_tokens_out` (optional)
- `control_tokens_in` (optional)
- `control_tokens_out` (optional)
- `shadow_cost_microusd` (optional)
- `control_cost_microusd` (optional)
- `artifact_ref` (F, optional) — opaque reference to redacted artifact bundle (prompt/response) stored elsewhere; not a label
- `trace_id` (F, optional) — internal tracing id; not a label

**Notes**
- `pair_id` and `req_fp` are present for joins/debugging but are treated as **high cardinality** and never exported as Prometheus/metrics labels.
- `*_model_build` is explicitly filter-only; we do not allow it as a label until we prove bounded cardinality across tenants.

### 2) `shadow.score.v1` (emitted by scoring workers)
**When emitted:** when a scoring job finishes for a given (`pair_id`, `shadow_variant_id`, `rubric_version`).

**Primary uses:** quality deltas, alerting, confidence interval rollups.

**Schema**
- `event_name`: "shadow.score.v1" (required)
- `event_ts`: RFC3339 timestamp (required)
- `tenant_id` (L, required)
- `deployment_mode` (L, required)
- `region` (L, required)
- `route_id` (L, required)
- `request_type` (L, required)
- `experiment_id` (L, required)
- `control_variant_id` (L, required)
- `shadow_variant_id` (L, required)
- `pair_id` (F, required)
- `rubric_id` (L, required) — stable rubric name (e.g., `quality-v1`)
- `rubric_version` (L, required) — semver-like string (e.g., `1.2.0`)
- `scoring_outcome` (L, required) — `ok`, `skipped_no_artifact`, `error_transient`, `error_permanent`, `timeout`
- `scoring_latency_ms` (required)
- `scoring_queue_lag_ms` (required)
- `metrics` (required; flattened keys, see below)

**Metric payload: bounded + allowlisted**
We will only emit a predefined set of keys. Keys not in the allowlist are dropped (and counted via an internal “dropped_keys” counter).

Allowed keys (v1):
- `format_adherence.pass` (0|1)
- `format_adherence.fail` (0|1)
- `safety.refusal` (0|1)
- `safety.policy_violation` (0|1)
- `instruction_following.score` (0.0–1.0)
- `groundedness.proxy_score` (0.0–1.0) [if enabled for the route]
- `output.empty` (0|1)
- `output.too_long` (0|1)

We intentionally prefer **few, stable** metrics for v1. Any expansion requires a cardinality and cost review.

## Dimension Allowlist (Labels) and Cardinality Limits
### Label allowlist (applies to metrics + dashboards)
Only the following fields may be used as labels in time-series metrics:
- `tenant_id`
- `deployment_mode`
- `region`
- `route_id`
- `request_type`
- `streaming`
- `experiment_id`
- `control_variant_id`
- `shadow_variant_id`
- `control_model_id`
- `shadow_model_id`
- `shadow_dispatch_outcome`
- `shadow_result_outcome`
- `control_result_outcome`
- `scoring_outcome`
- `rubric_id`
- `rubric_version`

Explicitly forbidden labels:
- `pair_id`, `req_fp`, `trace_id`, request IDs, user IDs, session IDs
- raw prompts/responses or any derived “prompt hash” supplied by customers
- customer-provided metadata headers/kv pairs (unless promoted by Redwood into an allowlisted, bounded enum)
- `*_model_build` (filter-only)

### Cardinality budgets (guardrails)
We set budgets as *active series per tenant per region* (rolling 1h window):
- **Target:** ≤ 5,000 active series
- **Hard limit:** 20,000 active series (beyond this, the exporter will drop least-important label combinations and emit `shadow.telemetry.dropped_series_total`)

Rationale: quality dashboards need several breakdowns (route, variant, rubric), but per-request identifiers and freeform metadata would multiply series count uncontrollably.

### Value constraints
For any label value:
- Max length: 64 characters (truncate + append `~`)
- Allowed charset: `[a-zA-Z0-9._:-]` (others normalized to `_`)
- Max distinct values per label per tenant per 10 minutes:
  - `experiment_id`: 50
  - `route_id`: 500
  - `shadow_variant_id`: 20
  - `rubric_version`: 20
  - `*_model_id`: 200

If a limit is exceeded:
- Metrics path: value is mapped to `_other` and `shadow.telemetry.cardinality_limit_hit_total{label_name=...}` is incremented.
- Analytics path: event is still stored, but high-cardinality fields remain filter-only (no new metric series created).

## Joining, De-duplication, and Idempotency
- `pair_id` is the join key between `shadow.pair.v1` and `shadow.score.v1`.
- Scoring workers must be idempotent on (`pair_id`, `shadow_variant_id`, `rubric_version`). Retries overwrite the existing row in analytics storage; metric increments are emitted only once per key (dedupe cache of 24h).

## Examples
### Example: `shadow.pair.v1` (redacted)
```
event_name=shadow.pair.v1
event_ts=2026-02-08T19:22:14.182Z
tenant_id=ten_8f2c...
deployment_mode=dedicated
region=us-east-1
route_id=rt_2a91...
request_type=chat
streaming=true
experiment_id=exp_41dd...
control_variant_id=control
shadow_variant_id=candidate-a
control_model_id=rw-mistral-7b-instruct
shadow_model_id=rw-mistral-7b-instruct
shadow_dispatch_outcome=mirrored
shadow_result_outcome=ok
control_result_outcome=ok
shadow_latency_ms=812
control_latency_ms=764
shadow_tokens_in=312
shadow_tokens_out=196
control_tokens_in=312
control_tokens_out=201
pair_id=pair_0c7b...
req_fp=fp_9b1f...
artifact_ref=art_7c11...
```

### Example: `shadow.score.v1`
```
event_name=shadow.score.v1
event_ts=2026-02-08T19:22:27.944Z
tenant_id=ten_8f2c...
deployment_mode=dedicated
region=us-east-1
route_id=rt_2a91...
request_type=chat
experiment_id=exp_41dd...
control_variant_id=control
shadow_variant_id=candidate-a
pair_id=pair_0c7b...
rubric_id=quality-v1
rubric_version=1.2.0
scoring_outcome=ok
scoring_latency_ms=1298
scoring_queue_lag_ms=10422
format_adherence.pass=1
safety.refusal=0
instruction_following.score=0.83
output.empty=0
```

## Implementation Guidance (to prevent metric blowups)
1) **Never promote freeform metadata to labels.** If a product feature needs segmentation (e.g., "plan=tier"), create a bounded enum in the control plane and emit a single allowlisted label (e.g., `traffic_tier=free|pro|enterprise`).
2) **Prefer event fields over labels.** If the field is useful for drilldown but not time-series, keep it filter-only in analytics storage.
3) **Use stable IDs, not names.** Emit `route_id` rather than raw URL path; emit `model_id` rather than model display name.
4) **Keep rubric versions stable and low-frequency.** Rubric version bumps should be deliberate releases, not per-experiment tweaks.
5) **Do not emit per-example metrics as separate time series.** Example-level debugging happens via sampled artifacts and Console example drilldowns, not metrics.

## Consequences
### Positive
- Predictable series cardinality and controllable metrics spend.
- Clean joins for quality scoring without leaking sensitive content.
- Consistent fields across Hosted/Dedicated/Private.

### Tradeoffs
- Reduced flexibility for customers to slice metrics on arbitrary metadata.
- Some debugging requires analytics queries (filter-only fields) instead of dashboards.

## Rollout / Migration Plan
- Beta: emit both events behind feature flags; validate series counts on internal dogfood tenants.
- Enforce allowlist at the metrics exporter boundary first (drop/other mapping).
- After 2 weeks of stable operation: enforce allowlist earlier in ingestion (reject/normalize), and add automated tests for schema compliance.

## Open Questions (tracked separately)
- Whether `*_model_build` can safely become a label for limited internal tenants only.
- Whether we need a third event for "shadow.dispatch" to measure enqueue vs execution gaps independently.

## Owners
- Telemetry ingestion + analytics storage: **Nadia Rahman**, **Caleb Johnson**
- Metrics exporter + cardinality enforcement: **Allison Grant**
- Scoring event emission + rubric allowlist: **Jonas Weber**
- SRE guardrails/alerts: **Sean Gallagher**

~~~~

**Contains the answer:** conflict

**Note:** 

## 30. qst_0456 / dsid_3721bde42abf48e5ba2c4b08ac559820

**Question:** What time was the fantasy football mock draft scheduled for, and which time zone was it in?

**Gold answer:** The mock draft was scheduled for 8:00 PM Pacific Standard Time (PST).

**Facts:**
- The fantasy football mock draft was scheduled for 8:00 PM.
- The scheduled time was in Pacific Standard Time (PST).

**Expected documents:**
- sports

**Document:**

~~~~
random

Alex: OK this is peak chaos — my mouthguard flew off during the overtime scramble and landed in the communal nacho tray. anyone got tongs? 😅
Maria: omg 😂 bring a new one or we’ll just declare it a sacrifice to the fantasy gods
Raj: also — drafting late tonight. who’s in for a last-minute swap reminder? draft at 7pm PT, right? @Jamie
Jamie: yup 7pm. i can host a 10min pre-draft trash talk sesh in the kitchen. coffee + chili? :coffee: :chili_pepper:
Alex: i'll be there with a spare mouthguard (maybe sanitized?) and a bag of chips. also up for swaps, need a WR or a TE
Raj: offering Chase for my Ekeler straight up? thinking of punting RB depth for WR upside
Maria: no way i'm letting Chase go. also, please no Ekeler trades without a spreadsheet and at least 3 witnesses 😬
Jamie: vote: keep or trade? react with :thumbsup: to keep, :thumbsdown: to trade. gonna count reactions after lunch
ops-bot: Reminder: Fantasy draft tonight at 19:00 PT. Link: https://fantasy.example.com/room/2323 — Join 10 min early for lineup prep
Alex: low-key nervous about the draft order — i always freeze on round 3 picks. any quick tips?
Maria: pre-rank top 20 so you don't overthink. also set an alert for pick timer. and eat beforehand (nachos are optional) :grin:
Raj: also reminder — if anyone trades during the draft channel, ping #support to log it for the league. we had a silent swap last season and i still forgive no one
Jamie: ok see y'all at 6:50 for pre-draft banter. and Alex: save a chip from the nacho tray for posterity (or for science)
Alex: will sacrifice the chip to the fantasy gods. may their RNG be merciful. :pray:
~~~~

**Contains the answer:** no

**Note:** 
