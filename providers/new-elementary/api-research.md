# New Elementary API Research

Last checked: 2026-06-14

## Summary

No formal New Elementary API was found.

The site appears to be hosted on Blogger and exposes a standard posts feed:

```text
https://www.newelementary.com/feeds/posts/default
```

The site also has useful semi-structured reference pages for Pick a Brick:

```text
https://www.newelementary.com/p/new-parts-added-to-lego-pick-brick.html
https://www.newelementary.com/p/lego-pick-brick-retiring-parts.html
```

## Why It Is Useful

New Elementary's Pick a Brick pages list element IDs grouped by category and color, and many item links point through affiliate redirects to LEGO.com/Pick a Brick.

The "New on Pick a Brick" page currently states that the June 2026 PaB update added about 115 new elements, and that the list was provided by the PaB team but may not always be 100% accurate.

## Recommended Approach

Use New Elementary as a curated reference source:

1. Fetch the HTML for the PaB reference pages.
2. Extract element IDs from link text.
3. Capture page section context such as category and color.
4. Store raw HTML in `data/raw/new-elementary/`.
5. Store normalized element lists in `data/processed/new-elementary/`.
6. Cross-check each element ID against LEGO Pick a Brick GraphQL and Rebrickable.

## Cautions

- Respect New Elementary's content; store only data needed for personal analysis.
- Affiliate links should be preserved as source links, but final LEGO destinations may require redirect resolution.
- Page structure can change because this is not an API contract.

