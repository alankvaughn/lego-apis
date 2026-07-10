# LEGO Data Reference

**Document type:** reference  
**Authority scope:** Authoritative source per LEGO data topic — consulted when designing or building any feature that touches LEGO information  
**Audience:** human + agent  
**Backed by:** `docs/research/ecosystem-survey/` — the confidence-tagged research archive  
**Last verified:** 2026-06-29

---

## What this is

Before building anything that touches LEGO data, check here: what's the right source, what are we assuming, and what still needs verification.

Organized by topic, not by source. Each entry names the authoritative source for that topic, the assumptions baked in, any caveats or unknowns, and — where unknowns exist — a verification hypothesis: what we'd need to confirm or refute before treating that assumption as solid ground.

This document grows as new topics are encountered. It does not aim to be comprehensive upfront.

**Backing research:** `docs/research/ecosystem-survey/lego-ecosystem-master-v2.md` is the primary archive — the full confidence-tagged reasoning behind every call here. Consult it when the "why" matters.

---

## How to use this

1. Find the relevant topic(s) before designing or building.
2. Note the authoritative source and its confidence level.
3. Read the assumptions — these are what you're accepting as given to proceed.
4. Read the caveats — these are what you can't fully confirm yet.
5. If a verification hypothesis exists, it should be run before building anything load-bearing on that topic.

**Confidence levels** (inherited from the backing research):

- **[Verified]** — confirmed against a primary source
- **[Corroborated]** — agreed on by two or more independent sources; not primary-verified
- **[Single-source]** — one source only; plausible but unverified
- **[Contested]** — sources disagree

---

## Topics

---

### IDENTIFIERS

---

#### Design ID

**Authoritative source:** LEGO Group (internal) **[Verified]**

**Assumptions:**
- Identifies a mold or shape only — not a color variant
- Permanent once assigned
- Surfaces in instruction manuals, PaB listings, and community catalogs

**Caveats / Unknowns:**
- No official public lookup table; surfaces piecemeal via community transcription

**Verification:** None needed — behavior is well-established and consistent across sources.

---

#### Element ID

**Authoritative source:** LEGO Group (internal); crosswalk via Rebrickable **[Verified]**

**Assumptions:**
- Identifies a specific Design ID + color combination — the actual manufacturing SKU
- Stable once a part/color ships
- Printed on the back of official instruction manuals
- Pick a Brick ordering requires Element IDs, not Design IDs

**Caveats / Unknowns:**
- No official public lookup table; surfaces via instruction booklet stickers, PaB listings, and seller transcription into BrickLink/Brick Owl

**Verification:** None needed for the identifier itself. See *Design ID → Element ID Crosswalk* for the mapping problem.

---

#### BrickLink Item Number

**Authoritative source:** BrickLink catalog **[Single-source for the Studio relationship; Verified for BrickLink itself]**

**Assumptions:**
- A separate identifier system from LEGO Element IDs and Design IDs
- Studio uses BrickLink item numbers, not LEGO Element IDs — the concrete reason Studio and Pick a Brick don't interoperate cleanly on identifiers

**Caveats / Unknowns:**
- The Studio/BrickLink item number relationship is **[Single-source]** — plausible and consistent with everything else known, but not independently confirmed

**Verification hypothesis:** Export a Studio file and cross-reference the part identifiers against PaB listings. If they don't match, confirms the identifier gap. If they do match, the Single-source claim may be wrong or a mapping exists somewhere not yet found.

---

#### Design ID → Element ID Crosswalk

**Authoritative source:** Rebrickable (machine-queryable crosswalk) **[Verified]**

**Assumptions:**
- Rebrickable is the closest thing to an authoritative, queryable Design ID → Element ID mapping
- BrickLink stores the mapping internally but doesn't expose it usefully in its UI — community guides explicitly flag this and recommend Rebrickable instead

**Caveats / Unknowns:**
- Rebrickable is a derived aggregator, not an official LEGO source
- Coverage may lag for very new or rare parts

**Verification:** None needed for routine use. If coverage gaps matter, test against specific new-release parts.

---

### DATA DOMAINS

---

#### Set Metadata

**Authoritative source:** LEGO.com (official retail truth); Rebrickable (normalized, developer-friendly) **[Verified]**

