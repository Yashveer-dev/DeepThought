# Target Company Research Sourcing Methodology
**Target Geography:** Hyderabad, India  
**Target Sectors:** Specialty Biotech, Precision Auto Components  

## 1. Funnel Architecture Overview
To achieve strict qualification criteria for a "Federer Company" (revenue ₹50Cr–₹500Cr, high-growth, in-house capability builders), a multi-layered screening framework was implemented:

1. Ingestion Layer: Compilation of baseline manufacturing and laboratory entities operating in regional industrial clusters (Balanagar, Technocrat Industrial Estate, Genome Valley).
2. Deterministic Filter: Programmatic exclusion of trading entities, bulk distributors, commercial intermediaries, and revenue scale out-of-bounds metrics (<₹10Cr or >₹500Cr).
3. Semantic Evaluation: Deep language analysis of operational contexts (Moats, Systems Maturity, Structural Management) using Large Language Models parsing structured Pydantic objects.

## 2. In-Depth Criteria Interpretation & Proxy Markers
- **C3 (Differentiation Moat):** Evaluated through explicit documentation of proprietary chemical synthesis pathways, cleanroom validation tiers, custom tooling setups, or specialized multi-axis CNC arrays.
- **C4 (Founder Quality):** Scaled higher if promoters held deep academic research footprints (PhDs, chemical engineering pioneers) or operational tracks showing structural management layers instead of ad-hoc workflows.
- **C5 (Sector Tailwinds):** Audited explicitly against macro indicators such as global supply chain re-routing (China+1), defense production localization, or Make in India scheme participation.
- **C6 (Growth Indicators):** Cross-referenced against simultaneous physical plant capacity additions, job layout listings, or digital infrastructure upgrades.
- **C7 (Systems Maturity):** Assessed strictly through documented application tracking setups (active enterprise-wide SAP platforms or central ERP management data hubs).
- **C8 (Succession & Layering):** Mapped for professional non-family executive structures, independent operational board layers, or explicit Gen-2 transitions.

## 3. Rate-Limiting & Fault-Tolerance Architecture
During pipeline execution, runtime exceptions (429 Rate Limits and 503 Backend Demand spikes) were managed by implementing:
- An independent local file-based data cache (`evaluation_cache.json`) to preserve processed state across pipeline cycles.
- Sequential iteration blocks with exponential backoff logic to regulate request cadence.
- Fallback processing parameters targeting highly efficient token architectures (`gemini-2.5-flash`).