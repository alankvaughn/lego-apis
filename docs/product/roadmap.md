# Product Roadmap

This workspace is for building practical LEGO buying, inventory, and deal-finding tools on top of provider data. The product direction should stay grounded in real workflows, while keeping the underlying models general enough to support new providers and new questions later.

## Current Primary Use Cases

### Wanted List Price Guardrails

As a BrickLink wanted-list user, I want to compare wanted-list max prices against LEGO Pick a Brick direct prices, so I can avoid overpaying for parts that LEGO sells directly.

Key questions:

- Which wanted-list items map to LEGO element IDs?
- Is the item currently available on LEGO Pick a Brick?
- What is the current direct LEGO price?
- Should my BrickLink max price be adjusted?
- Which items have no Pick a Brick equivalent or are out of stock?

### Part-To-Set Lookup

As a builder looking for a specific piece, I want to know which sets include it, so I can decide whether to buy the part, buy a set, or look for a better source.

Key questions:

- Which sets include this part, color, or element?
- How many copies are included?
- Is the part common, rare, retired, or tied to expensive sets?
- Are there nearby substitutes, alternate colors, or related design IDs?

### Clearance Set Opportunity Scanner

As a deal hunter, I want to compare a discounted set against my wanted list and market/direct prices, so I can decide whether the set is worth buying for parts.

Key questions:

- Which pieces in this set are on my wanted list?
- Which pieces are likely to be desirable even if not on my current list?
- Which pieces are expensive, rare, or poor Pick a Brick candidates?
- Which pieces are available cheaply from LEGO Pick a Brick?
- What is the rough part-out value versus clearance price?

### Deal And Promo Watcher

As a shopper, I want recurring checks for likely LEGO buying opportunities, so I can catch discounts, gift-card offers, warehouse deals, and promo timing.

Candidate sources:

- LEGO sale and promo calendar
- Gift card discount sites such as giftcards.com
- Costco and warehouse-club LEGO listings
- Retailer clearance pages
- Watched sets, themes, parts, and price thresholds

### Mosaic Studio

As a mosaic builder, I want a local planning tool that turns source images into buildable flat
and lenticular LEGO mosaics, so I can choose the right physical size, unit type, palette, and
parts strategy before committing to a build.

Key questions:

- Which 1x1 unit type fits the project: round plate, square plate, round tile, square tile, or cheese slope?
- Which colors are actually available for the selected unit type and finish settings?
- Where does the selected palette have perceptual gaps or sticky nearest-neighbor anchors?
- Does the crop/aspect ratio produce a buildable size and a readable subject?
- Which colors are weak matches, noisy source regions, tiny-use accents, or Lab/RGB disagreements?
- Which parts are missing from my local inventory CSV or future imported inventory source?
- For lenticular builds, how do frame assignment, pre-distortion, striping, and viewing angle affect the physical build map?

## Product Themes

### Source-Aware Price Intelligence

The system should compare prices across direct LEGO sources, marketplaces, and retailer deals without assuming all prices mean the same thing. Direct Pick a Brick pricing, BrickLink marketplace pricing, set clearance pricing, and gift-card-adjusted pricing should be tracked with their source, timestamp, currency, region, and availability.

### Identity Mapping

Most valuable workflows depend on mapping between provider identities:

- LEGO element IDs
- LEGO design IDs
- Provider-specific part/item numbers and variant families
- Rebrickable part and color IDs
- BrickLink item and color IDs
- Set numbers and variants
- Provider-specific URLs and image references

The mapping layer should be treated as a first-class product capability, not a side effect.
Fields such as design ID, item number, provider fetch ID, element ID, and color ID should stay
separate even when they look similar.

### Provider Data Provenance

Provider-backed rows should explain where they came from and how they were checked. Scripts
should preserve catalog source, availability source, fetched timestamp, locale/region/currency
where relevant, and the source IDs that contributed each row.

