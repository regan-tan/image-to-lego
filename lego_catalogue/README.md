# LEGO catalogue

M9A source work adds five visual-only identities, bringing the catalogue and visual
asset counts to 29. The later M9A.1A and M9A.2 work review yellow 4032 and
black 93606 and their scoped offline nominal mechanics. M9A.3 reviews black
24299 and 24307 as catalogue pairs; M9A.3A adds scoped offline nominal mechanics.
See the [incomplete M9A report](../docs/testing/expanded-lego-catalogue-milestone-9a.md)
for source variants, alignment limitations and remaining qualification work. The
milestone-specific counts below describe the historical state at those milestones.

`parts.json` is the small, human-maintained source for verified LEGO part metadata.
For 4032, the deliberately narrow subset `ldraw:14` maps to BrickLink yellow 3
and LEGO element 403224. BrickLink's Known Colors and element page support the
catalogue pair; the Rebrickable-derived BrickReport 4032a record corroborates the
variant association. See the M9A.1A report for sources and limits.
For 93606, the intentionally narrow subset `ldraw:0` maps to BrickLink black 11;
the BrickLink Known Colors appearance record supports the catalogue pair. Retail
element 4647286 listings are corroboration, not mould verification.
For 24299 and 24307, the narrow reviewed subset is `ldraw:0` / BrickLink
black 11; catalogue colour verification does not imply mechanical qualification.
The original entries' `verifiedColorIds` contain only canonical LDraw colour IDs for combinations
verified as manufactured in the BrickLink reference catalogue's **Known Colors** view.
The snapshot was checked on 2026-10-15 against the part pages identified by each record's
`bricklinkId`; part `15068` was added from the same **Known Colors** view on 2026-10-16 and
the 41769/41770 wedge pair was checked on 2026-10-17.
The supported colour IDs are defined in `backend/app/conversion/colors.py`.

Milestone 2 consolidates existing experimental identities `11477` and `3040b` into this
catalogue: **20 central entries, 15 fitter-enabled**, with the fitter order unchanged.
Their records preserve the narrower reviewed [V8.4 colour subsets](../docs/testing/geometry-first-v84-results.md),
rather than asserting a complete Known Colors intersection: `11477` has `ldraw:0,15,19,70,71`
and `3040b` has `ldraw:0,15,19,71` (each value has the `ldraw:` prefix).
The existing supplemental element-photo pairs remain scoped to `v83_palette.py`:
11477 Dark Tan/Medium Nougat and 3040b Medium Nougat. They are not added to the central palette.
Both parts remain `fitterEnabled: false`. V8.4 resolves their identities here but retains its
own reviewed geometry, occupancy, support and connector rules; these do not become generic
mechanical evidence. `3040b` explicitly maps to BrickLink `3040` and LDraw `3040b`.
See the [Milestone 2 verification and remaining evidence gaps](../docs/testing/expanded-lego-catalogue-milestone-2.md).

