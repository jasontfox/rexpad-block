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
