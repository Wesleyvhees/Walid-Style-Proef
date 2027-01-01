# Contentmachine (Wes 2026-12-23: "richt het zo in en bouw de review-app")

Gebaseerd op een video over 21 video's/week met Claude, aangepast aan ons: **2 per dag (07:00 + 20:00), kwaliteit boven aantal, alles uit Wes' eigen ervaring.**

## Weekritme
| Wanneer | Wie | Wat |
|---|---|---|
| **Zondag** | Wes | Stuurt 2 screenshots: TikTok Studio → **Inspiratie** (wat mensen in zijn niche zoeken) + **Analyse** van de week (per video: weergaven, kijktijd, opgeslagen). |
| Zondag | Claude | Cijfers in `kijkcijfers.md` · trends + `wes-ervaringen.md` + `voorraad.md` + wat al gepost is (`gebruikte-beelden.json`, voorraad-status) → **weekplan** van 10–14 onderwerpen in `scripts/weekplan.md` (dagmix uit `contentplan.md`). Geen onderwerp dat al gepost is, tenzij als duidelijk vervolg. |
| Per opnameblok | Claude → Wes | **2–3 scripts tegelijk** (op verzoek), elk met 3 interviewvragen; na de antwoorden aanpassen met zijn letterlijke woorden. |
| Per opnameblok | Wes | **Batch-opname:** 2–3 video's achter elkaar in één sessie (bv. in de bus), upload naar Tiktok Rauw. |
| Per video | Claude | Montage (tt.py + studio), stills zelf checken, cover, **platformpakket TikTok + Instagram**, 1%-terugblik. |
| Per video | Wes | Kijkt de edit in de **review-app** (https://claude.ai/artifact/GDFRBJWVWJY7SNc1A9TQM6), tikt notities aan op tijd, kopieert en plakt de review in de chat → Claude past aan. "Akkoord, posten" = klaar. |

## Format (1% #12, 2026-12-23, op basis van kijkcijfers.md)
- **Standaard 10–15 s (±30–45 woorden), één punt per video.** Data: 12 s → 70–78% bekeken; 22–34 s → ±20%. Meer stof = twee video's.
- **Seconde 0–1:** de eerste zin is het herkenbare probleem of het verrassende getal, met beweging of een voorwerp in beeld. Geen serienaam, geen aanloop, geen "dag X" als hook.
- **Onderwerp uit wat mensen zoeken** (Inspiratie-screenshot): zoekbare vraag als titel ("hoeveel stappen per dag…"), niet "dag 25".
- **Max 3–4 effectmomenten** naast hook en volgstempel; liever één sterk beeldmoment dan zes effecten. QA meldt >16 s en >4 effecten.
- Referentie: beste video ooit "30 minuten lopen" (±7.000): kort, één getal, alledaags zoekbaar onderwerp.

## Vaste mix per week (Wes 2026-12-24)
- **2 video's per dag** (07:00 + 20:00), in de planner.
- **Voeding blijft de kern** ("mijn focus ligt echt op de voeding"): structuurtjes, makkelijke tips, simpele recepten.
- **1 recept per week** (simpel, past bij de bamibak/mealprep-lijn).
- **1 gymvideo per week** (Wes: "dat vind ik ook wel echt heel leuk"): gym als plek, bv. een voedingstip tussen twee sets; geen oefening-uitleg nodig. Gevarieerde plek tegen "steeds dezelfde omgeving".
- **1 identiteit-video per week** (ochtend).
Vanaf het weekoverleg van zo 27 dec in het plan.

## Identiteit-video (1x per week, ochtendslot, 2026-12-23)
Praat tegen wie de kijker is of wil zijn ("Er is een zeldzaam soort mens…"), uit Wes' eigen ervaring, eindig met een deel-zin ("Stuur dit naar iemand die dat is"). Inclusief en rustig: nooit neerkijken op wie het nog niet lukt, geen hustle. Meten: gedeeld in de Analyse.

## Weekplanner (2026-12-24, Wes: "dat ik kan zien welk script we vandaag op gaan nemen")
Artifact https://claude.ai/artifact/R2gV4xyyyR4RBLkD9RzBvD (bron `planner/index.html`, slug c297678a-1493-4af6-a900-978c0555a65e). Per dag de scripts met hook, script groot, in beeld, opname-tips, interviewvragen en afvinken (opgenomen/TikTok/Instagram, localStorage). **Elke zondag** na het weekoverleg het `WEEK`-object bijwerken en de artifact opnieuw bijwerken (publish_files met slug + base_version). Ook tussendoor bijwerken als een script klaar of gewijzigd is.

## Open vraag (1% #14, 2026-12-27)
Hook = open vraag, antwoord pas in de laatste 3 s (bewezen: "Wat verbrandt het meest?" 9,0 s kijktijd vs "5 tips" 4,8 s). Vraag-video 20–25 s mag; tip-lijsten alleen als vraag ("Welke van deze 3 werkt het best?").

## Antwoorden en feedback uit de planner (2026-12-27, Wes: "dat ik de vragen ook kan beantwoorden in de HTML")
Planner heeft capability `db` + `dictation`. Per idee: antwoordvakjes per vraag + 🎤 inspreken + "Stuur antwoorden naar Claude" → db-doc `antwoorden/<id>` {id,title,vragen,antwoorden,updated}. "Klopt er iets niet?" → `feedback/<id>`. Lezen: `db_list` slug c297678a-1493-4af6-a900-978c0555a65e, collection `antwoorden` / `feedback`. Zegt Wes "antwoorden staan erin" → lezen, letterlijk in `wes-ervaringen.md` (gevoelige dingen NIET, die gaan naar privé-Drive), dan script. Zonder db (bv. buiten Claude geopend) kopieert de knop de tekst als terugval.

## Script 3-check (bij elk script, vóór versturen)
1. **Klopt elk feit?** Getallen met bron of berekening (bv. MET-tabel, op Wes' gewicht 78 kg / 1,83 m). Twijfel = weglaten of vragen.
2. **Wekt het interesse?** Hook = herkenbaar probleem of verrassend getal in seconde 0–1, één kern, loop terug naar de hook.
   - **Reloop (1% #11, 2026-12-23):** elk script krijgt precies **1 curiosity reloop** rond 40–60% van de video, in Wes' eigen woorden. Soorten: *ontbrekend stuk* ("Maar dit vertelt niemand je." · "Eén ding vergeten de meeste mensen.") · *escalatie* ("Maar dat is nog niet het ergste." · "En nu komt het.") · *methode* ("Zo doe ik het precies." · "Dit is wat het laat werken."). Of een eigen draai ("Dat dacht ik ook." · "Saai, zeg je?"). Max 1 per video (rustig, niet verkoperig). In de montage: pop of zoom-punch op de reloop-zin. Meten: deel bekeken / kijktijd in de wekelijkse Analyse.
3. **Snapt een beginner het?** Geen vakjargon zonder uitleg, één boodschap, haalbaar advies (visie: gezond, geen crashdieet).

## Platformpakket (bij elke video)
- **TikTok:** vaste SEO-kopieerformaat (beschrijving kort, trefwoorden, ±10 verborgen woorden, 3 hashtags, checklist).
- **Instagram (Reels):** langere beschrijving met trefwoorden in de tekst, "Sla op voor later 📌", vraag + 👇, 3–5 hashtags; "Ook delen in feed" aan; cover uit camerarol; zelfde final.mp4 (geen TikTok-watermerk). Andere tijd dan TikTok (paar uur ertussen). Profiel: @wes.built.
- Nergens accenten op de e.

## Wat we bewust NIET overnemen
- 3 video's per dag / 21 per week: past niet naast werk en het interview-eerst-principe.
- Meerdere montagesessies tegelijk: niet nodig.

### Direct naar Claude (2026-12-29)
Wes: "ik wil dat ik gewoon in de weekplanner het door kan sturen en dat je het meteen aanpakt". De knoppen "Stuur antwoorden naar Claude" en "Stuur naar Claude" (klopt niet) slaan op in de db én sturen een comment-to-Claude (capability `comments`), die deze chat wakker maakt. Werkwijze bij zo'n wake: `read_comments` → antwoorden verwerken (wes-ervaringen.md letterlijk, script in voorraad.md met unieke code, planner WEEK bijwerken + republish, commit/push) → kort `reply_comment` in de thread ("Script staat erin"). Geen terugkeer naar het gesprek nodig.

### Inspiratie: "Script in reverse" + "So what?" (analyse 2027-01-01, video van een andere maker, Engels, 2:12)
- Opbouw: belofte-hook (0–8 s: "het meest nuttige scriptprincipe… ga viraal") → clip van een bekende maker als bewijs (Adley: "ontwerp eerst de comments, dan de video") → uitleg in eigen woorden → tweede principe (Tom Boyd: "So what? Wat doet de kijker ermee?") → oproep: opslaan + comments.
- Beeld: grote titel bovenin ("The Adley Scripting Principle (10/10)"), citaat-clip als kaart, later een wit 'dia'-scherm met rode kernzin die per zin verandert, ondertitels woord voor woord. Elke 10–30 s een beeldwissel.
- Wat wij overnemen: (1) per script vooraf "welke reactie wil ik in de comments?" en (2) "So what: wat doet de kijker morgen anders?". Past bij 1% #14 (open vraag, antwoord op het eind). Niet overnemen: 2+ minuten praten, Engelstalige belofte-hooks ("ga viraal").
