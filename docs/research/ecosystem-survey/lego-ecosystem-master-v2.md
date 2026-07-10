# The LEGO Data Ecosystem — Master Reference (v2)

*A confidence-tagged synthesis combining direct primary research with two independently-produced secondary surveys (`deep-research-report.md` and `LEGO-Data-Ecosystem-Survey.txt`). Restructured so that what is known, claimed, and contested stays visible, rather than being smoothed into uniform-sounding prose.*

---

## How to read the tags

Every non-obvious claim below carries one of these labels:

- **[Verified]** — confirmed by directly retrieving and reading a primary source (the organization's own site/docs, or a primary historical record).
- **[Corroborated]** — asserted independently by two or more of the three input documents, but not personally checked against a primary source.
- **[Single-source]** — asserted by only one input document. Plausible, but unverified — a lead, not a fact.
- **[Contested]** — the input documents disagree with each other.
- **[Rejected]** — a claim from one input document that direct primary evidence contradicts.

Claims with no tag are either general framing/opinion (clearly presented as such) or low-stakes connective description.

---

## Changelog from v1

- **Added:** Studio's BrickLink-native ID model (uses BrickLink item numbers, not Element IDs) — *[Single-source]*
- **Added:** Rebrickable's bot/provisional-parts ingestion mechanism — *[Single-source, high-value if confirmed]*
- **Added:** possible semi-official Pick a Brick team → New Elementary list-sharing relationship — *[Single-source]*
- **Added:** Studio's full export format list; Brickognize's claimed catalog size; PaB upload size/format limits — *[Single-source]*
- **Added:** practical "recommended stack" guidance section
- **Corrected:** "Brick Merge" — moved away from the wanted-list-tool identification toward a price-comparison-site identification — *[Corroborated, not yet primary-verified]*
- **Flagged:** BrickHunter naming collision (likely 2–3 distinct, unrelated products sharing a name) — *[Contested]*
- **Rejected:** Pick a Brick uses GraphQL specifically; New Elementary is primarily a build-technique authority; Brick Insights is a valuation/analytics tool — see "Rejected claims" section

---

## 1. The shape of the ecosystem

The ecosystem is a pipeline more than a list. **[Verified/framing]**

1. **LEGO Group systems** — the actual source of truth, mostly not public.
2. **Foundational community infrastructure** (LDraw, Rebrickable, Brickset, BrickLink, Brick Owl) — turns LEGO's products into structured, queryable data.
3. **A discovery/journalism layer** (New Elementary, Brick Architect, independent catalogers) — humans who notice things first and publish them.
4. **A long tail of derived tools** (price trackers, investment calculators, image recognition, deal bots) — mostly call layer-2 APIs and add a UI.

Almost nothing in layers 3–4 is primary data. It is all downstream of a small number of chokepoints.

---

## 2. Official LEGO data layer

### Design IDs and Element IDs **[Verified]**

- **Design ID** identifies a mold/shape only.
- **Element ID** identifies that shape *in a specific color* — the actual manufacturing SKU, printed on the back of instruction manuals.

There is no official public lookup table. Element IDs surface piecemeal — instruction-booklet stickers, Pick a Brick listings, and seller transcription into BrickLink/Brick Owl lots.

**New:** Studio uses **BrickLink item numbers**, not LEGO Element IDs, and inherits BrickLink's internal inventory structure (regular parts, counterparts, alternates, extras). *[Single-source]* This is a clean, concrete explanation for *why* Studio and Pick a Brick don't interoperate cleanly on identifiers — worth treating as likely true even before independent verification, since it's consistent with everything else known about Studio sitting on top of the BrickLink catalog rather than directly on LEGO's own ID system.

### Pick a Brick / "Bricks and Pieces"

- No documented public API. **[Verified]** Every third-party tool touching it works against a reverse-engineered internal endpoint.
- The underlying technology has been described as **internal GraphQL endpoints** by one source and simply as "undocumented internals" by another, with no protocol specified. **[Contested]** Neither claim is independently confirmed; this is resolvable by inspecting actual network traffic rather than searching for documentation.
- Updates arrive in **irregular batches**, not continuously — e.g., 115 new pieces from February 2026 sets were added in the early hours of June 3, 2026. **[Verified]**
- Feature rollouts and even the underlying catalog are **staggered by region**, sometimes by months. **[Verified]**
- List upload supports CSV and JSON for certain. **[Verified]** A claim that it also accepts **LXFML**, with a **5MB file-size cap**, appears in one source only. **[Single-source]** LXFML is normally an LDD/Studio export format rather than a known PaB upload format, so this needs direct confirmation rather than being taken at face value.
- The 400-piece-per-list limit and per-element 999-unit cap are confirmed. **[Verified]**
- **Bestseller vs. Standard** categories carry different service fees and fulfillment times. **[Verified]**

### LEGO.com retail data (pricing, availability, retirement)

Publicly visible per-country on the storefront, not offered as a structured feed except to **approved affiliates** via a gated application process. **[Verified]** Everyone else gets this by scraping the storefront per country, which is what commercial scraping services and most price-tracking apps do. This is inherently fragile — LEGO can change page structure without notice.

### BrickLink, post-acquisition

- LEGO Group acquired BrickLink Ltd. on **26 November 2019**. **[Verified]**
- Volunteer admins were transitioned into a **"Community Experts Program"**; LEGO committed to feeding data to the catalog team to speed up updates, while still relying on community curation. **[Verified]**
- A claim that **BrickLink account integration was folded into the wider LEGO account system by 2025–2026** appears in one source only. **[Single-source]** Worth reconciling against the *also-verified* fact that BrickLink cut off buying/selling privileges for members in dozens of countries as of January 2026 (~82,791 affected members, 646 suspended sellers) — deepening account integration and shrinking regional availability aren't strictly contradictory, but they're two different trend lines worth understanding together rather than separately.
- The volunteer/Community-Expert layer still controls taxonomy decisions — a 2024 mold-variant catalog merge (collapsing thousands of cosmetic-variant listings into single entries) drew real community pushback over lost archival granularity. **[Verified]**

### Studio (the official CAD tool) and the Builder app

- Studio **initially used the LDraw Parts Library silently**; only after LDraw.org's admin reached out did BrickLink publicly credit LDraw in the software and on the site. **[Verified]**
- In **January 2022**, LEGO announced Studio would officially replace LEGO Digital Designer (LDD). **[Verified]**
- Studio's export menu: `.io`, LDraw (`.ldr`/`.mpd`), LXFML/LXF, Collada, CSV/TSV, BrickLink wanted-list XML. **[Single-source]** — plausible and consistent with Studio's known role as a format hub, but not independently checked feature-by-feature.
- Studio's missing-parts workflow points users toward both the BrickLink community catalog and the LDraw parts tracker when official support lags newly released parts. **[Single-source]**
- The **LEGO Builder app** (formerly "LEGO Building Instructions") is a separate, fully closed product — no public API, instructions bundled per-set, tied to a LEGO Account. **[Verified]**

### Access-pattern framework

A useful four-bucket lens for the official layer, adapted from one of the input documents:

| Bucket | Examples |
|---|---|
| Documented and relatively stable | BrickLink Store API |
| Public but page-oriented | LEGO.com product pages, Builder, instructions, Pick a Brick |
| Public but undocumented/fragile | Internal LEGO.com / Pick a Brick data structures used by browser tools |
| Internal only / inferred | Lifecycle systems deciding when an element becomes orderable, becomes a Bestseller, or is retired |

---

## 3. Community data layer

| Source | Role | Notes |
|---|---|---|
| **LDraw** | Independent, volunteer-governed geometry/CAD standard. | **[Verified]** Strict multi-reviewer certification (2 certify + 1 admin certify, no holds); CC BY 4.0 / CC0 licensing. |
| **Rebrickable** | Normalized sets ↔ parts ↔ colors ↔ inventories ↔ Element IDs; REST API + CSV dumps. | **[Verified]** core mechanics. New: claimed to use a bot that auto-creates **provisional parts** when ingesting new-set inventories, cleaned up by curators afterward — **[Single-source, unverified]** but exactly the kind of mechanistic detail worth confirming, since it would be the clearest documented example of "post-publication discovery" in this ecosystem. |
| **Brickset** | Oldest LEGO database (founded 2000, run by Huw Millington); strongest at set-level metadata, reviews, instructions. | **[Verified]** |
| **BrickLink** | Marketplace catalog; ground truth for parts/colors/sets nomenclature because transactions police accuracy. | **[Verified]** |
| **Brick Owl** | #2 marketplace; independent company; can build a catalog cart directly from Design ID + LEGO Color ID. | **[Verified]** |
| **Peeron** | Ancestor of the ecosystem (out of 1990s/2000s LUGNET community); parts database built on Steve Bliss's *Partsref*; effectively frozen since ~2012–13. | **[Verified]** |
| **New Elementary** | Publication, not a database — the closest thing to a wire service for "what just changed" in parts, colors, and Pick a Brick. | **[Verified]** core role. See "Rejected claims" for a competing characterization that does not hold up. |
| **Brick Architect** | Long-form analysis/reference (color palette history, parts guide). | **[Verified]** founded 2015 by Tom Alphin. **New:** the site's own "Parts Guide" explicitly describes itself as built from external Rebrickable/BrickLink/Brickset/LDraw data rather than as a primary source — **[Single-source]**, but consistent with everything else known about the site. |
| **Brickognize** | Free ML image-recognition API for parts/sets/minifigs, built solo by Piotr Rybak. | **[Verified]** core facts. Claimed catalog size of **~125,000 items** — **[Single-source]**. |
| **RebrickNet / Bricqer / Brickonomics** | RebrickNet: Rebrickable's own crowd-trained recognition model. Bricqer: seller inventory SaaS wiring together Brickognize + marketplace APIs. Brickonomics: solo-built part-purchase optimizer across Brick Owl + Pick a Brick (explicitly *not* BrickLink, due to lack of cooperation). | **[Verified]** |
| **Brick Insights** | Review aggregator (Metacritic-style for LEGO sets), built by Linus Bohman, part of the "Swooshable" family of sites. Weekly emailed reports. | **[Corroborated]** by two independent sources directly. See "Rejected claims" for a competing mischaracterization. |
| **BrickEconomy / BrickPicker** | Pricing/valuation/forecasting tools layered on scraped marketplace + retail data; proprietary modeling. | **[Verified]** mechanics; treat forecasts as a model's opinion, not ground truth. |

### "Brick Merge" — corrected entry

Original identification (a category of small wanted-list-merge scripts like WLMerge) is now considered **likely wrong**. Two independent sources both describe "brickmerge" instead as a **retail price-comparison tool**, with one specifying **German online retailers, daily update cadence**. **[Corroborated, not yet primary-verified]** — nobody has actually re-fetched the real site to confirm this; treat as the current best guess pending that check, not as settled fact.

### BrickHunter — unresolved naming collision

Three descriptions exist across the research, and they don't all describe the same product:

| Claimed identity | Source |
|---|---|
| A price-tracking *website* (20+ retailers, 21,000+ sets) | Original research |
| A browser *extension* doing Pick a Brick vs. BrickLink-wanted-list arbitrage | Original research + corroborated independently |
| An *iOS app* using Rebrickable data to help gather pieces toward official sets from your own collection | Independent source only |

**[Contested]** The extension is corroborated twice and can be treated as real. The website vs. iOS-app discrepancy looks like a genuine three-way name collision among unrelated small projects rather than a factual disagreement about one product — common in a hobby ecosystem with many independently-named tools. Needs a direct look to sort out how many distinct "BrickHunter" products actually exist.

---

## 4. Data lineage: who discovers and owns what

**Who first publishes new Pick a Brick inventory?**
LEGO's backend pushes the change without announcing it. **New Elementary** is the recognized human first-responder. **[Verified]** A claim that some of New Elementary's PaB lists are explicitly described as **"provided by the PaB team"** (with a caveat they aren't always accurate) would mean New Elementary sometimes sits *inside* the official channel rather than purely downstream of it. **[Single-source]** — if confirmed, this is the single most important lineage correction in this entire synthesis, since it reframes New Elementary from "fast independent monitor" to "occasional semi-official relay."

**Who discovers Element IDs?**
No single party — usually whoever first transcribes an instruction-manual sticker or new PaB listing, independently re-entered into BrickLink, Brick Owl, Brickset, and Rebrickable by their respective volunteer catalogers. **[Verified]**

**Who maps Design ID → Element ID?**
**Rebrickable** is the closest thing to an authoritative, machine-queryable crosswalk. **[Verified]** BrickLink stores the mapping internally but doesn't surface it well in its own UI — a known, documented gap.

**Who publishes new colors?**
Nobody, officially — no clean updated LEGO color palette since 2016. **[Verified]** New colors are identified empirically and reconciled by independent catalogers (e.g., Rylie Howerter's color archive, Tom Alphin's *Brick Architect* essays) because BrickLink, Brick Owl, and Peeron all conflate certain colors for buyer/seller convenience. **[Verified]**

**Who detects inventory/set changes?**
Historically Peeron's volunteer community; today mainly **BrickLink's Catalog Admins / Community Experts**, with **Rebrickable** independently cross-checking and republishing. **[Verified]** The claimed bot/provisional-parts mechanism (see Section 3) would be the more granular, mechanistic version of this answer if confirmed.

**Who identifies newly released parts?**
Whoever gets early access to a set — reviewers and press-sample recipients. New Elementary runs a standing monthly series; formal cataloging into BrickLink/Rebrickable's Design ID system follows once a set is properly inventoried. **[Verified]**

---

## 5. Update cadence, reliability, and trust

| Source | Cadence | Reliability / trust signal |
|---|---|---|
| LEGO.com / Pick a Brick (raw) | Irregular, batched, region-staggered | High accuracy when live, unstable schema, no SLA — **[Verified]** |
| BrickLink catalog | Continuous, gated by volunteer review queue | High trust; taxonomy can change unilaterally — **[Verified]** |
| Rebrickable API | Live/real-time | CSV exports periodically extracted, roughly monthly — **[Verified]**. A claimed throttle of **~1 request/second average** with bans for abusive clients appears in one source only — **[Single-source]** |
| Brickset | Continuous, single-maintainer-run | Very high trust for set metadata; default rate limit of 100 calls/day on `getSets`, raisable on request — **[Verified]** |
| LDraw Parts Library | Continuous submissions; official releases batched (a recent push added 305 new files, including 200 parts and 27 primitives) | Extremely high trust — strictest certification process in the ecosystem — **[Verified]** |
| New Elementary | Near-daily posting, dedicated monthly roundups | High trust as a current-events source — **[Verified]** |
| BrickEconomy / BrickPicker | Claims hourly price-guide refresh | Directionally useful; treat forecasts skeptically — **[Verified]** mechanics |
| Peeron | Effectively frozen since ~2012–13 | Historically foundational, now a dormant legacy archive — **[Verified]** |
| Brickognize | Live API; retraining cadence undisclosed | Good for common parts, weaker on rare/patterned pieces — **[Verified]** |

---

## 6. APIs and machine-readable data

| Source | Auth | Rate limit | License / access | Docs / maintenance |
|---|---|---|---|---|
| **Rebrickable** | API key | Pagination at 1,000/page; soft throttling — **[Verified]**. Specific figure of ~1 req/sec — **[Single-source]** | Free for catalog data; no pricing data | Solid OpenAPI/Swagger docs, actively maintained |
| **Brickset** | API key + optional user hash | 100 calls/day default on `getSets`, raisable on request | Free, non-commercial-leaning | JSON since v3 (2020); maintained by one person |
| **BrickLink** | OAuth1 (consumer key/secret + token/secret) | ~5,000 requests/day per third-party client docs | Free with account, ToS-governed | Official but sparsely documented |
| **Brick Owl** | API key | 600 req/min standard, 100 req/min bulk; full catalog dump recommended once/day | Catalog API gated case-by-case for stores | Well-documented, actively maintained |
| **LDraw** | None — file downloads | N/A | CC BY 4.0 or CC0 | Extremely thorough written spec |
| **BrickEconomy** | `x-apikey` header | 100 req/day, tied to Premium tier | Paid/gated | Clean REST/JSON docs |
| **Brickognize** | None for basic use | Not publicly specified | Free, open Swagger docs | Single-developer; used by seller tools (e.g., Bricqer) |
| **Pick a Brick / LEGO.com** | None (no official API) | N/A — scraping/reverse-engineering only | Unofficial, unstable | No documentation |
| **LEGO "Partner"/ID API** | Partner-only, hands-on onboarding | N/A | Not self-serve | Internal/partner-facing only |

All rows above are **[Verified]** except where a single-source figure is explicitly called out.

---

## 7. Practical guidance: which stack to actually use

This section is synthesis/opinion, not a factual claim — informed by the recommendation matrices in the deep-research document but reworked independently.

**For a hobby project:** Rebrickable as the primary catalog/inventory source, Brickset as a supplemental set/instructions reference, LEGO.com/Pick a Brick for current official truth, New Elementary for part-change and PaB monitoring, and BrickLink only where marketplace pricing or wanted-list interoperability is actually needed.

**For a production-grade application:** Treat Rebrickable's CSV downloads plus API as the system-of-record catalog. Ingest BrickLink separately for market pricing and seller semantics. Treat LEGO.com/Pick a Brick as a *monitored* first-party truth source, not an operational database — it has no SLA and no documented API. Use New Elementary as a human-curated alert channel for part lifecycle and PaB changes. Use LDraw for geometry interoperability. Add Brickognize as a separate recognition service rather than overloading the catalog layer with image understanding. Avoid direct dependence on undocumented LEGO.com endpoints unless prepared to ship compatibility fixes quickly when upstream changes land.

---

## 8. Open questions log (research backlog)

| # | Question | Why it matters | What would resolve it |
|---|---|---|---|
| 1 | Does Rebrickable really run a bot that auto-creates provisional parts? | Would be the clearest documented "who discovers new parts first" mechanism in the ecosystem | Check Rebrickable's own forum/blog/help docs |
| 2 | Has New Elementary explicitly said PaB lists were "provided by the PaB team"? | Reframes New Elementary from independent monitor to occasional semi-official relay | Search New Elementary's own posts for the literal attribution |
| 3 | How many distinct "BrickHunter" products actually exist, and what does each do? | Currently 2–3 conflicting descriptions across sources | Direct lookup of the website, the extension, and the claimed iOS app |
| 4 | What is "Brick Merge" / "brickmerge" actually? | Original report's identification is probably wrong | Re-research from scratch as a price-comparison site |
| 5 | Is Pick a Brick's frontend GraphQL or REST? | Determines how reverse-engineering tools actually work | Inspect live network traffic, not search results |
| 6 | Was BrickLink account integration folded into the general LEGO account system in 2025–2026? | Sits in tension with regional shutdown data already verified | Check BrickLink's current login/account flow directly |
| 7 | Does Brickognize's catalog really sit around ~125,000 items? | Single-source number | Check Brickognize's own site/docs for a current figure |
| 8 | Does Pick a Brick's list upload really accept LXFML, and is the file cap really 5MB? | Single-source claim that doesn't match the originally-documented CSV/JSON-only feature | Re-check New Elementary's or LEGO's own upload-feature documentation |
| 9 | What is Rebrickable's actual documented rate limit? | The "~1 req/sec" figure is unverified | Check Rebrickable's own API docs/forum directly |

---

## 9. Rejected claims (kept visible for transparency)

These appeared in one of the input documents but are rejected here based on directly-verified evidence:

- **"Pick a Brick uses internal GraphQL endpoints."** No corroboration anywhere else; the more cautious "undocumented internals" framing from another source is preferred until someone actually inspects the traffic.
- **"New Elementary is authoritative for stud/hinge/Technic innovations and part analysis."** Direct review of newelementary.com shows its defining beats are new parts, colors, and Pick a Brick tracking — building technique is a content category on the site, not its core identity.
- **"Brick Insights is a market-analytics/price-tracking tool."** Two independent sources, including direct review of the site itself, confirm it is a review aggregator (Metacritic-style), not a valuation tool.

---

## Bottom line, restated

- **Geometry** → LDraw. **[Verified]**
- **Normalized queryable master dataset** → Rebrickable, despite being a derived aggregator rather than a primary source. **[Verified]**
- **Marketplace-grade nomenclature** → BrickLink, with the caveat that LEGO-as-owner can and does change its taxonomy unilaterally. **[Verified]**
- **What just changed** (PaB stock, new colors, new elements) → New Elementary, possibly with closer-than-assumed ties to LEGO's own PaB team. **[Verified core claim / Single-source nuance]**
- **Future value forecasts** → read BrickEconomy/BrickPicker as a model's opinion built on top of everything above, not as ground truth.
