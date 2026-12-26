# Rich checklist with title progress

## Goal

On narrow screens the current leading percentage, bar and four-cell task markers consume label space. Readers should find the active task and see progress without an extra row or a leading icon. The existing native viewer reads the writer's lists, wraps tasks and lets readers search, scroll and follow changes. Keep those commands, bindings, ownership, recovery and lifecycle intact. No new dependency, client change, renderer or migration.

## What readers see

Use the approved [preview](title-fill.png) from b67f4d6 and the separate [row](rich-titles.json) and [fill](title-fill.json) captures from the investigation at c5327bb. Show one blank line between visible groups. Each bold heading starts with the title and ends with the right-aligned integer percentage. Reserve one space between them if possible, truncating the title first. Show the leftmost part of the percentage when it alone exceeds the width.

Fill the whole heading from the left, counting spaces and percentage cells. Use #234341 with #F1F4F7 text on filled cells. Inherit pane colors elsewhere for contrast on light and dark panes. This keeps the approved dark preview's pale text where the pane uses that foreground. Verify both themes on real clients before shipping.

A pinned fraction including zero wins. Otherwise divide completed plus half the active count by all items, with zero for empty groups. Use original totals while filtering. Round the fraction times each of 100 and pane width independently, ties up. Paint a wide glyph by its starting column and keep combining marks with their base.

Show dim ✓ completed rows, bold gold #FFCC33 on navy #204060 ▶ active rows and plain ○ pending rows. Include one space before the label and indent wrapped continuations two cells. End the active background at the last text cell. Clip markers safely when space runs out. Search underlines visible matched glyphs. Reverse the current result using default colors in preference to decorative colors. Clearing search restores all styles. Separators have no identity or match.

## Acceptance and rollout

Capture text and styled output together in an isolated native viewer. At widths 32 and 34, 0/25/50/75/94/100 percent fill 0/8/16/24/30/32 and 0/9/17/26/32/34 cells respectively. Check the first digit at 94%, final sign at 100%, and reset to zero. Compare the checklist and progress states together in Leaf.

After visual parity, verify navigation, narrow widths, Unicode and failure recovery. Then check both apps and compare cost against the original viewer. Keep shared installation unchanged until authorized client checks. Release only after client evidence, performance, installation and rollback checks pass.

## Narrow headings

Zero columns draw nothing. Reserve the full percentage first. If it fits, take the longest intact title prefix within max(0, width − percentage length − 1) display cells and pad to the percentage. Omit any wide glyph that cannot fit, keeping combining sequences intact. For Planning at 100%, widths 1 through 8 show `1`, `10`, `100`, `100%`, ` 100%`, `P 100%`, `Pl 100%`, `Pla 100%`. At width 6 東京 yields `  100%`.

## Alternatives

The earlier bar uses nine extra columns at width 20. Restrained ASCII markers reduce font risk but lose the approved active cue. Keep them as a fallback to evaluate if client tests fail. The approved blank line separates the next heading from wrapped labels. At 32 columns the short fixture saves one continuation and spends it on separation. In the long fixture two gaps reduce complete tasks from four to three (gallery.md). A rule in the heading would recover those rows but compete with the progress fill and reduce room for labels. Accept this density cost for group recognition and verify scrolling and follow on the phone.

## Risks and mitigations

Test inherited colors in both appearances and check glyph availability before delivery. Compare display width with source byte spans to catch clipping and displaced search highlights. Test clearing selection across the fill boundary. Reuse styles and cached layouts to bound redraw cost, then measure eight panes. Keep the existing validated, size-limited input and never interpret task text as styling commands. Use only synthetic captures for review.
