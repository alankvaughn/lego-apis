# New Elementary

New Elementary is useful as a reference source for new LEGO elements, Pick a Brick additions/removals, set reviews, techniques, and curated element lists.

It does not appear to publish a formal public API.

Useful machine-readable or semi-structured sources:

- Blogger Atom feed: `https://www.newelementary.com/feeds/posts/default`
- New on Pick a Brick page: `https://www.newelementary.com/p/new-parts-added-to-lego-pick-brick.html`
- Last Chance PaB page: `https://www.newelementary.com/p/lego-pick-brick-retiring-parts.html`

Good first use:

- Extract element IDs from New on Pick a Brick and Last Chance PaB pages.
- Preserve New Elementary source URLs.
- Resolve affiliate LEGO links only if needed, and store final LEGO/PAB destinations separately.
- Compare extracted element IDs against LEGO Pick a Brick GraphQL results and Rebrickable `element_id` values.

Treat this as a reference/link-extraction provider, not a stable API provider.