**Assumptions:**
- LEGO.com is authoritative for names, set numbers, ages, piece counts, prices, images, commercial states
- Rebrickable is the practical source for bulk/programmatic access — normalized and cross-linked
- Brickset is a strong supplemental source for set-level metadata, reviews, and instruction history

**Caveats / Unknowns:**
- LEGO.com is page-oriented; no structured feed except to approved affiliates (gated application process)
- Page structure can change without notice

**Verification:** None needed.

---

#### Part Catalog

**Authoritative source:** Rebrickable (normalized API + CSV) **[Verified]**

**Assumptions:**
- Rebrickable is the de facto master catalog for developers: sets, parts, colors, minifigs, inventories, Element IDs
- BrickLink is authoritative for marketplace semantics and nomenclature — money-backed accuracy
- These are complementary, not interchangeable

**Caveats / Unknowns:**
- Rebrickable excludes pricing (belongs to marketplace sources)
- Rebrickable is a derived aggregator, not a primary LEGO source
- BrickLink taxonomy can change unilaterally (the 2024 mold-variant merge is a documented example)

**Verification:** None needed for routine use.

---

#### Color Catalog

**Authoritative source:** None — distributed across sources; no single authority **[Verified as a gap]**

**Assumptions:**
- BrickLink's color guide is the practical reference for buyer/seller context
- Rebrickable normalizes colors across providers
- TLG's internal color numbering is treated as most authoritative when discoverable, but is not publicly accessible as a clean dataset

