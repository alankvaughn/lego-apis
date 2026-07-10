# Assessment: Comparing Two Additional Surveys Against the Original Report

*A comparative review of `deep-research-report.md` and `LEGO-Data-Ecosystem-Survey.txt` against the original `lego-data-ecosystem.md` report on the modern LEGO data ecosystem.*

---

## Source quality, up front

Before getting into specifics, the two new documents deserve different levels of trust.

**`deep-research-report.md`** is dense, well-organized, and largely corroborates the original report — but it is full of unrendered citation tokens (`citeturn22search0turn10view0...`) that look like leftover markup from another AI research tool's search/citation system. That means its specific numbers (rate limits, file-size caps, catalog sizes, attributed quotes) are *asserted* but not independently checkable from the text itself. Treat its novel claims as leads, not settled facts, until verified against a primary source.

**`LEGO-Data-Ecosystem-Survey.txt`** (signed "Alan") is much more generic and templated, has no citations at all, and contains at least two claims that look like outright errors against material that was directly fetched and read during the original research.

---

## What's added

Genuinely new material worth chasing down, drawn mostly from the deep-research document:

- **Rebrickable's ingestion mechanism.** The doc claims Rebrickable uses a bot that downloads new-set inventories and auto-creates *provisional* parts when it hits something unrecognized, which curators clean up afterward. If true, this is a much more mechanistic answer to "who discovers new parts" than "community curation."
- **New Elementary may receive Pick a Brick lists directly from LEGO's PaB team.** The doc claims New Elementary has explicitly said some of its "new on Pick a Brick" lists were "provided by the PaB team" (with a caveat that they aren't always accurate). If real, this changes the lineage story — New Elementary would sometimes sit *inside* the official channel, not just downstream of it.
- **Studio's ID model.** Studio inherits BrickLink's inventory structure (regular/counterpart/alternate/extra parts) and uses **BrickLink item numbers, not LEGO Element IDs** — a specific, concrete reason Studio and Pick a Brick don't speak the same identifier language.
- **Studio's export menu** is broader than previously documented: `.io`, LDraw (`.ldr`/`.mpd`), LXFML/LXF, Collada, CSV/TSV, and BrickLink wanted-list XML.
- **Pick a Brick list-upload specifics**: a claimed 5MB file-size cap, and a claim that LXFML is also an accepted upload format alongside CSV/JSON (the original source only showed CSV/JSON — this format claim needs checking, since LXFML is normally an LDD/Studio *export* format, not obviously a PaB *upload* one).
- **Brickognize's catalog size** (~125,000 items) — a concrete number not previously documented.
- **A possible identity for "Brick Merge."** Both new documents independently describe it as a **retail price-comparison tool** (the detailed doc specifies German retailers, daily cadence) — not the wanted-list-merge utilities the original report landed on. Two independent sources pointing the same direction is a real signal the original identification was wrong.
- **Practical recommendation stacks** (a "hobby project" stack vs. a "production-grade application" stack) — a useful "how to actually combine these sources" layer absent from the original report.

---

## Contradictions

| Point | Original report | "Deep research" doc | "Alan" doc | Assessment |
|---|---|---|---|---|
| New Elementary's core identity | PaB / new-element / color watcher | Same — PaB/new-element watcher, possibly semi-official | "Authoritative for stud/hinge/technic innovations and part analysis" | Alan's doc looks wrong. Direct review of newelementary.com shows its actual beats are new parts, colors, and PaB tracking; build technique is a content label, not its defining role. |
| Brick Insights | Review aggregator (Metacritic-style), not a pricing tool | Same — review aggregator, weekly emailed reports | Grouped with BrickEconomy/Brick Merge as "market analytics, price tracking" | Alan's doc is wrong here too. Two independently-arrived-at sources agree it's about reviews, not valuations. |
| "Brick Merge" | No single canonical tool found — described as a category of wanted-list-merge scripts | German retail price-comparison site, daily cadence | Grouped vaguely with price-tracking tools | The original report is likely the outlier here. Both new sources converge on "price comparison," away from the original answer. |
| BrickHunter | Two things: a price-tracking *website* (20+ retailers) + a Chrome *extension* (PaB vs. BrickLink-wanted-list arbitrage) | Two things: an *iOS app* (Rebrickable-based, gathers pieces from your own collection for official sets) + the same browser *extension* | Lumped vaguely with Brick Architect/Brickognize as "specialized tools" | The extension is corroborated by both detailed sources. But the "other" BrickHunter doesn't match between the two — a website vs. an iOS app. This looks like a three-way name collision in the wild, not a real factual disagreement. |
| Pick a Brick's internal tech | Internal REST-like endpoint, reverse-engineered | "Undocumented internals," no protocol specified | Specifically claims **GraphQL** | Nobody has hard evidence here, including the original report. Alan's GraphQL claim is the most specific and least supported of the three. |

Everything else largely *corroborates* the original report rather than contradicting it — BrickLink's 2019 acquisition, Rebrickable excluding pricing data, Brick Owl's Design-ID + Color-ID cart feature, Peeron's Partsref origin, and LDraw's volunteer governance all line up across documents, which is reassuring on the core architecture.

---

## How the original doc should be updated

1. **Add** a note under Studio explaining it runs on BrickLink item numbers, not Element IDs — a concrete example of the ID-fragmentation problem the whole report is about.
2. **Add**, clearly flagged as unverified, the Rebrickable bot/provisional-parts mechanism and the New Elementary/PaB-team list-sharing claim — both would meaningfully upgrade the lineage section if confirmed.
3. **Replace** the "Brick Merge" entry — drop the wanted-list-merge-utility framing and identify the actual price-comparison site before asserting anything new about it.
4. **Clarify** the BrickHunter entry to explicitly say the name covers at least two, possibly three, unrelated products, rather than implying a clean duality.
5. **Decline to add** Alan's GraphQL claim and his New Elementary / Brick Insights characterizations — there is stronger, directly-verified evidence against both.
6. **Consider adding** a practical "which stack should you actually use" recommendation as a closing section, complementing the existing "authoritative vs. convenient" framing.

---

## What this calls into further research

- Pull up Rebrickable's own forum/docs to confirm or kill the "bot creates provisional parts" claim.
- Search New Elementary's own posts for the literal "provided by the PaB team" attribution — this one materially changes the lineage story if real.
- Sort out the BrickHunter naming collision properly: how many distinct products actually use that name, and what does each one do.
- Re-research "Brick Merge" / "brickmerge" from scratch as a price-comparison site rather than a wanted-list tool.
- Check whether Pick a Brick's frontend is actually GraphQL or REST (inspectable via browser dev tools, not just searches).
- Verify the claim that BrickLink accounts were folded into the general LEGO account system in 2025–2026, and reconcile that against the regional shutdowns found in the original research (dozens of countries losing buy/sell access as of January 2026) — those two trends sit in tension and are worth understanding together.