Reports should distinguish "known in catalog," "has element ID," and "currently buyable" rather
than treating availability as one overloaded field. Inclusive reports should show known
candidates with availability badges; available-only views can be derived from that data.

Every provider report should also make misses auditable. If a script queries alternate item
numbers or provider IDs, the output should show which IDs returned rows and which returned zero
so future work can tell the difference between "not checked" and "checked but empty."

### Decision Support

The product should help answer "what should I do?" rather than only storing data. Useful outputs include suggested max prices, buy/pass signals, confidence levels, missing mappings, and explanations.

For Mosaic Studio, decision support includes palette diagnostics, color-quality recommendations,
expected size/crop feedback, inventory readiness, and eventually substitution previews that
explain visual tradeoffs before changing a build.

### Automation First, UI Later

Many workflows should start as repeatable scripts and scheduled jobs. A dashboard can come later once the core decisions and data model are reliable.

## Automation Candidates

- Refresh Pick a Brick prices and availability for watched element IDs.
- Refresh unit/color availability tables for mosaic-supported 1x1 parts.
- Compare BrickLink wanted-list max prices against current Pick a Brick prices.
- Snapshot set inventories and identify overlap with wanted lists.
- Watch retailer, warehouse, gift-card, and LEGO promo sources for deal signals.
- Generate daily or weekly summaries of actionable opportunities.
- Flag stale mappings, missing IDs, and provider response changes.
- Generate source-audit outputs for provider refreshes, including queried IDs that returned zero rows.
- Generate or refresh local palette-space diagnostics for selected mosaic unit palettes.

## Early MVP Shape

The first useful product path should connect these pieces:

1. Import or represent a BrickLink wanted list.
2. Map wanted-list items to LEGO/Rebrickable identities where possible.
3. Fetch or load Pick a Brick direct pricing and availability.
4. Produce suggested max-price updates and explain unmapped/out-of-stock items.
5. Reuse the same mapping and pricing data for clearance-set evaluation.

This keeps the first build narrow enough to finish while still laying the foundation for set lookup, deal watching, and broader buying recommendations.

## Wanted List Update Rules To Preserve

Future BrickLink wanted-list update generation should support a dry-run first and should
not mutate the source export unless explicitly requested.

Initial target behavior:

- Set wanted-list condition to new (`N`) for generated or updated rows.
- Do not recommend quantity changes yet; leave quantity blank in suggestion outputs where the format supports it.
- Preserve existing quantity values only where required to keep generated BrickLink XML valid.
- Use a configurable max-price policy based on LEGO Pick a Brick direct price.
- Default candidate policy: BrickLink max price equals LEGO direct price minus $0.01.
- Future alternate policy: max price equals LEGO direct price minus a configurable percentage.
- Preserve rows that cannot be confidently mapped or priced and mark them for manual review.
- Generate an updated XML/CSV artifact before any BrickLink API write-back is considered.

## Wanted List UI Requirements To Preserve

This part of the application should eventually have a local UI, likely served from
localhost, for reviewing and updating BrickLink wanted-list files.

Future UI requirements:

- Run as a local application on localhost.
- Let the user select or point to a BrickLink wanted-list XML file.
- Import and parse the selected XML file.
- Display wanted-list rows in an editable review table.
- Allow values such as max price, condition, quantity, color, and notes to be reviewed or modified.
- Provide a clear option to search mapped items against LEGO Pick a Brick.
- Show LEGO availability, direct price, suggested max price, and mapping confidence in the UI.
- Keep unmapped or ambiguous rows visible for manual review.
- Let the user preview changes before exporting an updated XML file.
- Avoid writing back to BrickLink or overwriting the source XML without explicit confirmation.

## Non-Goals For Now

- Full public web app.
- Complete catalog mirror of every provider.
- Perfect cross-provider identity matching before useful output exists.
- Automated purchasing or checkout flows.
- Scraping sources that cannot be checked respectfully or reliably.
