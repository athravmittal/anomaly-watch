# ML pipeline and evaluation

## Data provenance

The supplied deck identifies CERT Insider Threat as the intended dataset, but no CERT CSVs accompanied it. Demo generation produces deterministic synthetic events for 12 users across 60 dates, including a small number of unusual sessions. Only events are generated; scores, attention, losses, evaluation metrics and experiment results are computed by actual models.

CERT releases differ. Adapters inspect supplied columns, accept aliases or explicit `fieldMap`, and infer source type from filenames. Optional LDAP joins department metadata. Unknown labels remain null. Numeric `label` / `ground_truth` columns, when explicitly supplied for a synthetic fixture or joined upstream annotation, remain session metadata and never enter input tensors. Release-specific CERT answer-file joining is an external preparation step: verify user/date/record alignment before supplying labels. With no labels, classification metrics are unavailable.

## Normalization and sessionization

CSV chunks contain at most 10,000 records. Normalize fields, parse timestamps, convert the configured source timezone to UTC, reject invalid users/timestamps, and stage deduplicated events in SQLite. Invalid-record reports contain filename, row estimate and reason, capped at 100 examples. Event timestamps without offsets use the configured source timezone; ambiguous/nonexistent local times are rejected.

SQLite orders records by user and timestamp. A new session begins at a user change, an explicit logoff boundary, or an inactivity gap greater than the configurable window (default 60 minutes). The demo uses explicit per-user daily sessions. Real ingested session IDs hash dataset identity, user and session start to avoid cross-upload collisions.

Long sessions become contiguous non-overlapping windows (default length 24); no events are silently truncated. Padding masks exclude padded positions from loss and evidence. Window reconstruction errors are aggregated back to the original session, weighted by valid elements.

## Features

The common representation includes sine/cosine time-of-day and weekday, weekend, log event volume, log byte volume, external activity, log session duration, resource novelty against user training history, deviation from usual hours, event-type frequency and one-hot event type. Missing nonessential numeric values become zero and unknown categories use Other. Device/resource identity contributes through training-only resource sets rather than leakage-prone test-fitted vocabularies. Known event types have fixed encodings.

Normalization statistics and user baselines are fitted only on the normal/unlabelled training partition. Known positive-labelled training sessions are excluded from reconstruction training. Unlabelled training can contain contamination; this remains a research limitation. Labels are not model features or inference inputs.

## Three distinct architectures

- **LSTM:** packed-sequence encoder produces a latent state; an LSTM decoder reconstructs the sequence from that state.
- **Transformer:** feature embedding and sinusoidal position encoding feed a masked Transformer encoder. A pooled, compressed latent state becomes decoder memory; positional queries reconstruct events through a Transformer decoder.
- **Hybrid:** an LSTM encoder feeds masked learned attention. Its weighted context drives an LSTM decoder. Attention is extracted separately from reconstruction importance.

All share feature processing, split membership, sequence length, epoch count, optimizer choice, batch size, hidden size, layers, dropout, learning rate, seeds and masked MSE loss. Their parameter counts and actual training times can differ. Training jobs perform genuine forward/backward optimization, gradient clipping and artifact persistence. The UI’s progress updates come from completed epochs.

## Scoring

Let `E` be mean squared reconstruction error over all valid events and features. Let `Q95` be the 95th percentile of normal/unlabelled validation session errors. Store `c = max((2/3) * Q95, 1e-8)` with the version. Normalize with:

`score = E / (E + c)`

Thus zero reconstruction error maps to zero, finite errors remain below one, and the normal-validation 95th percentile maps to 0.60. Scores are relative to a fitted model/dataset, not probabilities of malicious intent. Older development versions used an exponential mapping and preserve that provenance through the absence of `scoreMapping`; new versions explicitly store `scoreMapping=ratio-v1`. History is not rewritten.

The dashboard defaults to 0.60 and lets analysts explore a threshold. Model evaluation uses a validation-selected threshold maximizing F1 on labelled validation sessions, with the higher threshold winning ties. If validation lacks both classes, the fallback is 0.60. Test data never selects thresholds or normalizers.

## Evaluation protocol

Group sessions by UTC date and split dates chronologically 60% / 20% / 20%. Every date belongs wholly to one partition. Related events/windows from a session stay together. Sessions are assigned by start day; an explicit boundary guard excludes training/validation sessions that span the next split cutoff so overlapping long sessions cannot leak across partitions. Training needs at least five distinct dates and ten eligible normal/unlabelled training sessions. The demo has 36 training, 12 validation and 12 test dates.

F1 is primary. Evaluation also stores precision, recall, confusion matrix, FPR, ROC-AUC, average precision (reported as PR-AUC), precision-recall curve points, loss history, measured training seconds and batched CPU inference milliseconds per session. Inference latency is an amortized local batch measurement, not an end-to-end production SLA. ROC-AUC and PR-AUC are null when both labelled classes are unavailable. Unlabelled test sets show unavailable classification metrics.

Dashboard FPR is separately defined at the current slider threshold as **FP / (FP + TN)** among ground-truth normal scored sessions in the active dataset. It is not the dismissed-alert ratio and is not necessarily the model’s held-out test FPR. No label denominator produces an unavailable value.

## Explanations

Rank per-event and per-feature reconstruction errors. Compare observed event volumes, user activity hours and resource novelty with training baselines, and inspect the actual order of file-copy and external-transfer events. Generate explanations from these values using readable templates. The hybrid additionally returns masked attention weights normalized across a full session. Attention and reconstruction importance have distinct tooltips. Evidence describes deviations and contributing events, without assigning intent or automatically enforcing a decision.

## Transfer and cold-start experiments

Sort user IDs and split them into disjoint source and target halves. Use calendar day 20 as the target onboarding point. Pretrain on source sessions ending strictly before that onboarding point, excluding known positive labels. Fit the shared feature representation on those source sessions only. Hold target sessions starting on or after 20 full history days following onboarding (calendar day 40) as the common test cohort. Thus source pretraining is available before all three target-history conditions.

For each day 5, 10 and 20 after onboarding, select target history beginning at onboarding and ending strictly before that cutoff and divide its dates chronologically into target-training and target-validation subsets. Compare:

1. A randomly initialized architecture trained on that target history.
2. The source model’s full `state_dict` transferred into the same architecture, freezing the encoder and fine-tuning the remaining parameters on the same target history.

Both conditions share source-fitted preprocessing, seed, architecture dimensions, optimization settings, target training/validation sessions and the common held-out target test cohort. Each condition calibrates its score scale and threshold from its own validation reconstruction errors. Store source/target users, dates, configuration, losses, sample counts and measured metrics. The results do not imply transfer is better; inspect the measured differences. These are single-seed experiments by default, without confidence intervals. Repeat seeds and validate on the real release before making a research claim.

The stored `protocol=calendar-causal-v2` identifies this timeline. Early development experiment records without that protocol used a common calendar-day-20 test cohort; they are retained as history and should not be used as evidence for this final causal protocol.
