# Wanted-List Guardrails Fixtures

Synthetic-only inputs and golden outputs for `scripts/wanted_list_guardrails.py` and the
pure builders in `providers/lego-com/pick-a-brick/report_watched_elements.py`
(`tests/test_wanted_list_guardrails.py`, `tests/test_report_watched_elements.py`).

No live-captured provider data, no real credentials, no real personal wanted list
(review Q18 discipline). All item numbers (`9001`–`9009`, `8001`), element IDs
(`60001`–`60009`), design IDs (`7001`–`7009`), and color IDs are invented.

## Inputs

- `synthetic_wanted_list.xml` — BrickLink wanted-list export shape. Covers: an `exact`
  priced row that lowers (`9001`), raises (`9002`), and keeps (`9003`) the max price; a
  `not_buyable` element (`9004`); an `element_not_in_report` element (`9005`); an
  `ambiguous` crosswalk fan-out color (`9006`); an `unmapped` part (`9007`); a missing
  `COLOR` resolved by a single candidate (`9008`, `assumed`); a non-`P` item (`8001`);
  and a `-1.0000` unset max price (`9009`).
- `synthetic_part_mapping.json` — the `rows` shape written by
  `providers/bricklink/map_wanted_list_rebrickable.py`.
- `synthetic_crosswalk.csv` — `color_id_crosswalk.csv` shape; BrickLink color `99`
  deliberately fans out to two Rebrickable colors.
- `synthetic_watched_elements.json` — the watched-element report shape written by
  `report_watched_elements.py`; element `60005` is deliberately absent.

## Golden outputs

- `expected_review.csv` — byte-exact (CRLF, UTF-8, trailing newline).
- `expected_updated_wanted_list.xml` — byte-exact deterministic serialization.

Regenerate only via the pipeline itself after an approved behavior change, and review
the diff row by row:

```bash
uv run python scripts/wanted_list_guardrails.py \
  --wanted-list fixtures/wanted-list-guardrails/synthetic_wanted_list.xml \
  --part-mapping fixtures/wanted-list-guardrails/synthetic_part_mapping.json \
  --crosswalk fixtures/wanted-list-guardrails/synthetic_crosswalk.csv \
  --watched-report fixtures/wanted-list-guardrails/synthetic_watched_elements.json \
  --output-dir /tmp/wlg-golden
```
