---
name: tiktok-editor
description: Bewerkt ruwe TikTok/Reels-video's automatisch op basis van wat er gezegd wordt - mislukte takes en stiltes eruit, teksten, 3D-iconen en foto's die oppoppen bij de woorden, ondertitels met kernwoorden, zooms en geluidseffecten. Eerst een storyboard ter goedkeuring, daarna renderen; aanpassen met één zin ("maak het moody", "grotere ondertitels", "minder effecten"). Gebruik bij "bewerk <video> met tiktok-editor", "edit mijn TikTok", "maak hier een TikTok van" of een video in de Drive-map "Tiktok Rauw".
---

# TikTok-editor

Systeem in `tiktok-editor/` (Python-pipeline `tt.py` + Remotion-renderer in `studio/`).
Lees `tiktok-editor/README.md` voor het volledige storyboard-formaat.

## Zelf kiezen, geen keuzemenu meer (Wes 2026-12-01) — gaat vóór alle keuzemenu-regels hieronder
Wes: "met alle informatie die je hebt de effecten uit laten kiezen, dan hoef ik de keuze niet meer te maken; jij weet welke goed werken".
Dus: prepare → tekst zelf verbeteren (afwijkingen melden in het opleverbericht) → effecten kiezen op basis van `kennis/kijkcijfers.md`,
`lessen.md` en de 1%-regels → storyboard → stills zelf controleren → renderen → video + covers + SEO-pakket + 1%-terugblik, met een
korte tabel "tijd → wat ik koos → waarom". Geen keuzemenu, geen vragenlijst (alleen bij echte twijfel). Het keuzemenu blijft bestaan als Wes er zelf om vraagt.

## Werkwijze zonder toestemming (sinds 2026-11-05)

Wes: "je hoeft me geen toestemming meer te vragen". Voer de stappen direct uit en meld kort wat je doet. Vaste keuzemomenten
blijven: (1) tekst ter controle, (2) vragenlijst vóór het storyboard (mag in één AskUserQuestion samen met de tekstcheck),
(3) fotokeuze als er foto's zijn. Daarna storyboard → eigen controle met stills (niet naar Wes) → renderen → zelfcontrole → video + SEO-pakket sturen,
zonder tussendoor te vragen. Alleen vragen bij echte twijfel of iets onomkeerbaars.

## FYP-veilig (Wes 2026-11-24: video geblokkeerd voor de For You-pagina) — gaat vóór alles
TikTok haalt video's van de For You-pagina bij (mogelijk) schadelijk gewichtsmanagement, voor/na-transformaties en "ideale" lichamen; de check leest
tekst in beeld, ondertitels, gesproken tekst en hashtags. Dus: geen kilo's/gewichtsgetallen of "afvallen" in hook, cover of grote tekst in beeld; geen
weegschaal in beeld; voor/na-lichaamsfoto's niet als hoofdboodschap en nooit met getallen; framing = gezondheid, energie, kracht, gewoontes, progressie.
Geen #afvallen/#gewichtsverlies. Scripts: check elk script hierop vóór je het stuurt.
**1% #6 (2026-12-15):** QA meldt `FYP-risico` bij een kilogetal of afvallen in de ondertitels; leg dat vóór het renderen aan Wes voor (weghalen of bewust laten staan).

## Stijl "Donker Bewijs" — vaste stijl voor Slimmer 2.0 en 75 kilo blauwdruk vanaf 2026-11-10 (Wes: "maak een stijl die we vanaf nu gaan gebruiken")

