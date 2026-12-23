# 1%-verbeterlog (Wes 2026-11-30: "elke keer verbeteren, verbeter daar 1% van")

Na elke video: ✅ wat ging goed · ❌ wat ging niet goed · 🔧 één 1%-voorstel. Na "verbeter" komt het hier (nieuwste bovenaan).
Bij de volgende video checken: is de vorige 1% gelukt? → kolom "Gecheckt".

| # | Datum | Na video | 1%-verbetering | Waar vastgelegd | Gecheckt |
|---|-------|----------|----------------|-----------------|----------|
| 8 | 2026-12-20 | Loopband (geen getal in beeld; topper '30 min lopen' had wél een getal) | Beweeg-/stappenvideo's krijgen altijd één echt getal in beeld als teller (stappen, minuten, km) — alleen Wes' echte getal (display/app), nooit schatten. Geen getal bekend → vóór het renderen 1 vraag aan Wes. Scripts/opname-tip: 'film 1 s het display scherp' | SKILL.md (1%-regels), lessen.md | volgende beweeg-video |
| 7 | 2026-12-17 | Grip op kerst deel 4 (Wes sprak de oude voorraad-opening in, opname 27 s → veel inkorten) | Nieuw `tt.py voorraadcheck <project> <code>`: gesproken tekst vs script in `scripts/voorraad.md`, per afwijking tijd + seconden, extra woorden als knip-kandidaat. Direct na `prepare` draaien en de afwijkingen in het opleverbericht noemen | `tt.py voorraadcheck`, SKILL.md | ✅ dag 25: check draaide direct na prepare (33% gelijk, Wes improviseerde), 'dat klopt zeker en' als knip-kandidaat eruit |
| 6 | 2026-12-15 | Grip op kerst deel 3 ("110 kilo" stond ongemerkt in de ondertitels) | QA meldt kilogetallen en afvallen/gewichtsverlies in de ondertitels als FYP-risico; vóór het renderen aan Wes voorleggen (weghalen of bewust laten staan) | `studio/qa.mjs`, SKILL.md (FYP-veilig) | ✅ deel 4: check draaide, geen melding (niets in de tekst) |
| 5 | 2026-12-02 | Slimmer 2.0 dag 27 v2 (Wes: "complimenten") | Elke video start met het hoogtepunt (koude opening), uitleg daarna; nieuw commando `tt.py hookfirst` | `tt.py hookfirst`, SKILL.md | volgende video |
| 4 | 2026-12-02 | Slimmer 2.0 dag 27 (ontbijt pas op 5 s in beeld, kern pas na 6 s) | Eet-video's: eten vanaf frame 1 in de hand voor de lens + kern in zin 1; anders koude opening overwegen; tip vooraf bij opnames zonder script | SKILL.md (1%-regels), scripts (▶ ACTIE-regel) | volgende eet-video |
| 3 | 2026-12-01 | Van nul naar grip dag 21 (hook in script had 6 woorden, pas QA ving het) | Hook in beeld max 5 woorden al in het script: `tt.py hookcheck` controleert de hele scriptbank; Slimmer 27-hook ingekort naar "[Trek] na het eten?" | `tt.py hookcheck`, SKILL.md (poort) | volgende script |
| 2 | 2026-12-01 | Kijkcijfers 9 video's (alle afhaken op 0:01–0:02; beste = snacken met rijstwafels in beeld) | Seconde 0–1: één korte tekst (max 5 woorden) + voorwerp/actie in beeld; serie-pil pas na 1,1 s; alledaags probleem/bekende mythe als onderwerp | `studio/qa.mjs`, `Scenes.tsx` (subAt), SKILL.md, lessen.md | ✅ dag 21: 1 tekst in seconde 0–1 (hook 4 woorden), gordel-actie frame 1; kijkcijfers 48 u volgen |
| 1 | 2026-11-30 | Consistentie VS snelheid (4 grote woorden met boem) | Max 2 grote woorden per video; boem alleen bij die 2, rest gedragen door acties/knippen | `studio/qa.mjs` (melding), SKILL.md, lessen.md | ✅ dag 21: 2 grote woorden (2 MINUTEN, KLEIN) |

## Wachtrij (volgende 1%-kandidaten, uit de terugblik)
- Effecten die reageren op Wes' acties (stuur slaan → schud, wijzen → iets verschijnt, gooien → vliegt weg).
- Per video één ding testen en na 48 uur de kijkgrafiek vergelijken (titel-de-hele-video loopt al).
- Botsingen hook/pop zelf laten zien door de QA (nu alleen in de stills).
- **#9 (2026-12-23, Wat verbrandt het meest) · cover leert [accent]** — Probleem: `tt.py cover --title "…[meest]?"` zette de haakjes letterlijk op de cover. Nu: woorden tussen [ ] worden groen (#A3B462) zoals in de hook, haakjes verdwijnen altijd. Getest: "Wat verbrandt|het [meest]?" → MEEST? groen. ✅
- **#10 (2026-12-23, Weer die bami) · elke video minstens één nieuw effect** — Wes: "ik wil niet dezelfde stijl, ik wil een verbeterde stijl". Nu: vóór de storyboard de vorige video van hetzelfde onderwerp/serie erbij pakken en minstens één effect kiezen dat daar nog niet in zat (bv. bami: reactie-hook, habitgrid, gedachtewolk met crack, checklist i.p.v. zoekbalk + kinetic). Nooit een kopie. ✅
