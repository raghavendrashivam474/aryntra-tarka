# Sprint T-MCP-00 — Objectives & Scope

## 1. Primary Objectives
1. **Repository Baseline Verification**: Establish complete integrity of git working tree, branches, tags, and untracked artifacts starting from `v1.7.0` (`f332f16`).
2. **7-Phase Systematic Architecture Mapping**:
   - Phase 0: Baseline & Hygiene Discovery
   - Phase 1: Application Architecture & Boundary Discovery
   - Phase 2: Intelligence & Planning Architecture Discovery
   - Phase 3: Runtime & Capability Architecture Discovery
   - Phase 4: Data, State & Memory Architecture Discovery
   - Phase 5: Integration, Networking & Provider Architecture Discovery
   - Phase 6: Frontend, Observability & Operations Discovery
   - Phase 7: Synthesis, Discrepancies & Final Architecture Reporting
3. **Evidence-Based Documentation**: Enforce explicit evidence categorization (`VERIFIED`, `DOCUMENTED`, `INFERRED`, `UNKNOWN`) across all findings.
4. **Discrepancy & Debt Cataloging**: Identify all code-vs-documentation divergences, dormant stubs, and architectural friction points.
5. **MCP Readiness Assessment**: Evaluate architectural compatibility against Model Context Protocol specifications.

---

## 2. Constraints & Non-Goals
- **Non-Destructive Mandate**: No modifying existing application code, database schemas, or production logic during T-MCP-00.
- **No Working on Main**: All work isolated to `investigation/t-mcp-00-architecture-discovery`.
- **No Speculative Implementation**: Do not write MCP server code or alter tool registries during discovery.
- **Owner Edits Preserved**: Preserve user modifications to `README.md` (`https://raghav.live`).