**Caveats / Unknowns:**
- No clean official LEGO color palette since 2016
- BrickLink, Brick Owl, Peeron, and LDraw all use different color IDs and sometimes intentionally conflate colors for buyer/seller convenience
- New colors are identified empirically by the community, not announced officially
- Independent color archives (Rylie Howerter; Tom Alphin's Brick Architect essays) exist specifically because the official gap is real and the provider systems conflict

**Verification hypothesis:** For any feature depending on color identity across providers, determine whether BrickLink color IDs alone are sufficient — or whether cross-provider mapping is needed. Test by taking a known ambiguous color (one that BrickLink and Brick Owl conflate) and confirming whether the project's use case requires the distinction.

---

#### Retail Pricing

**Authoritative source:** LEGO.com per-country **[Verified]**

**Assumptions:**
- LEGO.com is the authoritative source; all other tools scrape it
- Prices are country-specific and regionally staggered

**Caveats / Unknowns:**
- No structured feed except to approved affiliates
- Scraping is inherently fragile — page structure can change without notice

**Verification:** None needed for understanding the source. If building price-tracking, test scrape stability before depending on it.

---

#### Secondary Market Pricing

**Authoritative source:** BrickLink price guide (transactional market data); BrickEconomy (derived analytics) **[Verified]**

**Assumptions:**
- BrickLink transactions police accuracy — the most reliable secondary market reference
- BrickEconomy models historical and forecast set value; treat its forecasts as a model's opinion, not ground truth

**Caveats / Unknowns:**
- BrickEconomy forecasts are proprietary statistical/ML models layered on scraped marketplace data

**Verification:** None needed.

---

#### Pick a Brick Availability

**Authoritative source:** LEGO Pick a Brick (official availability); New Elementary (fastest monitoring layer) **[Verified]**

**Assumptions:**
- PaB is the authoritative source for what's currently orderable loose from LEGO
- Updates arrive in irregular batches, not continuously (e.g., 115 new elements added in early June 2026 from February sets — a lag of ~4 months)
- Part availability ≠ part existence: many parts appear in sets months before reaching PaB
- Bestseller vs. Standard categories affect shipping time and service fees, not just availability state
- Region rollout is staggered, sometimes by months

**Caveats / Unknowns:**
- No documented public API — all community tools work against an undocumented, reverse-engineered endpoint
- Whether the endpoint is GraphQL or REST is **[Contested]** — resolvable by inspecting live network traffic
- Endpoint is fragile; BrickHunter's version history (repeated "compatibility updates for LEGO API changes") documents real brittleness
- New Elementary may sometimes receive PaB lists directly from LEGO's PaB team, not just monitor after the fact **[Single-source]** — if confirmed, changes the lineage story significantly

**Verification hypothesis (endpoint protocol):** Inspect live PaB network traffic in browser DevTools. Resolvable in one session.

**Verification hypothesis (endpoint stability):** Assume the PaB endpoint is queryable reliably enough for our use case. Validate by monitoring endpoint behavior over a defined window and measuring break frequency against acceptable tolerance.

**Verification hypothesis (New Elementary relationship):** Search New Elementary's own posts for the phrase "provided by the PaB team." Resolvable directly.

---

#### Pick a Brick — List Upload

**Authoritative source:** LEGO (documented feature) **[Verified for CSV/JSON; Single-source for LXFML]**

**Assumptions:**
- CSV format is `elementId,quantity`
- Up to 400 unique lines (US region)
- Requires Element IDs, not Design IDs

**Caveats / Unknowns:**
- LXFML as an accepted upload format is **[Single-source]** and inconsistent with PaB's known formats — LXFML is normally a Studio export format, not obviously a PaB upload format
- 5MB file size cap is **[Single-source]**

**Verification hypothesis:** Test a CSV upload with `elementId,quantity` format. Confirm max lines in practice. Check LXFML claim by attempting an LXFML upload or finding LEGO's own documentation that explicitly lists accepted formats.

---

#### Geometry / CAD

**Authoritative source:** LDraw **[Verified]**

**Assumptions:**
- De facto open standard for part geometry; used by Studio (which credited LDraw only after being asked)
- CC BY 4.0 / CC0 licensing; file downloads, not an API
- Strictest multi-reviewer certification process in the ecosystem

**Caveats / Unknowns:**
- Community-maintained; coverage varies by part obscurity and age
- Not official LEGO data

**Verification:** None needed.

---

#### Images & Instructions

**Authoritative source:** LEGO.com **[Verified]**

**Assumptions:**
- Instructions publicly downloadable per set
- Most tools host re-rendered or re-photographed images rather than LEGO originals due to licensing restrictions

**Caveats / Unknowns:**
- Not licensed for redistribution

**Verification:** None needed.

---

### SOURCE INTERFACES

---

#### Rebrickable API + CSV

**Authoritative source:** Rebrickable **[Verified]**

**Assumptions:**
- REST API; API key required on every request
- Pagination at 1,000 per page
- For bulk access, Rebrickable explicitly directs users to CSV downloads rather than the API
- CSV exports are roughly monthly snapshots
- Excludes pricing data

**Caveats / Unknowns:**
- Rate limit of ~1 request/second average is **[Single-source]** — unverified against Rebrickable's own docs

**Verification hypothesis:** Check Rebrickable's API docs or forum for the current documented rate limit. Resolvable in one lookup.

---

#### BrickLink Store API

**Authoritative source:** BrickLink (LEGO-owned) **[Verified]**

**Assumptions:**
- REST; OAuth1 (consumer key/secret + token/secret)
- ~5,000 requests/day per third-party client documentation
- Scope is store, inventory, order, and marketplace operations — not a full open catalog mirror

**Caveats / Unknowns:** None significant for current understanding.

**Verification:** None needed.

---

#### Brickset API

**Authoritative source:** Brickset **[Verified]**

**Assumptions:**
- API key required; JSON responses via `.asmx` endpoint
- 100 calls/day default on `getSets`, raisable on request for legitimate projects
- Strongest for set metadata and instructions lookup

**Caveats / Unknowns:**
- Older architecture; single maintainer

**Verification:** None needed.

---

#### LDraw Library

**Authoritative source:** LDraw.org **[Verified]**

**Assumptions:**
- File downloads, not a web API
- CC BY 4.0 or CC0 per Contributor Agreement
- Official releases are batched (a recent release added 305 files: 200 parts, 27 primitives)

**Caveats / Unknowns:** None significant.

**Verification:** None needed.

---

#### Brick Owl API

**Authoritative source:** Brick Owl **[Verified]**

**Assumptions:**
- API key required
- 600 req/min standard; 100 req/min bulk/batch
- Can build a cart directly from Design ID + LEGO Color ID — a practical bridge between official LEGO identifiers and marketplace workflows
- Full catalog dump intended to be pulled once per day

**Caveats / Unknowns:**
- Smaller ecosystem footprint than BrickLink

**Verification:** None needed.

---

#### Pick a Brick (undocumented interface)

**Authoritative source:** Community reverse-engineering only — no official API **[Verified]**

**Assumptions:**
- Internal endpoint exists and is actively used by community tools
- No official documentation, no SLA, no stability guarantee

**Caveats / Unknowns:**
- Protocol (GraphQL vs REST) is **[Contested]** — see *Pick a Brick Availability*
- Breakage frequency is real and documented by tool version histories

**Verification:** See *Pick a Brick Availability* entry.

---

### PROCESS / LINEAGE

---

#### How New Parts Enter the Ecosystem

**Authoritative source:** Distributed **[Verified]**

**Assumptions:**
- Reviewers and press-sample recipients discover parts first
- New Elementary publishes consistently (monthly "new LEGO parts" series)
- Formal Design ID entry into BrickLink/Rebrickable follows after a set is fully inventoried

**Caveats / Unknowns:**
- Rebrickable may auto-create provisional part records via a bot when ingesting new set inventories, with curators cleaning up afterward **[Single-source]** — if confirmed, the clearest mechanistic answer to "who discovers new parts first"

**Verification hypothesis:** Check Rebrickable's own forum, blog, or help docs for documentation of a bot/provisional-parts ingestion mechanism.

---

#### How New Colors Are Identified

**Authoritative source:** Community (no official mechanism) **[Verified]**

**Assumptions:**
- Identified empirically — someone notices a part looks different, it gets compared against existing swatches
- New Elementary covers new colors as an ongoing beat
- Independent color archives exist for cross-system reconciliation (Rylie Howerter; Tom Alphin at Brick Architect)

**Caveats / Unknowns:**
- TLG internal numbering, BrickLink, LDraw, and Peeron all use different color ID systems and sometimes intentionally conflate colors
- No official color update mechanism

**Verification:** None needed for general understanding. If color precision matters for a specific feature, this becomes a deeper investigation.

---

#### How Pick a Brick Changes Are Detected

**Authoritative source:** New Elementary (human-curated monitoring); community bot tools (raw availability) **[Verified]**

**Assumptions:**
- LEGO pushes changes without announcing them
- New Elementary is the recognized first-responder for human-legible change reporting
- Bot-driven trackers catch raw availability changes faster but don't supply context (which part, which set, which color)

**Caveats / Unknowns:**
- New Elementary may receive advance PaB lists from LEGO's team **[Single-source]** — see *Pick a Brick Availability*

**Verification:** See *Pick a Brick Availability* entry.

---

#### How Element IDs Propagate

**Authoritative source:** No single party — distributed **[Verified]**

**Assumptions:**
- First sighting is usually whoever transcribes an instruction-manual sticker or a new PaB listing
- Independently re-entered into BrickLink, Brick Owl, Brickset, and Rebrickable by their respective volunteer catalogers
- Real duplication of effort exists because no canonical feed exists

**Caveats / Unknowns:** None significant beyond the inherent fragmentation.

**Verification:** None needed.

---

### NAMED TOOLS

---

#### New Elementary

**Authoritative source:** New Elementary (independent publication) **[Verified]**

**Assumptions:**
- Fastest human-curated source for new parts, colors, and PaB changes
- Publishes Design IDs, Element IDs, TLG names, BrickLink/Rebrickable names, color mappings, and set references
- Not a database — no bulk download, no API

**Caveats / Unknowns:**
- Possible semi-official relationship with LEGO's PaB team **[Single-source]** — would reframe from "independent monitor" to "occasional semi-official relay" if confirmed

**Verification hypothesis:** Search New Elementary's own posts for "provided by the PaB team." Resolvable directly.

---

#### Brickognize

**Authoritative source:** Brickognize (Piotr Rybak) **[Verified for core facts; Single-source for catalog size]**

**Assumptions:**
- Free ML image recognition API for parts, sets, minifigs
- Good accuracy for common parts; drops on rare/patterned pieces
- No auth required for basic use; open Swagger docs

**Caveats / Unknowns:**
- Claimed catalog size of ~125,000 items is **[Single-source]**
- Single developer; retraining cadence undisclosed

**Verification hypothesis:** Check Brickognize's own site or docs for current catalog size. If building recognition features, test accuracy against the specific part types the project needs.

---

#### BrickEconomy / BrickPicker

**Authoritative source:** BrickEconomy for set/minifig valuation analytics **[Verified for mechanics]**

**Assumptions:**
- Strongest analytics layer for historical and forecast set value
- Premium API: `x-apikey` header; 100 req/day
- Treat forecasts as a model's opinion, not ground truth

**Caveats / Unknowns:**
- Forecasts are proprietary statistical/ML models layered on scraped marketplace data; no integration currently planned

**Verification:** None needed beyond understanding the caveat.

---

#### Brick Insights

**Authoritative source:** Brick Insights (Swooshable family, Linus Bohman) **[Corroborated]**

**Assumptions:**
- Review aggregator (Metacritic-style) for LEGO sets — not a pricing or valuation tool
- Aggregates reviews from many LEGO media sources; weekly emailed reports

**Caveats / Unknowns:** None significant.

**Verification:** None needed — two independent sources confirm this characterization.

---

#### BrickHunter

**Authoritative source:** Multiple distinct products sharing a name **[Contested]**

**Assumptions:**
- The **browser extension** (PaB vs. BrickLink wanted-list arbitrage) is real and corroborated by two independent sources
- Version history shows repeated "compatibility updates for LEGO API changes" — confirms dependence on undocumented interfaces

**Caveats / Unknowns:**
- At least two (possibly three) distinct products share the name: a browser extension, a website, and possibly an iOS app
- The website and iOS app descriptions conflict between sources — likely a naming collision among unrelated small projects

**Verification:** Not a current priority unless integration is needed. Resolvable by direct lookup of each product.

---

#### Brick Merge / brickmerge

**Authoritative source:** German retail price-comparison site (daily cadence) **[Corroborated, not primary-verified]**

**Assumptions:**
- A retail price-comparison tool, not a wanted-list merge utility
- Covers German retailers; daily update cadence
- The original identification as "a category of wanted-list-merge scripts" is likely wrong — two independent sources point to price-comparison

**Caveats / Unknowns:**
- Neither corroborating source has actually fetched and read the real site

**Verification hypothesis:** Visit the actual site and confirm what it does. Resolvable immediately.

---

#### BrickLink — Regional Account Restrictions

**Authoritative source:** BrickLink **[Two verified facts in tension]**

**Assumptions:**
- BrickLink was acquired by LEGO Group on 26 November 2019 **[Verified]**
- As of January 2026, buying/selling privileges were cut off for members in dozens of countries (~82,791 affected members, 646 suspended sellers) **[Verified]**

**Caveats / Unknowns:**
- Claim that BrickLink account integration was folded into the wider LEGO account system by 2025–2026 is **[Single-source]** and sits in tension with the regional shutdown data — these two trends need to be understood together, not separately

**Verification hypothesis:** Check BrickLink's current login/account flow directly. Determine whether the account system routes through LEGO accounts or remains independent.

---

## Verification Queue

Items with open verification hypotheses, in rough priority order:

| Topic | Hypothesis | Effort |
|---|---|---|
| Pick a Brick — endpoint protocol | Inspect live PaB network traffic to confirm GraphQL vs REST | One browser session |
| New Elementary — PaB team relationship | Search NE posts for "provided by the PaB team" | One targeted search |
| Brick Merge identity | Visit brickmerge site and confirm what it does | One browser visit |
| Rebrickable rate limit | Check Rebrickable API docs/forum for documented limit | One lookup |
| Pick a Brick list upload — LXFML + file cap | Attempt LXFML upload or find LEGO's documented format list | One test or search |
| Rebrickable provisional parts bot | Check Rebrickable forum/blog/help docs | One search |
| BrickLink account integration | Check current BrickLink login flow | One browser session |
| Studio → BrickLink item number relationship | Export Studio file, cross-reference IDs against PaB | One export + comparison |
| Brickognize catalog size | Check Brickognize site/docs for current figure | One lookup |

---

## Adding New Topics

When a feature or direction introduces a topic not covered here:

1. Add it using the same schema: authoritative source (with confidence level), assumptions, caveats/unknowns, verification hypothesis if applicable.
2. Inherit the confidence level from the backing research if a relevant entry exists in `docs/research/ecosystem-survey/lego-ecosystem-master-v2.md`.
3. If the topic requires verification before building, add it to the Verification Queue.

---

*Backed by `docs/research/ecosystem-survey/`. Last verified: 2026-06-29.*