Gaat vóór alle oudere effectregels voor deze twee series. Alles donker (zwart, witte tekst, groen #A3B462 als accent), nooit wit.
Oude effecten (labels, stempels, emoji-icoontjes, tip-kaart, stack, checklist, fotokaartjes) **niet meer gebruiken**; wel blijven:
ondertitels (met `"marker": true` = groene markeerstift onder de kernwoorden), hook + serienaam-pil (y 300), volg-stempel boven het hoofd.
Kies één stijl en houd hem minstens twee weken vast (onderzoek: steeds wisselen is de grootste fout). Per moment in de video:
| Moment | Effect (beat-type, components/Dark.tsx) |
|---|---|
| mythe / fout / "hoeft niet" | `freeze` (beeld bevriest, zwart-wit, zoomt in, rode cirkel, onderschrift `caption`) |
| de vraag die mensen zoeken | `search` (donkere zoekbalk typt het hoofdtrefwoord, `suggestions`) |
| klap / contrast-woord | `kinetic` (één woord schermbreed, beeld dimt, `sub` in groen) |
| "wat wel telt" / het antwoord | `zoomcard` (video krimpt tot kaart, `title` + `sub` erboven) |
| een getal | `counter` (rollende teller, `value` "1,6"/"388", `unit`, `sub`) |
| één kernwoord groot | `title` met `behind: true` (tekst áchter je hoofd; eerst `tt.py person`), donkere letters op lichte lucht, `pill` voor context |
| lijstje / voorbeelden | `notes` (donkere notities-app die afvinkt, `items` met `at`) |
Per video 5–7 van deze momenten, nooit twee tegelijk. Referentie: Slimmer dag 24 v2 (`voorbeelden/donker-bewijs-dag24/`).

## Systeem-upgrade 2026-11-10 (Wes koos alles uit de systeemanalyse) — gaat vóór oudere regels

- **Werkwijze (F1) — VERVANGEN 2026-11-11:** weer **altijd eerst het keuzemenu** vóór effecten (Wes: "eerst een keuzemenu voordat je überhaupt verder gaat met effecten toepassen, voortaan weer"). Oude tekst: bewerk zelfstandig volgens de vaste stijl van de serie (zoals blauwdruk dag 11) en lever op; Wes geeft daarna
  één feedbackronde. Keuzemenu alleen bij een nieuw effect of als Wes erom vraagt. De tekst die gehoord is staat in het opleverbericht
  (verbeterde woorden + wat er automatisch is weggeknipt), zodat Wes het kan nalezen.
- **prepare doet nu automatisch:** lichte stabilisatie (vidstab, ±3% uitsnede; `--no-stab`) en vulwoorden/dubbele woorden/gemompel
  eruit (`--keep-fillers` om te houden). Meld wat eruit is ("Vulwoorden/verspreken eruit: …").
- **render.mjs doet nu automatisch:** eindcontrole `qa.mjs` (buiten beeld → schuiven, over ondertitels → omhoog, over gezicht → boven
  het hoofd als er plek is, anders melden; achter TikTok-knoppen melden; verborgen ondertitelwoorden melden). Lees de QA-regels en los
  elke melding op vóór het opleveren. Export crf 16. Geluidseffecten die op een woord vallen ±40% zachter; opstapelende labels klikken.
- **Wandelen / camera beweegt / gezicht schuift weg:** `prepare --no-stab --tempo 1`, dan `tt.py facelock <project>` (gezicht rustig vast, schrijft layout.json), daarna pas `drop` en `tempo` (na drop/tempo de layout.json van facelock mee verschuiven).
- **Voorraad-check (1% #7, 2026-12-17):** komt de video uit `scripts/voorraad.md` (K-, A-, C-codes): direct na `prepare` `tt.py voorraadcheck <project> <code>` en de afwijkingen (met seconden, extra woorden = knip-kandidaat) in het opleverbericht noemen.
- **Script-check (A3):** komt de video uit de scriptbank: `tt.py scriptcheck <project> <serie> <dag>` en noem de afwijkingen in de tekstcheck.
- **Cover (D1):** `tt.py cover <project> --title "<hook kort>" --sub "<serie> · dag X" (altijd de VOLLEDIGE serietitel, bv. "Slimmer eten, drinken en trainen 2.0 · dag 26"; Wes 2026-11-18) --font <Inter-Variable.ttf | BarlowCondensed-BlackItalic.ttf> [--zwartwit]`
  (Barlow voor Van nul naar grip, in kleur sinds 2026-12-10; `--zwartwit` alleen op verzoek) en stuur `cover.jpg` mee: Wes kiest hem bij het posten als omslag.
- **Hashtags (G2):** altijd door `tt.py hashtags …` (kleine letters, geen accenten: #calorieenindrinken).
- **SEO-pakket = kopieerformaat (Wes 2026-12-10, vast):** Beschrijving (1 codeblok) · Trefwoorden (elk een codeblok + alles in één) · Verborgen woorden (±10, elk een codeblok + alles in één) · Hashtags (1 codeblok, 3 tags) · post-checklist op één regel. Nooit als lopende tekst.
- **Post-checklist (D3/B4)** onder elk SEO-pakket: HD-upload aan · TikTok-ondertitels uit (anders dubbel) · cover.jpg als omslag ·
  trending TikTok-geluid toevoegen op 1–5% (geen muziek in de video zelf) · locatie = de stad waar Wes is (nooit een exacte plek; Wes 2026-12-01) · bij Creator Search Insights: #CreatorSearchInsights laten staan en een NEDERLANDSE zoekterm kiezen · zelf de eerste reactie plaatsen en vastpinnen ·
  na 2 dagen screenshot van de kijkgrafiek sturen.
- **Kijkcijfers (D2):** elke screenshot die Wes stuurt in `kennis/kijkcijfers.md` zetten: per video de seconde waar kijkers afhaken +
  wat er op dat moment in beeld/tekst gebeurde; na elke 3 video's de regels bijstellen en melden wat er verandert.
- **Eigen B-roll (E1):** clips van Wes in Drive-map "Tiktok B-roll" (zoek met search_files); gebruik ze als tussenbeeld in plaats van
  stockfoto's waar het past. **Eigen foto's (E2):** map "Wes fotos" (submap van Tiktok Rauw, zodat de downloadlink werkt); nooit in git.

## Visie-check bij elk beeld (Wes 2026-12-19: "je bent slim genoeg, daar moet ik je niet elke keer op sturen")
Vóór het renderen elk beeld langs: past het bij Wes' visie als gewichtsconsulent? Neutraal voorbeeld = gezond, gebalanceerd bord; fastfood/snoep alleen als de tekst letterlijk over die fout gaat. Twijfel → vervangen, niet vragen.

## Leren (altijd, bij elke video)

- **Vóór het bewerken** lees je `tiktok-editor/kennis/lessen.md` (feedback van Wes, nieuwste eerst) en
  `tiktok-editor/kennis/onderzoek.md` (onderzoek naar top-creators). Lessen gaan vóór algemene regels hieronder.
- **Na elke feedback** van Wes: voeg bovenaan `lessen.md` een regel toe
  (`datum · video · wat Wes zei → nieuwe regel`), pas zo nodig deze skill of de code aan, commit en push.
- **Onderzoek bijhouden**: elke 5 video's, of als Wes erom vraagt, opnieuw zoeken (WebSearch) naar hoe
  top-creators nu editen (nieuwe trends, wat uitgekauwd raakt). Werk `onderzoek.md` bij met bronnen en
  vertaal nieuwe inzichten naar concrete regels of code. Vermeld wat er veranderd is.
- Probeer per video minstens één ding beter te doen dan de vorige keer en noem dat bij de oplevering.
- **1%-terugblik (Wes 2026-11-30: "elke keer verbeteren; na elke video wat ging goed, wat niet, en dan verbeter je daar 1% van")**:
  sluit elke oplevering af met een korte terugblik — ✅ 2 dingen die goed gingen, ❌ 2 dingen die niet goed gingen
  (eerlijk, ook eigen fouten), 🔧 **één** concreet 1%-voorstel (klein, meetbaar, liefst in code/QA zodat het blijft).
  Zegt Wes "verbeter" → doorvoeren, in `kennis/verbeterlog.md` zetten (nummer, datum, video, wat, waar in het systeem),
  commit en push. Bij de volgende video controleren of de vorige 1% gelukt is en dat in de terugblik melden.
- **Seconde 0–1 (1% #2, kijkcijfers 9 video's: alle 9 verliezen de meeste kijkers op 0:01–0:02; beste = "Waarom je blijft snacken")**:
  maar **één korte tekst** (hook, max 5 woorden) in de eerste seconde; serie-pil komt automatisch pas na 1,1 s (`subAt`), stickers/pops
  pas na 1 s. In beeld vanaf frame 1 een **voorwerp of snelle actie** (rijstwafels, flesje, beker, klap). Onderwerp = **alledaags
  probleem of bekende mythe van de kijker** (snacken, creatine), geen begrip ("consistentie") of algemene motivatie. QA meldt
  meer dan 1 tekst in seconde 0–1 en een hook van meer dan 5 woorden. **Hook (het onderwerp) blijft minstens 3 s staan** (Wes 2026-12-01),
  liefst tot ±3,5–4 s (kijkers haken af rond 3–4 s), en geen impact-woord of sticker eroverheen in die tijd; QA meldt een kortere hook. Geldt ook voor scripts: eerste regel + ▶ ACTIE met voorwerp.
- **Hoogtepunt eerst (1% #5, Wes 2026-12-02: "start de video met het hoogtepunt, dan blijven mensen hangen, daarna de uitleg. Dit heb je goed gemaakt")**:
  bij **elke** video zoek ik het sterkste moment (voorwerp/bewijs in beeld, de punchline of de verrassende uitspraak, ±1–2 s) en zet het
  vooraan: `tt.py hookfirst <project> <start> <end>` (knipt het naar 0 s; woorden, knippen en gezicht schuiven mee), daarna de beat-tijden
  omrekenen. De hooktekst in beeld past bij dat hoogtepunt. Controleer dat de zin na de knip nog loopt (hardop lezen). Scripts: schrijf
  het hoogtepunt als eerste zin. Referentie: Slimmer dag 27 v2 (`voorbeelden/slimmer20-dag27`).
- **Eet-/voorwerp-video's (1% #4, Slimmer 27: ontbijt pas op 5 s, kern pas na 6 s)**: Wes heeft het eten/voorwerp **al in zijn hand voor de lens
  vanaf frame 1** en zegt de kern in de eerste zin ("Dit eet ik elke ochtend."); uitleg ("gezond hoeft niet saai") komt daarna. In elk script
  met eten: eerste regel `▶ ACTIE: eten al in je hand, voor de lens`. Neemt Wes zonder script op, geef dan vooraf een tip voor zin 1.
  Bij het bewerken: komt het voorwerp later dan 1 s in beeld, overweeg een koude opening (het voorwerp-shot 0,5–1 s naar voren knippen) en meld het.
- **Echt getal bij beweeg-video's (1% #8, 2026-12-20)**: loopband/wandelen/stappen → één `counter` met Wes' echte getal (stappen, minuten, km van display of app; nooit schatten). Onbekend → vóór renderen 1 vraag. Opname-tip: film het display 1 s stil en scherp.
- **Cover-accent (1% #9)**: `tt.py cover --title "Wat verbrandt|het [meest]?"` → woorden tussen [ ] groen, zelfde kernwoord als de hook; `|` = eigen regelafbreking.
- **Altijd een stap beter (1% #10)**: pak de vorige video van hetzelfde onderwerp/serie erbij en kies minstens één effect dat daar nog niet in zat; nooit een kopie van een oude stijl.
- **Geen accenten op de e (Wes 2026-12-23)**: nergens é/è/ë/ê (Weer, niet Wéér) in beeld, cover, beschrijving of hashtags; QA meldt het.
- **Contentmachine (2026-12-23)**: werk volgens `kennis/contentmachine.md`: zondag weekplan uit Inspiratie + Analyse, scripts per 2–3 met de **3-check (feit · interesse · beginner)**, batch-opname, review via de review-app, en bij elke video het **platformpakket TikTok + Instagram**.
- **Reloop (1% #11)**: elk script 1 curiosity reloop op 40–60% (ontbrekend stuk / escalatie / methode / eigen draai), in de montage een pop of zoom-punch op die zin; zie `kennis/contentmachine.md`.
- **Kort en zoekbaar (1% #12)**: standaard 10–15 s (±30–45 woorden), één punt; seconde 0–1 = herkenbaar probleem/getal + beweging/voorwerp, geen serienaam; onderwerp uit Inspiratie; max 3–4 effectmomenten. QA en voorraadcheck waarschuwen.
- **Open vraag als hook (1% #14, kijkcijfers 23–24 dec)**: elk script opent met een open vraag ("Wat verbrandt het meest?") en het antwoord komt pas in de laatste 3 s. Een vraag-video mag 20–25 s (±75 woorden); geen "X tips" zonder vraag. QA en voorraadcheck waarschuwen.
- **Reactie + So what (1% #18)**: bij elk nieuw script in voorraad.md en in de planner de regels "Reactie die ik wil:" en "So what:" invullen (eerst het einde ontwerpen, dan de video). voorraadcheck waarschuwt als ze ontbreken.
- **Max 2 grote woorden per video** (1% #1): `pop` impact/big, `kinetic` en tekst-`flyin` tellen mee; QA meldt het als het er
  meer zijn. De rest van het tempo komt uit Wes' acties, snelle knippen en bewijs; boem-geluid alleen bij die 2.

## Interview eerst (Wes 2026-12-07: "ik wil dat je me voortaan interviewt voordat je een filmpje ontwerpt") — gaat vóór alle scriptregels
**Sinds 2026-12-11:** eerst een script VOORSTELLEN (uit `scripts/voorraad.md` of nieuw), dán 3 interviewvragen over zijn ervaring met precies dat onderwerp, dán het script aanpassen met zijn letterlijke woorden. Voorraadscripts zijn voorstellen, nooit definitief zonder interview.
Nooit meer een script of filmplan zonder interview. Vaste werkwijze (bewezen bij Van nul naar grip dag 23: vaak opgeslagen, gedeeld, geliket):
1. **Interview: 3 korte vragen** over zijn eigen ervaring, passend bij het moment van de dag (contentplan) en waar hij nu is (lopen, auto, keuken):
   - Wat doe jij hier/nu en waarom? (zijn gewoonte = ik-bewijs)
   - Hoe was dat vroeger / wat ging toen mis? (contrast, zonder slaap of rust af te keuren)
   - Wat zeg je tegen iemand die het excuus "…" heeft? (zijn harde, eerlijke oplossing)
   Spraak mag; geen nieuwe vragen verzinnen als de antwoorden al genoeg zijn. Antwoorden letterlijk in `kennis/wes-ervaringen.md`.
2. **Formule die werkt (dag 23)**: hook = herkenbaar excuus van de kijker als vraag (max 5 woorden) → meteen een confronterende maar
   haalbare klap in zijn woorden → ik-bewijs (zijn gewoonte, "ook als het regent") → harde, eerlijke keuze als afsluiter
   ("accepteer hoe het is") → loop. ±12–15 s, één actie per 2–3 s (wijzen, stilstaan, voorwerp), 2 grote woorden + kleine labels.
3. Script meteen terugsturen (telefoonbreed), daarna de normale poort (consulent? FYP-veilig? klinkt als Wes?).
Bij eigen opnames zonder script (zoals de bami-video): vóór het bewerken 1–2 vragen stellen als de boodschap of het bewijs onduidelijk is.

## Script-upgrade (Wes 2026-12-01: "onze scripts hebben een upgrade nodig… of moet ik het weer zelf verzinnen?") — gaat vóór oudere scriptregels

Oorzaak: ik begon bij de formule (hook, actie, loop) en plakte er een ervaring van Wes in; toen zijn ervaringen op waren, werd het
algemeen (snooze). Topper (wandelen, ±7.000 views) = zijn eigen verhaal + simpele oplossing met getal. Nieuwe volgorde:
1. **Grondstof eerst, van Wes**: hij verzint niets, hij vertelt (spraakmemo ±1 min of 3 korte interviewvragen van mij): wat liep hij
   tegen aan, wat vroeg een cliënt, wat dacht hij vroeger. Nieuwe ervaringen letterlijk in `kennis/wes-ervaringen.md`.
   Geen nieuw verhaal beschikbaar → geen script verzinnen, maar eerst vragen.
2. **Eerst 3 invalshoeken in één regel** (hook + welke ervaring), Wes kiest, dan pas het volledige script.
3. **Vorm van de topper**: herkenbaar probleem van de kijker → "ik dacht ook…/ik deed…" (zijn woorden) → één makkelijke oplossing
   (met getal als het kan) → loop.
4. **Poort vóór versturen** (alle 4 ja, anders niet sturen): echte ervaring of mening van Wes? · zou een gewichtsconsulent dit zo
   adviseren? · één makkelijke oplossing in 1 zin? · klinkt het hardop als Wes (`kennis/wes-woorden.md`)? Daarna pas de 1%-regels.
   Plus (1% #3): hook in beeld max 5 woorden → na het opslaan in de scriptbank altijd `python3 tt.py hookcheck` draaien.

## Werkwijze

1. **Klaarzetten** (eenmalig per sessie):
   `cd tiktok-editor/studio && npm install` en `pip install faster-whisper rembg[cpu]` (rembg alleen nodig voor cutouts).
   Netwerk nodig: drive.google.com, drive.usercontent.google.com, huggingface.co, raw.githubusercontent.com, api.openverse.org.
2. **Video ophalen**: zoek met de Google Drive-connector (`search_files`, map "Tiktok Rauw"),
   download naar de scratchpad:
   `curl -L -o ruw.mp4 "https://drive.usercontent.google.com/download?id=<ID>&export=download&confirm=t"`
3. **Voorbereiden**: `python3 tt.py prepare ruw.mp4 <project>` (niet spiegelen, tenzij de gebruiker erom vraagt)
   Haalt mislukte takes
   (herhaalde zinnen, laatste take blijft) en elke pauze > 0,08 s eruit (op basis van het geluid zelf), maakt `cut.mp4`, `words.json`, `transcript.txt`, `cuts.json`.
   Gebeurt automatisch in `prepare`:
   - **Schone stem**: gerommel en ruis eruit (±8 dB), scherpe s-klanken zachter, iets meer helderheid, milde compressor (`VOICE_AF` in tt.py;
     uit met `--no-voice`). Knippen gebeurt op het onbewerkte geluid, transcriberen op de schone stem. Eindvolume -14 LUFS zet `render`.
   - **Zachte knippen**: het geluid loopt bij elke knip 24 ms in elkaar over (geen klik, geen gaatje); beeld knipt op exacte frames.
     `render` zoomt na een knip om en om naar 108% rond het gezicht (`cuts.json`), zodat een jump cut voelt als een camerawissel.
     Niet sneller dan elke 0,8 s; niet bij virtuele camera's. Uit: `"jumpZoom": false`, anders: `"jumpZoom": {"to": 1.05, "minHold": 1.2}`.
   - **Woordtijden strak op de stem**: begin/eind van een woord schuift naar waar het geluid echt begint/stopt en grenzen tussen woorden naar
     het zachtste punt (niet bij muziek). Achteraf opnieuw: `tt.py retime <project>`. Ondertitels: max **3 woorden** per keer (`captions.maxWords`).
   Vereist: `pip install "opencv-python-headless==4.10.0.84"` (OpenCV 5 heeft geen gezichtsdetectie meer).
   Controleer `words.json` op samengeplakte woorden en spraakfouten; verbeter met `tt.py fixwords <project> "juiste zin"`.
   **Muziek eronder** (prepare meldt "Muziek gedetecteerd"): controleer de lengte na het knippen. Bij poses/body checks: vraag of pauzes
   blijven (`--keep-pauses`). Daarna `tt.py beats <project>` en `"beatZooms": {"every": 2, "to": 1.04}` in storyboard.json voor zooms op de maat;
   leg ook pops/stempels op beat-tijden uit `beats.json`.
   **Lengte-check**: is er na het knippen minder dan 60% over, stop en kijk waarom vóór je verder gaat.
   **Kookvideo / laten zien** (veel stukken zonder praten): `prepare --keep-pauses`, daarna `tt.py speedup <project>` (korte pauzes eruit,
   stiltes > 1,5 s 3× versneld met zacht geluid, woordtijden mee omgerekend). Controleer daarna door `cut.mp4` opnieuw te transcriberen en te vergelijken.
   **Meerdere takes** (bv. video 1–8 = één zin per take): `prepare` per take, daarna `tt.py combine <project> <take1> … <takeN>`.
4. **Keuzes voorleggen** (zie hieronder) en daarna **storyboard schrijven**: lees `transcript.txt` + `words.json`, bepaal per zin wat
   de kijker moet voelen/onthouden en schrijf `<project>/storyboard.json` (regels hieronder).
   Geef elke beat een `note` met het waarom.
5. **Beelden ophalen**: `python3 tt.py assets <project>`. **Elke video andere plaatjes**: `assets` slaat beelden over die al in een andere video zaten
   (register `tiktok-editor/kennis/gebruikte-beelden.json`, wordt na elke render bijgewerkt) en waarschuwt bij ⚠. Los elke ⚠ op
   (andere `pick`, andere zoekterm of ander icoon). Ook iconen: kies bij voorkeur iconen die nog niet in het register staan. Bekijk bij elke foto de
   `assets/kandidaten/<zoekterm>/sheet.jpg` en zet `"pick": n` op de beste; draai `assets` opnieuw.
   Geen goede foto? Andere zoekterm (Engels werkt het best) of vervang door een emoji-beat.
6. **Controleren**: `node studio/render.mjs <project> --stills 1.2,5,9` en bekijk de stills
   (overlap met gezicht, leesbaarheid, safe zones).
7. **Storyboard tonen**: `python3 tt.py storyboard <project>` en publiceer `storyboard.html` als Artifact,
   zodat de gebruiker het op de telefoon kan bekijken. Vraag om akkoord of één zin feedback.
   (Wil de gebruiker meteen resultaat, render dan direct en stuur het storyboard mee.)
8. **Renderen**: `python3 tt.py render <project> --out "<project>/<titel> - bewerkt.mp4"`,
   controleer een contactsheet van de output, stuur het bestand met SendUserFile.
9. **Feedback in één zin** → pas `storyboard.json` aan → stills → opnieuw renderen.

## Series en templates (eerst bepalen!)

Wes heeft drie TikTok-series, elk met een eigen vaste template (`tiktok-editor/templates.json`).
Zet in `storyboard.json` altijd `"template": "<naam>"`; `render.mjs` zet dan de stijl en **laat effecten weg die niet bij de serie passen** (met waarschuwing).
Vraag bij een nieuwe video als eerste keuze bij welke serie hij hoort (of leid het af uit de tekst en laat het bevestigen).

| Template | Serie | Wat wel | Wat niet |
|---|---|---|---|
| `nulnaargrip` ✅ goedgekeurd, vast | **Van nul naar grip** (motivatie, dag X) — bouw elke aflevering exact als `voorbeelden/nulnaargrip-dag11/storyboard.json` (**harde look in KLEUR sinds 2026-12-10** (Wes: "voortaan in kleur"): kleur met contrast, donkere rand, lichte korrel; neem de `overrides` met grayscale uit dag 11 NIET over; harde impact-woorden boven het hoofd met boem) (opbouw in `templates.json` → `vast`) | Witte ondertitels, `pop` look **`impact`** (groot wit woord slaat neer, witte lijn, holle echo), hook = pakkende uitspraak met pill "Van nul naar grip dag X", `label`, zooms, whoosh (niet op zooms) | Geen geluid op zooms, geen kleur, geen 3D-iconen, foto's, achtergronden, meters, grafieken, stempels of stickers |
| `slimmer20` ✅ goedgekeurd | **Slimmer eten, drinken en trainen 2.0** (uitleg) — bouw elke aflevering als `voorbeelden/slimmer20-dag22/storyboard.json` (opbouw in `templates.json` → `vast`) | Hook = pakkende uitspraak met pill "Slimmer 2.0 dag X", MYTHE/FEIT-stempel, labels + 3D-iconen per punt, grafiek bij getallen, typend tip-kaartje, `checklist` bij een opsomming (komt terug bij de afsluiter), 1 cutaway, groene stickers, volg-stempel | — |
| `nieuweeffecten` | **Nieuwe effect template** (17 effecten uit Wes' voorbeeldvideo, 2026-11-05) — referentie `voorbeelden/nieuweeffecten-demo/storyboard.json` | `orbit`, `couchwall`, `uiworld`, `framebreak`, `digitalzoom`, `phone`, `checklist`, `headlines`, `zoomcut`, `linechart`, `pullback`, `greenscreen`, `papercut`, `doodle`, `vertigo`, `cover`, `glass` + teller (`pop` look `counter`, "03/17"). Elk 1 tot 2 s. Effecten met uitsnede: eerst `tt.py person` (vertigo maakt ook `plate.mp4`) | Geen jump-zoom (eigen camerabewegingen) |
| `blauwdruk75` | **De 75 kilo blauwdruk** (tips om geleidelijk af te vallen) | Layout van de cardio-video (goedgekeurd), plus per tip een `pop` look `label` "Tip 1", "Tip 2" … bij het begin van elke tip | — |
| `los` | Losse video (bv. "Mijn shape na de vakantie") | Vrije keuze binnen de vaste indeling | — |

- **Template aanpassen ≠ video opnieuw maken**: past Wes iets aan in een template, werk dan `templates.json`, deze skill en `lessen.md` bij en push,
  maar render bestaande video's **niet** opnieuw. Het geldt vanaf de volgende video van die serie (tenzij Wes vraagt om opnieuw te renderen).
- Indeling tot nu toe: "Van nul naar grip dag 10" = `nulnaargrip`; "Cardio maakt je niet strak" = `blauwdruk75`; "Mijn shape na de vakantie" = `los`.
- `impact`-woorden: standaard net boven de ondertitels; valt dat over het gezicht (bv. in de auto), dan boven het hoofd (y ±430) en de hook eerder laten eindigen.

## Vragenlijst vóór elke bewerking (verplicht)

Wes wil bij **elke** video eerst een uitgebreide vragenlijst met opties en voorbeelden, en pas daarna bewerken.
Het **bewerkingsmenu** met alle opties, codes en voorbeeldbeelden: https://claude.ai/artifact/3en4hgpLa7NrA616RPaHkK
(codes S, D, H, T, B, G, C, K, A, O, E). Stuur die link altijd mee bij de eerste vraag, en zeg dat hij ook direct codes mag noemen
(bv. "S3 D2 H1 T2+T4 B4 G1 K2 A1 O1 E1") of "jij kiest".

Werkwijze:
1. Eerst `prepare` (knippen + transcript), zodat de vragen over de echte inhoud gaan. Lees de tekst; check de lengte.
1b. **Tekst ter controle (verplicht, vóór de vragenlijst):** typ de volledige tekst uit, per zin met tijdstip
   (`[0:05] …`). Verbeter eerst zelf duidelijke spraakfouten; zet elk aangepast woord **vet** met erachter wat de
   spraakherkenning hoorde (bv. **craving** (gehoord: kreeving)). Vraag Wes de tekst goed te keuren of te verbeteren.
   Pas na zijn akkoord: `tt.py fixwords` met de goedgekeurde tekst en daarna de vragenlijst.
1c. **Effectvoorstel (verplicht, Wes 2026-11-05):** bekijk zelf welke effecten bij de soort video (praten, kookvideo,
   body check, buiten/binnen, statief of uit de hand) en bij de tekst passen, uit alle templates incl. de **Nieuwe effect template**
   (N1–N17). Leg per zin een voorstel voor (tijdstip → effect → waarom), met 2–3 alternatieven waar het twijfel is, en overleg met Wes
   vóór het storyboard. Let op: vertigo alleen bij statief; effecten met uitsnede kosten ±2 s per frame rekentijd (noem de verwachte duur).
   **Altijd via het keuzemenu, bij elke nieuwe video (Wes, 2026-11-05)** — dit vervangt de losse AskUserQuestion-rondes voor effecten: zet het voorstel in
   `<project>/voorstel.json` (formaat: zie `voorbeelden/keuzemenu-voorstel.json`; `groepen` = keuzes voor de hele video zoals hook,
   geluid, einde; `momenten` = per zin met `still` en `opties` {id, code, label, uitleg, advies}), draai `tt.py keuzemenu <project>`
   en publiceer `keuzemenu.html` op de vaste link **https://claude.ai/artifact/HLNEnybLz1nj9jvo4sjYPm** (Artifact publish met `url`,
   eerst `action: read`; capability `db` blijft staan). `project` uniek per video. Wes klikt aan, tikt Versturen en zegt "keuzes klaar";
   lees dan `ArtifactData get` collection `keuzes`, doc_id = project (veld `sel` per blok, `notes`, `tekst` = samenvatting) en bouw
   het storyboard daarop. Voorbeeldbeelden per code staan in `kennis/menu/thumbs/` (bijwerken met `kennis/menu/make_thumbs.py`).
2. **Ronde 1** (AskUserQuestion, 4 vragen, telkens 3–4 opties met `description` en waar nuttig `preview` met tijdstip + effect;
   aanbevolen optie eerst met "(Aanbevolen)"):
   - **Serie/template** (S1 Van nul naar grip, S2 Slimmer 2.0, S3 75 kilo blauwdruk, S4 los). Aanbevelen op basis van de tekst.
   - **Doel** (D1 kijktijd, D2 reacties, D3 volgers, D4 vertrouwen/uitleg).
   - **Hook**: 3 concrete hook-teksten uit déze video die een vreemde in 1 s snapt (zie "Hook in de eerste seconde"): H1 mythe + stempel,
     H3 vraag/uitspraak aan de kijker, H4 eerlijke titel; serie + dag altijd klein in de pill. Met de echte tekst in label/preview.
   - **Knippen** (K1–K5), met de gemeten lengtes (bv. "15,7 s → 12,2 s").
3. **Ronde 2** (alleen opties die binnen de gekozen template mogen; multiSelect waar logisch):
   - **Pop-tekst** (T1–T7) met per optie de concrete woorden uit de video (bv. "T4: '3 of 4' + 'keer per week' op 31,0 s").
   - **Beelden** (B1–B5) met 2–3 concrete beeldideeën per moment (bij S1: overslaan, niet toegestaan).
   - **Getallen/camera** (G1–G3, C1–C4) als de tekst getallen, een vergelijking of muziek heeft.
   - **Geluid** (A1–A3) en **Einde** (E1–E4).
4. **Ronde 3** (als er foto's zijn): stuur per moment het kandidatenoverzicht (A/B/C/D) en laat kiezen.
5. Storyboard schrijven op basis van de keuzes → zelf stills controleren (plaatsing, overlap met gezicht, ondertitels op één regel) → renderen.
   **Geen montageblad/montage-overzicht meer naar Wes** (2026-11-05: het keuzemenu vervangt het); alleen als Wes erom vraagt of bij een
   heel nieuw effect dat hij nog niet gezien heeft. In het antwoord bij de video: korte tabel tijd → wat je ziet.
6. Na de render: stuur de video met meteen het **postklaar pakket, SEO-geoptimaliseerd** (Wes, 2026-11-05), om te kopiëren:
   - **Trefwoorden eerst bepalen**: 1 **hoofdtrefwoord** (waar de video over gaat, zoals mensen het zoeken, bv. "motivatie om te sporten"),
     3–4 **secundaire** trefwoorden en 3–4 **long-tail** zoekvragen ("hoe blijf je gemotiveerd om te sporten").
     Nederlands, zoals mensen het in TikTok-zoeken typen; liefst woorden die Wes ook uitspreekt (ondertitels tellen mee).
   - **Beschrijving KORT (Wes 2026-11-19)**: max 2 korte zinnen + vraag (±150 tekens). Oud: hoofdtrefwoord in de **eerste zin** (die zie je in zoekresultaten), secundaire trefwoorden natuurlijk in de
     volgende 2–3 zinnen, serie + dag, en een vraag aan de kijker (reacties). Emoji spaarzaam. Geen merknamen tenzij Wes ze noemt.
   - **Altijd twee aparte kopjes (Wes 2026-11-09: "verborgen woorden ook altijd geven")**: **Trefwoorden** (hoofd + secundair) én
     **Verborgen woorden** (8–12: varianten, meervoud, spreektaal, schrijffouten, long-tail zoekvragen), allebei elk woord in een eigen codeblok, en daaronder per lijst nog één codeblok met alle woorden onder elkaar
     (Wes 2026-11-09: "los en alles in een keer").
   - **Verborgen woorden / trefwoorden**: **elk trefwoord in een eigen codeblok** onder elkaar, zodat Wes per woord op kopiëren kan tikken (Wes 2026-11-06)
     (hoofd + secundair + long-tail + varianten/meervoud),
     voor het zoekwoordenveld of onderaan de beschrijving onder een paar lege regels.
   - **Hashtags: precies 3** (Wes 2026-11-06): hoofdtrefwoord als hashtag, serie-hashtag, #wesbuilt; geen #fyp/#viral.
   - **Claude zorgt dat het hoofdtrefwoord in de video zit** (Wes: "daar moet jij voor zorgen"), niet Wes:
     bepaal de trefwoorden al **vóór de vragenlijst** (na de tekstcheck) en verwerk het hoofdtrefwoord in de tekst in beeld:
     in de hook of het pilletje eronder (pill met zoekwoord alleen buiten nulnaargrip; bij Van nul naar grip is de pill altijd "Van nul naar grip dag X" en komt het zoekwoord als label in beeld), en waar het past als impact-woord/sticker.
     Hook-opties in de vragenlijst bevatten het hoofdtrefwoord. Schrijft Claude het script, dan staat het hoofdtrefwoord letterlijk
     in de eerste of tweede zin.
   Daarna weer een vraag met opties wat beter kan.
- Antwoordt Wes met eigen tekst in plaats van een optie: lees het goed, volg wat hij echt bedoelt, en vraag door bij twijfel (met voorbeelden).
- Nieuwe effecten gebouwd? Voeg ze toe aan het bewerkingsmenu (nieuwe code + voorbeeldbeeld) en publiceer het opnieuw op dezelfde link.

## Wes.Built-montageregels (altijd toepassen)

Rol: compromisloze video-editor en retentiespecialist voor **Wes.Built**. Doel: kijker tot de laatste seconde vasthouden.

1. **Dead air eruit**: elke stilte, aarzeling en adempauze weg (`prepare`, standaard `--gap 0.08`). Tight, constante beweging.
2. **Micro-zoom om de 3–5 s** (100% → 110%, `ease: "punch"` of `"in"`, `to: 1.10`) en extra op cruciale momenten als visuele reset.
3. **Kinetic typography**: per zin 1–2 kernwoorden die groot oppoppen (`pop`, wit met groene accenten = preset `wesbuilt`),
   pop-in met lichte schaalvergroting op het moment dat het woord wordt uitgesproken. Nooit lappen tekst.
4. **Context-aware B-roll**: wat gezegd wordt direct koppelen aan een visueel element dat 1–2 s in beeld schiet
   en weer wegklapt (`image`, `emoji`, app-scherm zoals MacroFactor als eigen screenshot in de projectmap, grafiek, gym/wandel-beeld).
5. **Audio FX**: `whoosh` bij bewegingen en tekstwisselingen, subtiele `pop` bij keywords, `boom` op de punchline,
   `ding` bij een afronding; harde cuts zonder klik (crossfades van 24 ms zitten in `prepare`).

**Oplevering bij een tekst of video-idee** (zonder video): geen voorleesscript, maar een
**Tijdlijn & Montage-Instructieblad** als tabel met kolommen
`Tijdstip | Cuts & Pacing | Tekst-overlays (Keywords) | B-roll & Visuele Effecten | Audio FX`.
Bij een echte video: hetzelfde blad als storyboard, daarna renderen met dit systeem.

## Wes.Built-methode (afgeleid van analyse van Jesse's video's, verbeterd)

Jesse (fitness-uitleg, 40–55 s, talking head aan tafel) wisselt **elke 1,4–2,3 s** van beeld. Dat tempo nemen we over,
maar strakker uitgevoerd. Per video wisselen deze lagen elkaar af, nooit twee keer dezelfde na elkaar:

| Laag | Wanneer | Hoe (beter dan Jesse) |
|---|---|---|
| `hook` (vaste titel bovenin) | 0–6/8 s: de mythe of vraag, 2 regels, zonder "…", accentwoord tussen `*sterretjes*` (opmaak, verschijnt niet); `sub` = belofte ("wat het is + wat je moet nemen") | Strak getypeerd met geel accentwoord en een pill-ondertitel in plaats van platte tekst over het gezicht |
| `pop` look `stamp` | Op het moment dat de mythe genoemd/ontkracht wordt: "MYTHE" (#FF3B30) / "FEIT" (#34C759) | Stempel met inslag + `boom` |
| `scene` mode `cutout` | Analogieën en plekken ("zie je lichaam als een **tank**", "in de **gym**", "je **maag**") → jij uitgeknipt vóór dat beeld, 1,5–3 s | Schone AI-cutout met witte rand en schaduw + bewegende achtergrond (Ken Burns), i.p.v. ruwe uitsnede of rechthoek |
| `scene` mode `pip` | Schermen, producten, websites, app (MacroFactor), schema's → jij in afgerond kader ervoor | Kader met witte rand, schaduw, binnen de veilige zone |
| `cutaway` | Concreet ding of actie ("weegschaal", "cardio", "maaltijden skippen") 0,6–1,2 s schermvullend, evt. met `label` | Ken Burns + snelle in-zoom, eigen clips/rechtenvrije foto's i.p.v. stock met watermerk |
| `image` | Voorbeeld/ding erbij terwijl jij in beeld blijft | Fotokaart die oppopt en weer wegklapt |
| `chart` | Zodra er getallen vallen (gewicht per dag, grammen, %) | Geanimeerde staafjes die optellen, uitschieter in geel, i.p.v. een statisch zwart lijstje |
| `meter` | Een analogie die terugkomt (batterij, tank, meter): steeds hetzelfde graphic met nieuw niveau op de woorden ("vol", "leeg", "aanvullen") | Live animatie groen→geel→rood met %, i.p.v. losse plaatjes (Jesse video 4) |
| `persona` | Jij stelt de vraag van de kijker ("maar wat dan?", "ja maar…") | Automatische close-up + scheef + label "jij:"; max 1–2× per video |
| `image` boven het hoofd | Formaat zonder achtergrondwissels: kaart (x 540, y ±230, w ±440) die elke 1–3 s wisselt | Nooit over ogen/mond |
| `emoji` / `pop` | Emotie en kernwoorden tussen de grote wissels door | Zie effectregels |
| Ondertitels | Altijd, 1–3 woorden per keer | Groter dan bij Jesse, kernwoorden geel (`captions.highlight`), altijd leesbaar |

Overgangen zijn **hard** (achtergrond/cutaway schiet in één frame in en uit, geen overvloeier): voorkeur van de gebruiker.
Effectdichtheid: **elke ~1,2 s iets nieuws** (bevestigd door de gebruiker bij dag 10).
Fotobronnen (alleen vrij te gebruiken zonder naamsvermelding: CC0 / publiek domein): **Wikimedia Commons** + **Openverse** (streng:
alleen echte foto's, geen tekeningen/prenten/oude scans/AI, niets ongepasts, groot), om en om 9 kandidaten per zoekterm. Pixabay komt erbij
zodra Wes `PIXABAY_KEY` heeft toegevoegd (de gewone sleutel op pixabay.com/api/docs/ bij Parameters → key; "full API access" is niet nodig).
Leveren beide banken niets bruikbaars (Commons 429 / Openverse 500 komt vaak voor), bied dan een 3D-icoon als alternatief aan.

Volgorde-ritme (herhalen): talking head + pop → scene/cutaway → talking head + emoji → image/chart → …
Een `scene` cutout vereist `tt.py person` (ISNet, ±1,8 s per frame; alleen frames van die beats).

### Hook in de eerste seconde (verplicht, uit de kijkcijfers)

**Aangepast na de grote analyse (2026-11-06, Wes' toppers):**
- De hook-titel staat alleen in het begin (zoals voorheen), **niet** de hele video (Wes 2026-11-06: teruggedraaid).
  Waar het om draait is **hoe de hook geschreven is** (zie "Hooks schrijven" hieronder).
- **Eerste 2 seconden rustig:** alleen de hook-titel en hooguit één beweging (punch-zoom of digital zoom). Geen iconen, meters of
  kaarten vóór 2 s.
- **Lengte 12 tot 20 s:** zet in het keuzemenu altijd een groep "Lengte" (zo laten · stem 10% sneller met `tt.py tempo` ·
  mijn voorstel welke zin eruit kan). Bij een script van Claude: max ±50 woorden.

Uit `kennis/kijkcijfers.md`: bij elke video haken de meeste kijkers af op 0:01–0:02, en ±95% zijn vreemden via "Voor jou".
- **Hooktekst bovenin vanaf frame 1** = een concrete, prikkelende uitspraak die een vreemde in 1 s snapt
  ("Stop met je elke dag wegen", "Cardio maakt je niet strak"). **Nooit de serienaam als hook**: serie + dag staan klein in de
  `sub`-pill ("Slimmer 2.0 dag 22", "Van nul naar grip dag 10").
- **Eerste woord op 0,0 s** (prepare knipt de stilte ervoor weg) en **meteen beweging**: in de eerste 0,5 s een punch-zoom of
  pop/stempel.
- **Sterkste zin eerst**: staat de pakkendste zin later in de video, stel voor om die naar voren te knippen (als koude opening).
- **Kort**: mik op 12–20 s; stel bij een langere video voor wat eruit kan.
- In de vragenlijst: alle hook-opties zijn zulke uitspraken (H1 mythe + stempel, H3 vraag/uitspraak aan de kijker, H4 eerlijke titel);
  H2 (serietitel als hook) alleen als Wes erom vraagt.
- Stuurt Wes kijkcijfers: zet ze in `kennis/kijkcijfers.md`, koppel het afhaakmoment aan het storyboard, en werk de conclusies bij.

### Tempo, lengte en loop (Wes, 2026-11-06: "tempo sneller, filmpjes inkorten, reloop maken")

- **Sneller:** `prepare` versnelt standaard 10% (`--tempo 1.1`, toonhoogte gelijk) en knipt pauzes vanaf 0,06 s (`--gap 0.06`).
  Origineel tempo: `--tempo 1`. Tip voor Wes bij het opnemen: praat ±10% sneller dan normaal, met energie, en begin meteen.
- **Korter:** doel 12–20 s na het knippen. Stel in het keuzemenu (groep "Lengte") concreet voor welke zin eruit kan.
  Scripts: max ±45 woorden.
- **Loop (alle templates `loop: true`):** het einde moet naadloos in het begin overlopen, zodat de kijker ongemerkt opnieuw kijkt.
  - **Script:** de laatste zin loopt grammaticaal door in de eerste. Voorbeeld: begin "…slecht slapen maakt je dikker." /
    einde "Volg voor dag 11, want onthoud:" → start opnieuw: "Slecht slapen maakt je dikker." Of eindig met een vraag die de hook beantwoordt.
  - **Einde wisselen (Wes 2026-11-07: "niet elke keer eindigen met want")**: nooit twee scripts achter elkaar met dezelfde loop-vorm.
    Wissel tussen: afmaak ("Dus de volgende keer dat je denkt:" → hook), aanwijs ("Dus kijk niet meer naar dit:" → hook),
    vraag ("En weet je wat het ergste is?" → hook beantwoordt), herhaling (laatste zin = hook in andere woorden), en soms "want…".
    "Volg voor dag X" hoeft niet gesproken: de volg-stempel staat al in beeld; zeg het hooguit om de video.
  - **Loop-test (verplicht, Wes 2026-11-07: "de laatste zin moet altijd matchen met de eerste")**: lees laatste + eerste zin hardop als
    één zin. Moet kloppen zonder dubbele woorden (dus niet "dat je denkt: … en je denkt:") én de eerste zin moet los als hook werken.
    Schrijf de hook dus als losse uitspraak die ook als citaat/antwoord kan dienen. Zet bij elk script de regel "Loop: <laatste> <eerste>" eronder.
  - **Strak einde (Wes 2026-11-11):** in de laatste 2 zinnen geen pauzes > 0,15 s (`tt.py drop`) en de video stopt ±0,05 s na het laatste woord.
  - **Montage:** **geen 2 s eindbeeld** meer; de video stopt ±0,1 s na het laatste woord. De volg-stempel komt als overlay tijdens de laatste
    zin (±1,5 s), niet als los eindbeeld. Het laatste stuk staat op 100% (geen jump-zoom), net als het begin. Geen fade-out.

### Hooks schrijven (uit Wes' eigen toppers vs. flops, analyse 2026-11-06)

Toppers begonnen zo (likes): "Een kleine eye-opener: **30 minuten lopen per dag**…" (97) · "**Dit eet ik elke ochtend** voor een
sixpack" (57) · "Mensen vinden het vreemd dat ik 's ochtends **een Monster** drink, maar als Henk tien koffie drinkt…" (45) ·
"**De grootste fout** die je maakt is vanaf dag 1 alles 100% goed willen doen" (40) · "Als je na 8 uur nog wat eet word je zeker
dik. **Hey jo, tuurlijk niet.**" (36). Zwakker: "Waarom een enkel meetmoment niet het hele verhaal vertelt" · "Je hoeft niet perfect te
zijn" · "Heb jij in de middag continu trek naar snelle snacks en een gigantische energiedip?" (4,4 s lang).
Regels:
1. **Eerste zin max ±8 woorden / 2 seconden.** Het kernwoord of getal valt in de eerste 3 woorden.
2. **Concreet boven abstract:** een getal, eten, een tijdstip, een persoon (Henk) of jij zelf ("Dit eet ik…"); geen
   "meetmoment", "energiebalans", "perfect".
3. Gebruik één van de bewezen vormen: **getal-verrassing** (30 min lopen → 6 kilo vet) · **ik-bewijs** (dit eet ik / dit doe ik) ·
   **grootste fout** · **mythe als feit, dan omdraaien** ("…word je dik. Tuurlijk niet.") · **herkenbare tegenstelling**
   (Monster vs. tien koffie).
4. **Spanning in zin 1, antwoord pas daarna**: verklap de oplossing niet in de hook.
5. Bij elk script: 3 hook-varianten in deze vormen voorstellen; in het keuzemenu de hook-groep met die varianten.

### Hoekstapeling: pijn → meer pijn → oplossing (Wes, 2026-11-06) + de 3-secondenoorlog

**Codeblokken max ±30 tekens per regel** (Wes 2026-11-17: anders moet hij op zijn telefoon naar rechts scrollen). **Scripts aan Wes leveren als losse zinnen onder elkaar, NIET in een tabel** (Wes 2026-11-06: zodat hij ze kan kopiëren naar zijn
teleprompter/tekst bij het opnemen). Eerst het kale script in een codeblok (alleen de zinnen, één per regel, geen tijden of labels),
daarna eventueel kort wat er in beeld komt.

Structuur voor elk script (±15–20 s, ±45 woorden):
| Tijd | Hoek | Doel | Voorbeeld (slaap) |
|---|---|---|---|
| 0–2 s | **Pijnhoek** | kijker herkent zich, concreet, ≤8 woorden | "Slecht slapen maakt je dikker." |
| 2–6 s | **Nog pijnlijkere hoek** (draai) | het is erger dan hij dacht | "En nee, niet door wat je eet. Je hersenen schreeuwen om suiker." |
| 6–10 s | **Bewijs/getal** (re-hook) | geloofwaardig, alleen echte cijfers | "Na één korte nacht eet je meer, blijkt uit onderzoek." |
| 10–15 s | **Oplossingshoek** | één simpele actie | "7 tot 8 uur. Scherm een uur eerder uit." |
| 15–18 s | **Open lus + CTA** | reden om te volgen/reageren | "Morgen: hoe ik in 10 minuten slaap. Volg voor dag 11." |
Re-hook-zinnetjes: "En het gekke is…", "Maar dat is niet eens het ergste", "Let op wat er gebeurt als…", "Wacht, het wordt beter".

**Checklist eerste 3 seconden** (online onderzoek 2026-11-06; cijfers in bronnen lopen uiteen, de richting is consistent):
1. Hook binnen 1 à 1,5 s, geen intro.
2. **Drie lagen stapelen** die hetzelfde zeggen: gesproken zin + tekst in beeld + beweging (zoom, gebaar, iets vasthouden).
3. Waarde/belofte meteen duidelijk (TikTok-advies: je propositie in de eerste 3 s).
4. Nieuwsgierigheid of patroononderbreking (open lus, mythe, verrassend getal).
5. Hoofdtrefwoord in de eerste gesproken zin, in de tekst in beeld én in de beschrijving (SEO: TikTok leest alle drie).

**Vasthouden en amuseren:** elke 2–4 s iets nieuws in beeld of geluid (visuele onderbreking op elke re-hook: zoom, sticker
met kernwoord, overgang); een beetje humor of herkenbare tegenstelling (zoals "Henk met zijn tien koffie"); kort houden
(completion en herbekijken tellen zwaar; shares en saves wegen zwaarder dan likes); eindigen met een open lus of loop naar het begin.
In het keuzemenu: markeer elke hoek/re-hook als moment en bied per moment een visuele onderbreking aan.

**Niet als talking head laten voelen (Wes, 2026-11-06):** geldt **niet** voor `nulnaargrip`: Van nul naar grip is altijd een
talking head (Wes 2026-11-07), dus daar geen Vorm-groep en geen film-aanwijzingen bij het script, alleen tekst + hooks.
Bij de andere series: zet in het keuzemenu altijd een groep "Vorm" met: (a) gezicht max.
~40% van de tijd, rest beeldvullend beeld/fx (foto, linechart, headlines, phone, uiworld); (b) split-screen gezicht klein boven
+ bewijs onder; (c) greenscreen: Wes klein vóór een groot beeld; (d) cover/vertigo/zoomcut als opener zodat het eerste frame
geen gezicht-in-kamer is. Doel: elke 2 s een ander kader; nooit 3 zinnen achter elkaar hetzelfde shot. Film-tips voor Wes
staan in `kennis/lessen.md`.

### Korte scripts: 3 seconden oorlog (Wes 2026-11-09, keuzemenu scripts-aanpak — gaat vóór oudere lengteregels)
- **Lengte:** Slimmer 2.0 en 75 kilo blauwdruk **15–20 s (±40–55 woorden)** (Wes 2026-11-09); overige 8–12 s (25–35 woorden).
  Na het knippen nog te lang? **Eerst versnellen** (Wes 2026-11-09: "dan versnellen we het gewoon een beetje"): `tt.py tempo` tot max
  ±1,25× totaal (toonhoogte gelijk), daarna pas woorden schrappen. In het keuzemenu staat de versnelde versie als advies in de groep Lengte. Eerste zin max 6 woorden met de uitkomst of een getal in de eerste 5 woorden; geen opbouw.
- **Dubbele hook**: de tekst in beeld is iets anders dan de gesproken eerste zin (bv. zeg "Je ijskoffie is een maaltijd", beeld "400 kcal in je koffie?").
- **Actie vanaf frame 1** (iets in de hand, beweging) bij Slimmer 2.0 en blauwdruk; Van nul naar grip blijft talking head.
- **Elke zin max 8 woorden**, geen uitlegzinnen (het waarom gaat naar de beschrijving), **antwoord zo laat mogelijk**, dan de loop.
- **Een boodschap per video**; de rest gaat naar de beschrijving (niet splitsen in delen).
- Bij elk script: gesproken tekst (codeblok), "In beeld:", "Frame 1:", "Loop:".
- **Grijpen elke 2–3 s (Wes 2026-11-25)**: frame-1-actie max ±0,5 s, luid of onverwacht (klap, smijten, wijzen), nooit langzaam (ogen dicht, achterover = fout). Daarna elke 2–3 s een nieuwe grijp; noteer de grijpmomenten met seconden onder elk script.
- **Handelingen in de tekst (Wes 2026-11-13)**: zet in het script-codeblok een regel `▶ ACTIE: …` precies vóór de zin waarop Wes iets moet doen (frame 1, halverwege, einde/loop). Acties alleen met wat in de bus ligt (`kennis/wes-bus.md`).
- **Script-upgrade (Wes 2026-11-10, keuzemenu "contentpiramide")**: scriptvorm = **HOOK letterlijk** (opent één concrete vraag,
  curiosity gap) → **3 praat-punten die Wes in eigen woorden zegt** (één daarvan is zijn **echte ervaring**: vraag hem er per script om,
  nooit verzinnen) → **ANTWOORD letterlijk in de laatste 2–3 s** (het antwoord op de hook-vraag), daarna de loop. Tussendoor kleine pieken.
  Frame 1: iets **onverwachts dóen** (niet alleen vasthouden); bij Van nul naar grip via een harde eerste zin (talking head).
  Schrijf zoals Wes praat: `kennis/wes-woorden.md`. Geen voortgangs-piramide (niet gekozen).
- **Pieken stapelen (Wes 2026-11-10, analyse video 'hooks', modern story arc)**: begin op 70/100 (hook = meteen context),
  **piek 1 binnen 5 s**, daarna piek → één korte ontlading → piek, **minstens 3 pieken** in 15–20 s (±0, ±4, ±9, ±14 s).
  Elk script **minstens 2 piek-soorten**: Contrast (fout↔goed, voor↔na), Tegendraads (tegen wat iedereen denkt), Getal (met bron).
  Geen climax bewaren: de eerste pieken geven al waarde, de laatste piek is het antwoord. In de scriptbank per script een regel "Pieken:".
- **Van nul naar grip = pure motivatie (Wes 2026-11-10: "ik heb het gevoel dat we afzwakken")**: géén uitleg, wetenschap of getallen
  met bron. Pieken zijn hier: pijn → meer pijn → ik-bewijs (alleen echte feiten van Wes, bv. 110 → 75 kg) → confrontatie/contrast →
  opdracht ("train morgen"). Hard en direct in de jij-vorm, donker van toon; confronterende vragen ("En nu wil je al stoppen?"),
  korte klappen, geen verzachters. Referentie-toon: dag 14 v3 (Wes 2026-11-10: "goed, mag nog iets harder"). Uitleg hoort bij Slimmer 2.0 en de blauwdruk.
- **Hook in beeld**: bewijs-beeld vanaf frame 1 (foto/etiket/grafiek/screenshot met getal) en 1–2 kernwoorden in een groen blok:
  zet ze in de hooktekst tussen `[ ]` (bv. "30 minuten-regel = [mythe]").
- **GEEN split-screen meer (Wes 2026-11-17: "het effect waarin je mij klein ziet en de rest zwart is, verwijder die").** Oud: **Montage Slimmer 2.0 + blauwdruk**: `"split": [{start,end}]` in storyboard.json = split-screen (uitleg bovenin op zwart, gezicht
  onderin in een kader; ondertitels dan op y 925), afwisselen met volledig gezicht om de 3–5 s; `linechart` (fx) bij getallen;
  beat `stack` {items:[{text, at}], x, y} = labels die zich opstapelen bij opsommingen. Van nul naar grip blijft talking head.
- **Volg-stempel (Wes 2026-11-10)**: altijd **boven het hoofd** (y ±330, `width` 560, `x` ±450 want de kaart zit rechts in de png), nooit over de ondertitels; start pas ná het laatste impact-woord/punchline zodat ze niet overlappen.
- **Eigen voor/na-foto's** (niet standaard! alleen als het verhaal over afvallen/transformatie gaat en Wes het kiest; Wes 2026-11-11: "je hoeft niet elke dag mijn miniatuur te gebruiken"): `tt.py mini <project> <foto's>` → uitgeknipte figuurtjes zonder rand, in kleur (`--zwartwit` optioneel) die oppoppen naast je hoofd (emoji-beat, size ±680, `"toestaan": true`). Foto's van Wes nooit in git (privé); ze staan in de scratchpad `projects/eigen-fotos/`.
- **Coaching-video's** (bv. blauwdruk dag 30): afsluiter met reageer-woord ("Reageer PLAN en ik stuur je…"); Wes stuurt de berichten zelf. Loop blijft.
- **Waarheid gaat vóór kort (Wes 2026-11-09: "het klopt niet wat de scripts zeggen, ze moeten wel waarheid hebben")**: elke zin moet
  los kloppen, ook zonder de beschrijving. Geen absolute woorden (nooit, altijd, niemand, niks) tenzij het echt zo is; liever "kan",
  "vaak", "meestal". Getallen alleen met de voorwaarde erbij (bv. "twee blikjes cola en een glas sap: bijna 400 kcal", niet "je
  ijskoffie is een maaltijd"). Geen oorzaak verzinnen ("leeg na 10 min = verkeerd gegeten"). Vuistregels (80/20) als advies brengen,
  niet als wetenschap. Nooit iets over Wes zelf verzinnen. Per script in de scriptbank een regel "Feiten:" met de bron of rekensom.

### Schrijfstijl (bij script/idee-aanvragen, en voor hook-teksten)

**Scriptbank:** scripts die Wes later opneemt staan in `tiktok-editor/scripts/<serie>.md` (bron: `<serie>.json`, opnieuw maken met `python3 scripts/bank.py <serie> scripts/<serie>.json scripts/<serie>.md`; let op dat opgenomen/geplaatst-statussen in de .md blijven staan) (bv. `slimmer20.md`, `blauwdruk75.md`)
met status klaar → opgenomen → geplaatst. Vraagt Wes "script dag X", haal het daar op. Bewerkt Wes een video uit de scriptbank,
vergelijk de gesproken tekst met het script en zet de status op opgenomen; na plaatsen op geplaatst.

0. **SEO**: kies eerst het hoofdtrefwoord (zoals mensen het in TikTok zoeken) en zet het letterlijk in de eerste of tweede zin.

1. **Hook (0–3 s):** val een bekende overtuiging aan, in de jij-vorm. "Hoe kan het nou dat…", "Ben je nou echt nog steeds…", "Als jij maar … doet, dan…". Geen intro, geen "hoi".
2. **Herkenning (3–8 s):** het gevoel/probleem van de kijker ("de weegschaal schiet omhoog").
3. **Uitleg via één analogie** (tank, spons, batterij) — die analogie krijgt een `scene`.
4. **Wetenschap in één zin**, simpel gehouden; vakterm mag als `pop`.
5. **Praktisch advies met een getal** ("20–40 gram halverwege je training") → `pop` look `big` met `sub` ("30 g" + "snelle koolhydraten") of `chart`.
6. **Open lus kort houden**: beloof het antwoord en geef het vóór ±8 s (Jesse wacht 16 s; dat is te lang).
7. **CTA met een knipoog** die terugkoppelt aan het onderwerp ("je kijkt toch dagelijks naar mijn video's, dus…") → `follow`-kaart.
8. **Vaste afsluiter**: een eigen herkenbare slotzin voor Wes.Built (voorstellen als keuze).
9. Sponsor: eerlijk benoemen ("ja, ik word gesponsord") + code als `pop` look `label`.

## Tekst in beeld

- **Geen rare leestekens**: geen … – — × = * of aanhalingstekens, geen klemtoontekens als nadruk (wél). Nadruk = groen/sticker.
  `render.mjs` filtert ze ook automatisch; schrijf ze dus al niet in het storyboard. (`*woord*` in een hook is alleen opmaak.)
- Ondertitels zonder komma's en punten; ? en ! blijven.
- **Ondertitels altijd op één regel** (nooit twee regels onder elkaar; te lang = letter iets kleiner) en **elk woord springt een klein beetje omhoog** op het moment dat het wordt uitgesproken (Wes 2026-11-06; automatisch in Captions.tsx).
- **Alleen kleine letters in de ondertitels** (Wes 2026-11-06, update): ook geen hoofdletter aan het begin van een zin. **Kernwoorden licht gekleurd**: woorden uit `captions.highlight` plus automatisch alle woorden uit stickers/impact-woorden/labels; in `nulnaargrip` een zacht groen (`captionAccent`), verder de accentkleur.
- Getallen en bereiken voluit: "3 of 4", "20 tot 30 gram".

## Effectregels (wat bij welke tekst past)

| In de tekst | Effect |
|---|---|
| Eerste 2 s (hook / titel / serie) | `words` met de kern in 2 regels, `label` met serie/dag, `whoosh` |
| Emotie of ding dat je kunt zien (liefde, vuur, geld, tijd, hersenen…) | `emoji` (Fluent 3D, Engelse naam zoals "red heart", "fire", "money bag", "brain", "rocket"), `pop` |
| Kernwoord | `pop` look `sticker` (max 2 woorden) en het woord in `captions.highlight` |
| Punchline / climax | `pop` look `big` + `"sfx": "boom"` + punch-zoom 1.12–1.15. **Geen `riser`**: klinkt als een pieptoon (Wes, dag 11); alleen als Wes erom vraagt |
| Concreet onderwerp (telefoon, sportschool, geld, natuur) | `image` met zoekterm + kort `label` (2–3 woorden) |
| Les / conclusie / tip | `prompt`-kaartje dat typt, of `image` + `label`; `ding` bij afronding |
| Opsomming ("ten eerste…") | `pop` look `label` per punt, `click` |
| Call-to-action ("volg", "comment") | **`volgstempel`** (echte Wes.Built-profielkaart, `studio/public/merk/volgstempel.png`, voorkeur boven `follow`) of `comment`-kaart |
| Rustig stuk | langzame zoom (`ease: "in"`, 1.04–1.07) |

- Om de 1,5–3 s iets nieuws in beeld (kijktijd), maar nooit twee effecten tegelijk op dezelfde plek.
- Max één punch-zoom per 1,5 s; wissel punch en langzaam af.
- Alles boven y≈1000 of naast het gezicht; onder y=1400 en rechts van x=900 blijft leeg (TikTok-UI).
- **Vaste indeling** (wens van Wes): alle tekst **exact gecentreerd op x 540**, altijd met donkere letterrand (leesbaar op elke achtergrond).
  - Bovenaan: hook-titel (y ±215, `size` ±86).
  - Onderaan: stickers, stempels en grote woorden **net boven de ondertitels** (standaard in de code: y 1120, `big` y 1040; geef in het storyboard dus géén `x`/`y` mee tenzij nodig).
  - Ondertitels: **altijd net onder je kin** (automatisch, per regel stil).
  - Iconen, fotokaarten en meters mogen opzij of bovenin, nooit over het gezicht.
  - Wijk alleen af als de standaardplek iets belangrijks bedekt; kies dan de dichtstbijzijnde vrije plek en meld dat.
- Effect-varianten: `fxLook` {pil, tip, label, checklist, foto, icoon} = 1–5 (src/fxlook.tsx; 1 huidig, 2 zwart + groene rand, 3 zwart glas, 4 groen gevuld, 5 eigen variant). Slimmer 2.0 en blauwdruk: 2/2/2/2/2/1 (Wes 2026-11-09).
- Hook + serienaam (pill): **altijd op y 300** in elke serie (Wes 2026-11-09, keuzemenu optie C); render.mjs zet dit vast via `hookY`, nooit hoger (TikTok-knoppen).
- Ondertitels: **altijd op y 1264** in elke video (Wes 2026-11-06, keuzemenu: optie C "net onder je kin" + "altijd precies deze
  hoogte"). Staat in alle templates (`captions.y: 1264`). Ruim boven de TikTok-beschrijving (grens ±y 1500) en links van de knoppen
  (tekstvak x 180–900). Wes houdt zijn camera steeds op dezelfde plek. Afwijken alleen op verzoek.
  Stickers, stempels en kaarten niet over het gezicht of de ondertitels.
  `captions.y: "auto"` (net onder de kin, via `layout.json`) bestaat als optie, alleen gebruiken als Wes erom vraagt.
- Tekst-achter-de-persoon (`title` met `behind: true`, vereist `tt.py person`) is optioneel:
  alleen gebruiken als de gebruiker erom vraagt of het echt iets toevoegt.
- Eigen stijl: niet de look van andermans video's kopiëren. Presets: **`wesbuilt` (standaard, huisstijl: wit met legergroen #A3B462 van de Wes.Built-website)**, `grip` (geel, niet meer gebruiken tenzij gevraagd), `editorial`, `moody`, `pop`.

## Eén-zin-feedback vertalen

| Zin | Wijziging |
|---|---|
| "maak het moody / donkerder" | `style: "moody"` |
| "rustiger / chiquer" | `style: "editorial"`, minder `pop`/`emoji` |
| "grotere ondertitels" | `captions.size` +20–30 |
| "strakker knippen" | `prepare` opnieuw met `--gap 0.04` (losser: `--gap 0.2`) |
| "minder inzoomen bij de knippen" | `"jumpZoom": {"to": 1.05}`; helemaal uit: `"jumpZoom": false` |
| "langere ondertitels" | `captions.maxWords` 4 |
| "minder effecten" | elke tweede emoji/pop eruit, geen `sfx` behalve `boom`/`ding` |
| "andere hook" | eerste `words`-beat herschrijven |
| "geen geluidjes" | alle `sfx` weg |
| "geluiden zachter/harder" | `"sfxVolume": 0.7` (of 1.3) in storyboard of template; standaard staat al ±30% zachter (dag 22) |
