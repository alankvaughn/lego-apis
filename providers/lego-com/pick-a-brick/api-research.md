# Pick a Brick API Research

Last checked: 2026-06-14

## Summary

LEGO does not appear to publish a public, documented Pick a Brick API for external developers.

The public Pick a Brick page does use LEGO's internal GraphQL endpoint:

```text
https://www.lego.com/api/graphql
```

The page JavaScript currently includes an internal query named:

```graphql
query PickABrickQuery($input: ElementQueryInput!, $sku: String) {
  searchElements(input: $input) {
    results {
      ...ElementLeaf
    }
    facets {
      ...FacetData
    }
    set {
      id
      type
      name
      imageUrl
      instructionsUrl
      pieces
      inStock
      price {
        formattedAmount
      }
    }
    total
    count
  }
}
```

The default client-side input observed in the page bundle includes:

```json
{
  "page": 1,
  "perPage": 50,
  "sort": {
    "key": "RELEVANCE",
    "direction": "DESC"
  },
  "availability": ["AVAILABLE", "OUT_OF_STOCK"]
}
```

## Useful Fields Seen On The Public Page

The rendered page exposes useful Pick a Brick data without credentials:

- Element ID / SKU
- Design ID
- Name
- Price and currency
- Availability
- Image URL
- Facets such as category, color family, system, and delivery channel
- Set search context

## Risk

Treat this as an internal web endpoint, not a stable public API.

Risks:

- Query names and fields can change without notice.
- Page JavaScript chunk hashes change.
- Requests may require locale, market, cookies, or headers.
- Add-to-bag/cart behavior may require session state and should be handled carefully.

## Recommended First Experiment

Start read-only:

1. Call the GraphQL endpoint for one page of Pick a Brick search results.
2. Save the raw response to `data/raw/lego-com/pick-a-brick/`.
3. Normalize fields into `data/processed/lego-com/pick-a-brick/`.
4. Compare LEGO element IDs against Rebrickable `element_id` values.

Avoid cart/add-to-bag automation until the read-only data flow is well understood.

## Smoke Test

Search by element ID:

```bash
python3 providers/lego-com/pick-a-brick/search_elements.py 6594904 6527027 6577425
```

The GraphQL input key for element ID search is currently:

```json
{
  "query": "6594904"
}
```