For `15068`, the retrieved record was BrickLink's
[Slope, Curved 2 x 2 x 2/3](https://www.bricklink.com/v2/catalog/catalogitem.page?P=15068)
catalogue page (Item No. `15068`). The checked-in IDs are the complete intersection of that
page's **Known Colors** list with the project's versioned canonical colour catalogue. This is a
manual, versioned source snapshot: updating it means revisiting that exact Known Colors view,
mapping its names through `colors.py`'s explicit BrickLink colour IDs, and checking in the
resulting `verifiedColorIds`; the application never scrapes BrickLink at runtime.

For the wedge pair, the retrieved records were BrickLink's
[41769 right wedge plate](https://www.bricklink.com/v2/catalog/catalogitem.page?P=41769) and
[41770 left wedge plate](https://www.bricklink.com/v2/catalog/catalogitem.page?P=41770). Each
record's supported IDs are the complete intersection of its **Known Colors** list with the
project's canonical palette: `ldraw:0`, `ldraw:15`, `ldraw:71`, `ldraw:72`, `ldraw:4`,
`ldraw:320`, `ldraw:25`, `ldraw:14`, `ldraw:19`, `ldraw:70`, `ldraw:2`, `ldraw:288`,
`ldraw:27`, `ldraw:1`, and `ldraw:272`. Dark Brown (`ldraw:308`) and every palette colour not
in those two Known Colors lists remain unsupported.

This is a catalogue-history assertion only: a verified pair was manufactured. It does not
mean the pair is currently sold by LEGO, listed on BrickLink or Rebrickable, in stock,
affordable, or available in a particular country. No runtime catalogue lookup or scraping occurs.

Canonical `partId` and `colorId` values remain the application's stable identities: part IDs come
from this catalogue and colour IDs use the `ldraw:` namespace. BrickLink part IDs are explicit
catalogue fields, while BrickLink colour IDs are explicit fields in
`backend/app/conversion/colors.py`; neither is inferred from a canonical ID. Converted LEGO-model
JSON carries these mappings when known so the browser can produce a verified-manufactured sourcing
CSV. The CSV is not a BrickLink wanted-list import and does not make any availability claim.

Only `surface-grid-v4` artifacts carry `partColorVerificationVersion` and are eligible for the
purchase-ready CSV. The opt-in `surface-grid-v3` converter retains its historical one-plate brick
grid for compatibility; those placements are deliberately marked unsupported because that geometry
does not describe the manufactured brick identified by its part ID. Older artifacts that predate
catalog fields remain loadable and are shown as unresolved rather than being silently reclassified.

`ldrawId` is the explicit visual-source identity, not an alias for `partId` or `bricklinkId`.
For example, catalogue identities `41769` and `41770` render from LDraw's non-chamfer source
variants `41769a` and `41770a` respectively; the LDraw `b` files are separate chamfered visual
variants. See `part_geometry/README.md` for the source decision. Both catalogue entries remain
source-only with `fitterEnabled: false`.

Run the following from the repository root after changing it:

```powershell
uv run --project backend python scripts/build_lego_catalogue.py
```

The generated runtime file is `backend/app/conversion/generated_part_catalogue.json`; application code reads that file, not this source file. The builder rejects unknown or duplicate `verifiedColorIds`, and fitter-enabled parts with no verified colours. `fitterEnabled` controls whether the current converter may place a part. Catalogue membership does not imply fitter support or current marketplace stock. LDraw and BrickLink IDs identify different external ecosystems and must not be assumed equal.

## Milestone 3A visual-only batch

The current inventory is **24 central identities, 24 visual assets, and the same 15
fitter-enabled identities**. Parts `54200`, `3039`, `3298` and `50950` are registered
with `shape: "visual_only"`, `fitterEnabled: false` and no slope profile or fitter order.
This shape value means authored visual geometry exists but a physical body has not
been qualified. The builder rejects enabling it, adding a fitting profile, or omitting
its geometry/external mappings. Physical geometry requests fail explicitly instead
of receiving the generic box fallback. This uses the existing string field; no new
catalogue, identity registry, dependency or public transport field was introduced.
In particular, `3298` does not inherit `4286`'s `rise_33_3` contract.

On 2026-12-01 each exact BrickLink catalogue page's **Known Colors** section was
reviewed separately from its All and Popular menus and Lots For Sale. The HTML
`data-tab="Known"` entries agree with the labelled Known Colors section and link
to catalogue appearances (`catalogItemIn.asp?...&in=A`), rather than seller lots.
Only the intersection with `colors.py`'s existing explicit BrickLink mappings is stored.

| Canonical / BrickLink / LDraw ID | Supported canonical subset |
| --- | --- |
| 54200 / 54200 / 54200 | All 16 existing palette colours |
| 3039 / 3039 / 3039 | Existing palette except Dark Brown (`ldraw:308`) |
| 3298 / 3298 / 3298 | Existing palette except Dark Brown (`ldraw:308`) and Dark Green (`ldraw:288`) |
| 50950 / 50950 / 50950 | All 16 existing palette colours |

These are catalogue-identity colour claims, not proof of each underside mould in every
colour. Non-palette manufactured colours stay outside the catalogue; missing pairs
remain unsupported. The precise Known Colors names/external IDs, source URLs,
retrieval date and raw HTML hashes are retained in
[the provenance snapshot](../part_geometry/milestone-3a-provenance.json).
See [qualification and validation](../docs/testing/expanded-lego-catalogue-milestone-3a.md)
for geometry, variant caveats, hashes and the separate physical/mechanical blockers.
