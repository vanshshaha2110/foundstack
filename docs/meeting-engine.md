# FoundStack — Executive Meeting Engine

## 1. Signature Feature Overview
The Executive Meeting Engine (`backend/app/services/meeting_engine.py`) is a persistent, multi-round workflow triggered when:
1. Material disagreement / verified conflict is detected between agents (`material_disagreement`).
2. Cross-functional dependencies exist between engineering, product, finance, and marketing (`cross_functional_dependency`).
3. A high-impact strategic launch decision is requested (`high_impact_decision`).
4. The founder explicitly requests an executive meeting (`founder_requested`).

## 2. Bounded 3-Round Discussion Lifecycle
- **Agenda & Trigger Announcement (`agenda_created`):** Explains why the meeting was convened and why each participant was selected.
- **Round 1 — Structured Initial Positions (`initial_position`):** Captures each participant's baseline verdict, proposed cost, proposed timeline, citations, assumptions, and risks.
- **Round 2 — Cross-Functional Objections (`objection_raised`):**
  - CFO challenges CMO's unconstrained paid campaign spend against total startup capital.
  - CTO challenges full-scope feature demands against developer capacity and the launch deadline.
  - CMO challenges CTO's final completion date against the 21-day pre-launch UI freeze requirement.
- **Round 3 — Bounded Proposal Revisions (`proposal_revision`):**
  - PM locks P0 MoSCoW scope and defers P2 features to v1.1.
  - CTO commits to a Day-65 staging UI freeze (unblocking CMO/PM beta cohort) and Day-78 production release.
  - CMO pivots to founder-led organic & community GTM within CFO's budget cap, while formally recording dissent on reduced top-of-funnel paid lead volume.
  - CFO validates the balanced allocation with a 10% contingency reserve.
- **Synthesis & Decision Creation (`synthesis_recommendation`):** Produces options considered, consensus summary, recorded unresolved dissent (no forced fake consensus), and creates an `awaiting_approval` Decision record.
