# Build notes — Thursday 3 December 2026 in one image

## Study: what the top entries (29 Nov) do better than our s29 v1

Looked at study/top1.png, top2.png, top4.png next to study/ours-s29-v1.png.

1. **Typography carries authority.** top1/top2 use a heavy slab/serif for the
   title and every headline, a clean sans for labels. Ours used Liberation-ish
   faces that read as "default system font". → Roboto Slab Black/ExtraBold for
   title + headlines, Inter for body/kickers/chips, Noto Serif SemiBold Italic
   for the red deck line under the title.
2. **Cards are full.** In top1 each card is kicker → 2-line headline → red key
   fact line → date/sources line, and the text block ends at the card bottom.
   Ours left 25–40 px of dead cream at the bottom of rows 2–3 and floated the
   sources. → every card is laid out from measured text; the slack is
   distributed, sources sit on the last baseline.
3. **Scenes are rich and specific.** top1's scenes have gradient skies, a
   skyline or horizon, a clear subject (ship on fire, parachute capsule,
   hemicycle) and a corner label (e.g. "14 KILLED", "LANDED 21:21 UTC").
   Ours were sparse flat blocks. → each scene: gradient sky, ground/sea,
   one big readable subject, detail at 2×, plus a dark fact chip.
4. **Hierarchy.** top1 has one dominant lead (hemicycle + seat bar). Our three
   leads were equal. Still keep 3 leads + numbers panel (Sum Up 26 recipe),
   but make lead scenes taller and headlines bigger.
5. **Timeline / numbers.** top1's timeline is one clean band with bold red
   times. Our numbers panel was cramped with tiny labels → 5 numbers, big
   slab digits, Inter labels, thin dividers.
6. **Bottom list.** top1/top4: numbered, city bold, short line, source in
   brackets right-aligned grey. Ours ran small and uneven. → 3 columns,
   region-coloured numbered bullets, measured to column width − 12 px.
7. **Map.** top1 map is simple, pins legible, legend in 2–3 neat lines. → land
   outline from land.geojson, numbered pins with clustered-Europe offsets,
   legend wrapped to fit.
8. **DATE CHECK box** must fit: measured and wrapped to 2 lines.

## Picks for 3 Dec 2026 (all from facts.md)

Picture stories (13):
1 Kyiv mall strike (S09, war) · 2 Bitcoin −13% (S52, markets) · 3 500 Gaza
peacekeepers (S15, diplomacy) · 4 Hormuz tanker mine (S17, CLAIM) · 5 Ebola
6,162 (S21, health) · 6 Europa Clipper flyby (S54, space) · 7 strongest El Niño
(S55, climate) · 8 Senate grills Huang (S46, tech) · 9 Denmark under French
nuclear shield (S01, defence) · 10 Kim state visit to Beijing (S31) ·
11 González returns to Venezuela (S49) · 12 SpiceJet halts flights (S26) ·
13 Thaksin acquittal upheld (S38, justice).

List stories (29): the rest of the 55 minus low-rank/duplicate items
(S03, S07, S13, S29, S30, S34, S35, S36, S37, S39, S43, S47 left out for space;
none is a lead-level story).

Numbers: 6,162 Ebola deaths · 74,809 Gaza killed · −13% Bitcoin · 20,000 tents
flooded · +3°C El Niño seas.

DATE CHECK: Wed 2 Dec items (Nepal flood toll, Kenya oil, Chameleone, Epstein
bill, NATO split), Tue 1 Dec Senegal boat; not yet: Fri 4 / Sat 5 items.

## Layout self-check

render.py records every text box it draws together with its parent panel.
After rendering it checks (a) each box lies inside its parent panel and inside
the 1024×1024 canvas and (b) no two text boxes overlap. It prints the number of
problems; the final render must report 0. It also asserts each card's last
baseline + 6 px margin fits inside the card.
