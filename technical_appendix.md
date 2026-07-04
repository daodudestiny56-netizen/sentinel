# Technical Appendix: Project Sentinel Prototype

This appendix details the methodology, assumptions, and architectural choices underpinning the Project Sentinel prototype. It is intended to accompany the primary business case document.

## 1. Data Synthesis Methodology

To demonstrate the risk-scoring and spares-linkage logic without requiring live connection to DCP historian systems, the prototype relies on a synthetic 90-day time-series dataset (`sentinel_historian_data.csv`).

**Assumptions & Grounding:**
The generated data represents hourly readings for three distinct asset classes, bounded by realistic industrial operating parameters:
- **Raw Mill Bearing (Obajana):** Baseline vibration ~3.0 mm/s, baseline temperature ~50°C.
- **Kiln Main Drive (Ibese):** Baseline motor current ~350 A, baseline temperature ~60°C.
- **Coal Mill (Gboko):** Baseline vibration ~4.0 mm/s, baseline temperature ~70°C.

**Degradation Simulation:**
Early-warning systems require gradual, detectable drift rather than sudden catastrophic failure. The synthetic data injects realistic "degradation curves" (exponential or linear drift) over 7 to 15-day windows. For instance, the kiln drive simulates increasing mechanical resistance by drifting motor current upwards over 15 days before crossing a critical failure threshold. Gaussian noise is applied throughout to mimic imperfect sensor readings.

*Note: This approach aligns with the "Statement of Assumptions and Data Limitations"; all synthetic curves are illustrative samples across plants and do not represent actual historical failures at Obajana, Ibese, or Gboko.*

## 2. Risk-Scoring Engine

The prototype deliberately avoids "black-box" machine learning (such as deep neural networks) in favor of a highly transparent, rules-based statistical engine (`risk_model.py`).

**Why Explainability Matters:**
Plant engineers must trust the system to authorize physical inspections or downtime. A model that simply outputs "85% failure probability" is less actionable than one that explicitly states the driving factor.

**Methodology:**
1. **Baselines:** The model establishes a static 14-day historical baseline (mean) for each metric per asset.
2. **Deviation Scoring:** For every subsequent day, the system calculates the percentage deviation of the current reading against the baseline.
3. **Risk Tiering:**
   - **Normal (0-49):** Minimal deviation.
   - **Watch (50-74):** Elevated deviation; routine inspection queued.
   - **Act (75-100):** Severe deviation; work order auto-flagged.
4. **Driving Factor:** The metric with the highest percentage deviation is surfaced as plain-language text (e.g., "Vibration 42% above 14-day baseline").

**Addressing False Positives (The Benign Event Simulation):**
A critical barrier to operator adoption of any predictive maintenance tool is "alarm fatigue"—when a system flags every minor process variation as a failure. To directly counter this adoption resistance, the prototype deliberately includes a benign, self-resolving event (the **Cement Mill** asset). This scenario simulates a routine operational fluctuation (e.g., a grade transition) that temporarily elevates risk scores into the upper `Normal` or lower `Watch` bands before decaying naturally. By distinguishing between continuous mechanical degradation (which requires an `Act` alert) and transient process variations (which are simply logged), the system proves its capability to exercise judgment and avoid crying wolf.

## 3. Spares-Linkage Logic

The core differentiator of Project Sentinel is its ability to translate equipment risk into supply chain reality (`spares_linkage.py`).

When an asset crosses into the **Act** tier, the system performs a 5-day linear extrapolation on the driving factor's rate-of-change to estimate a "Runway to Failure" (in days). It then cross-references this runway against a mock ERP dataset (`sentinel_spares_reference.csv`) containing the required spare part, its stock level, and procurement lead time.

**Stockout Risk Flag:**
If the part is *out of stock* and the *procurement lead time exceeds the estimated runway to failure*, the system triggers a Stockout Risk alert. This explicitly quantifies the potential extended downtime (e.g., 45-day lead time vs 6-day failure runway = 39 days of extended unplanned downtime).

## 4. Limitations & Transition Plan

- **Data Maturity:** The prototype assumes clean hourly aggregates. In reality, DCP historian data will require significant ETL pipelines to handle missing values, sensor dropouts, and varying sample rates.
- **Extrapolation:** The 5-day linear extrapolation is a simplified heuristic for the prototype. In production, this would be replaced by Weibull analysis or survival models tuned on historical failure data.
- **ERP Integration:** The mock CSV spares reference would be replaced by live API calls to SAP/Maximo to check real-time inventory and outstanding purchase orders.

## 5. Dashboard Reading Guide

The dashboard is designed for rapid comprehension by maintenance personnel:
- **Fleet Overview:** Quickly identifies which assets require attention across all plants using a traffic-light system.
- **Asset Drill-down:** Clicking an asset reveals its 30-day trend chart. The visual intersection of the rising metric against the dashed baseline demonstrates the degradation curve.
- **Alert Panels:** The Risk Score and Spares Intelligence panels sit side-by-side to emphasize the connection between equipment health and part availability. If a Stockout Risk is active, it appears as a high-visibility red alert detailing the exact day-gap.
