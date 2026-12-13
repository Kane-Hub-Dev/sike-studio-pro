# Sike: AI-fit assessment, Rwanda operations and 90-day launch plan

Prepared Saturday 12 December 2026.

## How to read this

- **Every search was run on 12 December 2026.** I could read search-result snippets only; opening pages is blocked on this computer, and about a third of searches failed with a billing error.
- **Tags:** [source name] points to the source key at the end. **[background]** is my own knowledge, not checked today. **[reasoning]** is my judgement. **NOT VERIFIED** means I tried and could not confirm it; each one says where to check.
- **Files:** the code sandbox would not start, so I could not build an .xlsx. The calendar, fact sheet and hour tracker are CSV files that open directly in Google Sheets or Excel.

## Two findings that come before everything else

**1. Rwanda does not appear on YouTube's Partner Program country lists.**

- A tracker that read YouTube's own availability page on 22 November 2026 marks Rwanda "No" on both the standard and expanded lists [Abondy]. A second article from early December agrees [Bullock]. The official-page snippet I saw was incomplete, so I could not confirm it first-hand [YT-YPP-avail].
- The same article says Google's "AdSense for YouTube" payment table has no Rwanda row, although the standard AdSense table lists check and wire transfer for Rwanda [Bullock] [AdSense-pay].
- Your channel is monetized, so something does not match. Before any other work, open Studio → Settings → Channel → Basic info and look at "Country of residence", then open your AdSense for YouTube payments profile and look at its country and payment method.
- If either is set to a country you do not live in, that affects your tax form, your payout route and your standing under the programme terms. That is a question for YouTube Creator Support, and I would resolve it before publishing.

**2. TeleGeography's cable data is licensed for non-commercial use.**

- The raw submarine cable data is CC BY-NC-SA 3.0, the company's public GitHub repository has been abandoned, and current raw data requires a paid annual licence. Map references and screen captures are under CC BY-SA 4.0 [TeleGeo].
- A monetized video is commercial use. The cables video (planned for 5 January) cannot be built on that dataset as planned. See the risk note in the 90-day table.

---

## Task 0: Is this niche suitable for an AI-assisted creator?

### a. Fit scores

| Dimension | Score | Evidence |
|---|---|---|
| Source richness | 5 | Free primary data exists for every sub-topic; see the list below. Most were confirmed in today's searches |
| Structure without template | 4 | Four story types and five parts give variety. The risk is that five fixed parts with the same segment names every time start to look interchangeable, which is YouTube's test for "generic or repetitive" [YT-monet]. Vary part lengths and drop a part when it does not fit [reasoning] |
| Verifiability | 4 | Claims are numbers in published tables, so they can be checked. One point off because key series are modelled or labelled "research data" (UNCTAD transport costs) [UNCTAD-TC], and corridor reports change tables between editions [NCTTCA] |
| Visual originality from code | 4 | You can code, and charts from downloaded data cannot be called reused. One point off because licences constrain some of the best data (TeleGeography) [TeleGeo] |
| Voice fit | 3 | A synthetic voice is allowed; the disclosure page does not address generic AI voices [YT-disclosure]. But the niche is full of names a voice model mispronounces (Bab el-Mandeb, Gatun, Kigali), and a June 2026 report describes faceless channels losing income as YouTube tightened policy [THR]. This is your weakest dimension [reasoning] |
| Policy safety | 4 | No true crime, no advice, non-graphic. I found no case of an infrastructure explainer being demonetized (earlier research, same day). One point off because a November 2026 sweep hit faceless AI-assisted channels broadly [Cliptude] |
| Scale | 5 | Six systems × four story types × many places. The 22 topics below use each system at least twice without repeating a question [reasoning] |

**Free publishers and datasets** (V = existence confirmed in a search today; B = from my background knowledge, check the link yourself):

| # | Publisher / dataset | Use | Status |
|---|---|---|---|
| 1 | UNCTADstat: transport costs, liner connectivity index (quarterly from 2006) | Shipping costs, connectivity | V [UNCTAD-TC] [UNCTAD-LSCI] |
| 2 | UNCTAD Review of Maritime Transport 2026 (26 Nov 2026) | Fleet, trade, rates | V [RMT-2026] |
| 3 | World Bank Container Port Performance Index 2025 (10 Jun 2026), with data annex 2020-2025 | Port efficiency | V [WB-CPPI] |
| 4 | IMF PortWatch daily chokepoints data (28 chokepoints, from 2019) | Canal and strait traffic | V [PortWatch] |
| 5 | NCTTCA Northern Corridor Transport Observatory | Road freight rates, transit times | V [NCTTCA] |
| 6 | Drewry World Container Index (weekly headline rates) | Ocean spot rates | V [Drewry] |
| 7 | US EIA: open data API, World Oil Transit Chokepoints (3 Mar 2026) | Power, oil flows | V [EIA] |
| 8 | USGS Mineral Commodity Summaries 2026, with data release 2021-2025 | Who produces which mineral | V [USGS] |
| 9 | Panama Canal Authority: Gatun water indicators, Advisories to Shipping | Lake level, draft limits | V [ACP] |
| 10 | US Bureau of Reclamation RISE: Lake Mead daily elevation | Water storage | V [USBR] |
| 11 | FAO AQUASTAT | Water withdrawal by sector | V [FAO] |
| 12 | ENTSO-E Transparency Platform | European cross-border power flows | V exists; current access terms NOT VERIFIED [ENTSO-E] |
| 13 | UN-OHRLLS reports on landlocked countries | Transport cost premium | V [OHRLLS] |
| 14 | Natural Earth, NASA, Copernicus Sentinel | Base maps, imagery | V (earlier research today) |
| 15 | Company filings (SEC EDGAR, annual reports) | Ownership, capital costs | B |
| 16 | IEA | Energy outlooks | B; much IEA data is paid |
| 17 | Eurostat | European energy and transport prices | B |
| 18 | National regulators (FCC cable landing licences, FERC) | Who is licensed to own what | B |
| 19 | TeleGeography submarine cable map | Cable routes and owners | V, but non-commercial licence [TeleGeo] |

### b. What AI does well and badly here

All rows are my reasoning from how language models behave, not from a published study.

| Task | AI is | Concrete failure in this niche | Your check |
|---|---|---|---|
| Finding sources | Good at naming publishers; weak on exact links | Gives a plausible report title or URL that does not exist; cites an old edition | Open every link. Record edition and year on the fact sheet |
| Reading long reports | Good at summary; misses footnotes | Drops the footnote that says "modelled estimate" or "excluding transshipment" | Read the table notes yourself for every number used |
| Extracting numbers from tables | Unreliable | Reads the wrong row or column in a wide table; merges two columns (this happened in my own research today: NCTTCA tables came back with headers missing) | Find the cell on the PDF page. Never accept a number without a page reference |
| Reading charts | Poor | Estimates a bar height and reports it as data | Use the data annex, not the chart image |
| Unit conversions | Error-prone | TEU confused with tonnes; nautical miles with statute miles; 20-foot with 40-foot container rates; barrels per day with tonnes per year | Write the unit in its own fact-sheet column. Redo every conversion in a spreadsheet |
| Currency and time | Error-prone | Nominal dollars compared with real dollars; a 2019 rate set beside a 2026 rate | "Year of data" column; never compare across years without saying so on screen |
| Rankings | Often outdated | "Largest port" or "busiest canal" from training data, several years stale | Take every ranking from this year's edition of the source |
| Naming things | Error-prone | Cable consortium members mixed up (who owns a cable against who landed it against who buys capacity); port authority confused with terminal operator; similarly named ports | Check each name against the owner's own page or filing |
| Inventing statistics | Real risk | A round, confident number with no source, especially for "share of world trade" | Rule already in your method: no source row, no sentence |
| Drafting scripts | Good first draft | Filler, false drama, wording stronger than the source ("always", "controls") | Rewrite; run the red-team prompt |
| Chart code | Good | Silently sorts, rounds, drops rows with missing values, or labels the wrong axis unit | Print plotted values and compare with the CSV |
| Maps | Mixed | Wrong projection for a route; disputed borders drawn without thought; coordinates swapped | Check three known points on every map |
| Titles | Good at volume | Claims the fact sheet does not support | Each title must name its supporting row |

### c. Originality test

Derived from the official pages as returned in search snippets: the monetization policy page [YT-monet], the reused-content FAQ [YT-reused], the disclosure page [YT-disclosure] and Tubefilter's report of the July 2026 wording [Tubefilter]. The lists are my application of those rules.

**Ten visible signals that a video is yours**

1. A chart or map that exists nowhere else, with your palette and a source card.
2. On-screen source cards naming publisher, year and table.
3. A description with a full source list and a plain "how this video was made" line.
4. A public link to the fact sheet for that video.
5. A stated angle in the first 30 seconds that differs from the top search results.
6. Narration that comments on the data ("this table excludes...") instead of reading facts.
7. Corrections pinned in comments when you find an error.
8. Different structure from the previous upload: story type, part lengths, chart types.
9. Stock footage used briefly and always under your commentary, never as the substance.
10. A channel About text that says who makes the videos and how.

**Eight signs of generic mass production**

1. Videos that could be swapped for one another: same beats, same phrases, different nouns.
2. Stock clips or images in sequence with narration that adds nothing.
3. Narration that reads like other people's text.
4. No sources anywhere.
5. Identical thumbnail and title pattern on every upload ("Every X Explained").
6. AI images presented as real places without the altered-content label.
7. A high upload rate with no visible research.
8. Shock framing or misleading imagery.

### d. Competitors

Whether any of these uses AI is NOT VERIFIED; none states it. I found no report of policy trouble for any of them, which is not proof there was none.

| Channel | Subscribers | Age | What is original | Notes |
|---|---|---|---|---|
| GoDocs | 80.9K [YT page snippet] | Started Mar 2024 [Starbelo] | Illustrated water and mega-engineering puzzles; one video at 8.38M views | Listed as based in Türkiye [OutlierKit]; does not state AI use [Starbelo] |
| Tradeoff Layer | 12.2K on 29 Nov 2026 [YTPro] | Joined 22 Aug 2026 | Simple drawings explaining who controls chip technology; one video at 2.2M | Weekly views fell 51% in the tracked period [YTPro] |
| The Invisible Hand | 299K [OutlierKit] | 3.4 years | Economics with maps, stock footage and a professional voice | UK-based; faceless |
| Engineering The Impossible | About 180K (unlabelled figure) [YT page snippet] | NOT VERIFIED | Says it is hand-directed and hand-animated by a small team | Check Social Blade |
| Chokepoint Lab | NOT VERIFIED | NOT VERIFIED | Calls itself an independent visual journalism studio on cables, canals and chokepoints | Your closest direct competitor; check it first |

- **Learn:** one concrete puzzle per title (GoDocs); simple drawings beat polish (Tradeoff Layer); a consistent visual identity.
- **Do not copy:** their topics in the same month, the "Every X Explained" format already duplicated by others, or anyone's map and animation style closely enough to look derivative.

### e. AI workflow for the seven steps

| Step | AI does | You do | AI's typical mistake here |
|---|---|---|---|
| 1. Topic | Proposes puzzles | Check top 10 results; confirm a dataset exists; pick type | Proposes topics whose "dataset" is paid or does not exist |
| 2. Source pack | Lists sources with grades | Open, download, load into the video's notebook | Dead or invented links; old editions |
| 3. Fact sheet | Extracts candidate rows with page numbers | Find every number on the page; mark Y/N | Wrong cell; missing unit; missing footnote |
| 4. Script | Drafts from verified rows | Rewrite; run audits | Wording stronger than the source |
| 5. Voice | Kokoro renders | Fix pronunciations with a spelling list | Mispronounced place and company names; numbers read oddly |
| 6. Visuals | Writes chart and map code | Run, compare values, add source cards | Silent sorting, rounding or dropped rows |
| 7. Publish | Drafts titles, description | Choose; tick checklist; schedule | Titles that overclaim |

Prompts for steps 1, 2, 4, 6 and 7 are in the earlier brand-kit file and still apply. New prompts:

**Step 3, extraction** (in the video's notebook)

```
From the uploaded sources only, list every figure relevant to: [ANGLE].
Table columns: claim (one sentence) | number | unit | year of data |
source title | page or table number | exact quoted text.
If a figure's unit or year is not stated on the page, write "NOT STATED".
If two sources give different values for the same thing, list both and
mark them CONFLICT. Do not calculate, convert or round anything.
```

**Step 5, pronunciation list**

```
List every proper noun, acronym and number format in this script that a
text-to-speech voice may mispronounce. For each give a phonetic respelling
in plain English syllables. Flag any name where you are unsure.
```

**Red-team prompt** (paste script and fact sheet)

```
Act as a hostile fact-checker. Find errors in this script. Report only
problems, in a table: sentence | problem type | why | what to check.
Look specifically for:
1. Unit mixing: TEU vs tonnes, 20ft vs 40ft, nautical vs statute miles,
   km vs miles, barrels vs tonnes, MW vs MWh, per day vs per year.
2. Year mixing: two numbers compared that come from different years.
3. Nominal vs real money, or currencies compared without a stated rate.
4. Claims stronger than the source: "always", "most", "controls", "the
   largest", "causes", where the fact-sheet row says less.
5. Rankings or "largest/first" claims with no dated source row.
6. Names: owner vs operator vs customer; similar place names.
7. Any sentence with a number that has no fact-sheet row.
8. Any calculation I did myself, so I can redo it.
Do not praise the script. Do not rewrite it.
```

### f. Where it stays human

Five decisions never to delegate:

1. **The angle:** what the video argues, and what it leaves out.
2. **Whether a number is true:** you find it on the page.
3. **Which source wins** when two disagree.
4. **The final wording** of every claim, title and thumbnail.
5. **What to publish and what to correct.**

How you stay the author [reasoning]: keep the fact sheets and your handwritten angle notes; keep your rewritten script beside the AI draft; publish your chart code; sign corrections yourself.

### g. Verdict

**Conditional yes.** The niche suits AI assistance because the facts live in public tables that a person can check, and your coding skill produces visuals nobody can call reused. Three conditions:

1. **The monetization-country question is resolved** (first finding above).
2. **The fact sheet stays manual.** If you start accepting extracted numbers without opening the page, the channel becomes the generic product the policy targets.
3. **The synthetic voice passes a real test.** If average view percentage is under 35% at day 60 and comments mention the voice, change the voice setup before changing the niche.

What would change the verdict: YouTube stating that synthetic narration alone is disqualifying, or a first-hand finding that you cannot be paid from Rwanda.

---

## Task 1: Rwanda-to-global operations

### a. Getting paid

| Item | Finding | Source |
|---|---|---|
| AdSense payment methods for Rwanda | Check and wire transfer listed; EFT and Hyperwallet not offered | [AdSense-pay], snapshot about 3.5 years old |
| AdSense for YouTube table | Reported to have no Rwanda row | [Bullock], one blog; check your own payments page |
| Payment threshold | USD 100; can be raised, not lowered | [KuakLabs], third party |
| Payment timing | Between the 21st and 26th if the balance reached the threshold by the 20th | [AIR], third party |
| Wire costs | Intermediary banks typically keep USD 15-35; 3-7 days | [KuakLabs], third party |
| Your bank's requirements, receiving fee, USD-to-RWF rate | NOT VERIFIED | Ask your bank: SWIFT code, whether it accepts USD wires from Google, the incoming-wire fee, and whether you can hold USD |

**W-8BEN** [reasoning from W8-guide; exact menu path NOT VERIFIED, look under Payments → Settings → Manage tax info in AdSense for YouTube]:

1. Choose individual, non-US person, form W-8BEN.
2. Enter your legal name, Rwandan address and Rwandan tax number if you have one.
3. Treaty section: claim nothing. Rwanda has no income tax treaty with the US [State-ICS].
4. Sign and submit. Without a form, backup withholding can apply to all earnings, not only the US part [W8-guide].

**Treaty position.** The US State Department's 2025 Investment Climate Statement says there is no bilateral tax treaty [State-ICS]. So the rate is 30% on earnings from US viewers only [YT-tax]. At a 50% US share that is 15% of total revenue, which matches your 0.85 multiplier. One loose end: a KPMG tracker shows a Rwanda entry dated 1983 of unknown type [KPMG]; confirm on the IRS "United States income tax treaties A to Z" page.

### b. Rwanda-side tax

| Point | Finding | Source |
|---|---|---|
| Scope | Residents are taxed on domestic and foreign-source income | [RRA-PIT] |
| Foreign income not brought home | Still counts | [TaxPilot], third party |
| Rates, 2026 | 0% on the first FRW 720,000 a year, then 10% and 20%, 30% above FRW 2.4 million | Third-party guides agree; confirm with RRA |
| Small business regimes | Under RWF 2 million a year: no income tax; under RWF 20 million: turnover-based flat rates available | [HLB] |
| Registration | Reported as not required below RWF 2 million turnover | [OpenAcc], attributing RRA; third party |
| US tax already withheld | Credit available, limited to the Rwandan tax on the same income | [Heavnn], third party |
| Annual return | Appears due 31 March | One source only |
| Student status | No exemption found. NOT VERIFIED | Ask RRA |
| Guidance specific to online income | None found | |

Your target income is far above the RWF 2 million line, so plan to register [reasoning].

**Ask an accountant or the RRA:** (1) Is YouTube income business income or another category? (2) Which regime applies in my first year? (3) Can I credit the 30% US withholding, and what proof is needed? (4) Do I need a TIN before the first payment? (5) Does VAT apply to income from Google?

**Records to keep:** monthly AdSense statements, bank advice for each wire, the US withholding shown per payment, receipts for any costs, and your hour tracker.

### c. Other income

| Route | Pays to Rwanda? | Method | Source |
|---|---|---|---|
| Gumroad (digital products) | Yes | Direct bank deposit in RWF; USD 100 standard minimum; 2-7 business days | [Gumroad], official help page |
| Payoneer (for sponsors and platforms) | Reported yes, with withdrawal to a Rwandan bank | Bank withdrawal; a USD 29.95 annual fee is reported for low-activity accounts | Third-party sites only; confirm on payoneer.com |
| PayPal | Reported to receive but not withdraw to a local bank | | One guide; treat as unusable until checked |
| Direct sponsors | Depends on the sponsor | Wire or Payoneer [reasoning] | |
| Amazon Associates, other affiliate programmes | NOT VERIFIED | | Check each programme's payment page for Rwanda |
| Fan funding (memberships, Super Thanks) | Reported unavailable for Rwanda | | [Abondy] |

Sponsors are unlikely before you have consistent views; plan on ads plus one digital product (chart code and data packs) [reasoning].

### d. Reliability

All reasoning; I did not research Rwandan power or data prices.

- **Work one week ahead.** The calendar has every video finished the week before it publishes. A two-day outage then costs nothing.
- **Offline tasks:** Kokoro voice, QGIS, DaVinci Resolve, Python and Remotion rendering, script writing, fact-sheet checking against downloaded PDFs.
- **Online tasks:** NotebookLM, Google Earth Studio, source downloads, uploads. Batch them into one session per video.
- **Backups:** code, fact sheets and scripts in a private GitHub repository (commit daily); source PDFs in Google Drive; Resolve project files and renders on an external drive or second disk.
- **Uploads:** render at a sensible bitrate, upload overnight, schedule as soon as processing finishes.
- **Laptop on battery:** render voice and charts first; they are short jobs that survive a cut.

### e. Time zones

Offsets are [background]: Kigali UTC+2, US Eastern UTC-5 in winter, UK UTC+0, Sydney UTC+11 in summer.

| Publish in Kigali | US Eastern | UK | Sydney |
|---|---|---|---|
| **17:00 Tue / Fri** | 10:00 same day | 15:00 same day | 02:00 next day |
| 15:00 | 08:00 | 13:00 | 00:00 next day |
| 23:00 | 16:00 | 21:00 | 08:00 next day |

- **Recommendation: 17:00 Kigali time** [reasoning]. It puts the video up before US lunch and UK evening. Australia is served the following morning. There is no verified "best time"; consistency matters more.
- **US clocks change on 14 March 2027** [background], the day after day 90. From then, publish at 16:00 Kigali to keep 10:00 Eastern.
- **Scheduling:** upload as Private, then set Visibility → Schedule with date and time. Exact labels NOT VERIFIED today; check in Studio.
- **Do not use Studio's "When your viewers are on YouTube" card yet.** It reflects your legacy audience.

### f. Language

- **Units:** US customary first, metric in brackets: "1,045 miles (1,682 km)". Feet for depth and draft. US dollars always; state the year.
- **Spelling:** American, consistently ("harbor", "kilometer" when it appears).
- **Numbers:** round in speech, exact on screen with the source card.
- **Dates:** "March 3, 2026" in text.
- **Names:** give a locator on first mention: "Mombasa, Kenya's main port on the Indian Ocean".
- **African examples without clichés** [reasoning]: introduce the place as an example of the system, with the same vocabulary you use for Rotterdam or Texas. Name specific institutions, companies and years. No "despite", no poverty or wildlife imagery, no "Africa" where a country or city is meant, no music change when the map moves south.

### g. Legacy audience

- **Notifications:** for early uploads, clear "Publish to subscriptions feed and notify subscribers". It is under Show more in the upload details, in the License section on the help page; that page is old, so the label may have moved [YT-notify].
- **One Community post**, English with one Kinyarwanda line (text in the brand kit).
- **Metadata:** English only. Set video language to English. Remove Kinyarwanda from channel keywords and any title or description translations; existing name translations can also block a rename [YT-profile].
- **Reading analytics:** in Advanced mode, filter by Subscription status = Not subscribed, and by Geography. Judge views, retention and RPM on that slice only.
- **Expect** click-through rate and subscriber counts to look bad for weeks. That is the legacy audience, not the videos.

---

## Task 2: Rebrand checklist, day by day

Menu path confirmed today: Studio → Customization → Profile holds picture, banner, watermark, name, handle, description and links, each saved with Publish [YT-profile]. Name and handle can each be changed at most twice in 14 days; a verification badge does not survive a rename [YT-profile].

| Day | Do this |
|---|---|
| Mon 14 Dec | Check Country of residence and the AdSense payments profile (first finding). Accept the new monetization terms: earnings pause from 1 February 2027 otherwise [YT-YPP]. Submit or confirm W-8BEN. Claim the Gemini student offer: the window is reported to close 31 December 2026 and it auto-renews at full price (earlier research today; confirm on Google's offer page) |
| Tue 15 Dec | Customization → Profile → Name: "Sike". Handle: sikesystems (backup sikelines). Publish. Delete name translations if the rename sticks. Build the wordmark, avatar and banner |
| Wed 16 Dec | Upload picture, banner and watermark (Change → Done → Publish). Paste the About text. Add links (GitHub repository; corrections email) |
| Thu 17 Dec | Settings → Upload defaults: language English, description template with "Sources" and "How this video was made", mid-roll on for videos of 8 minutes or more [YT-midroll], notification box cleared. Remove old channel keywords |
| Fri 18 Dec | Make old playlists private or delete them. Check the channel logged out, on a phone and on a TV-sized window |
| Sun 27 Dec | Post the Community announcement (two days before the first upload) |

The brand kit, About text and Community post are in `sike-brand-kit.md`.

---

## Task 3: The 90-day plan

Day 1 is Monday 14 December 2026; day 90 is Saturday 13 March 2027. The day-by-day version is in `sike-90-day-calendar.csv`.

### Honest notes on the plan

- **Two videos in 38 hours is tight for someone with little editing skill.** My earlier one-video week took 40 hours. The main video here allows 5 hours for 4-6 charts and 2.5 for editing. Expect the first four weeks to overrun. I built a one-week buffer and a catch-up rule instead of changing your cadence.
- **The day-28 gate is nearly unpassable as written.** On 10 January only four videos will be live, the oldest 12 days old. A 10K-view video from non-subscribers that early would be an outlier. Keep the gate, but read a miss as "packaging needs work", not "niche is wrong".
- **Week 2 contains Christmas** and the second upload falls on New Year's Day. Both are fine for scheduled uploads, but move work hours as you need.
- **Topics are proposals.** None is locked until it passes the two checks below.

### Topic lock check (before any topic is locked)

1. **Search check:** run the main search on YouTube logged out. Record views, length and upload date of the top 10. Lock only if you can state an angle none of them has.
2. **Data check:** download the dataset, open it, and confirm it holds the number the puzzle depends on, with a licence that allows commercial use.

### Topics

Story types: C cost breakdown, O ownership map, P physical limit, D decision history. Dataset status: V confirmed to exist in today's searches; B background, check yourself.

| Wk | Date | Kind | Working title | Type | Hard Case in Africa | Dataset or report | Risk note |
|---|---|---|---|---|---|---|---|
| 3 | Tue 29 Dec | Main | Why the Last Leg Costs More Per Mile Than the Ocean | C | Yes: Mombasa to Kigali | NCTTCA Transport Observatory 21st edition (V); Drewry WCI (V); UNCTADstat transport costs (V) | Per-mile only; sea distance and a Mombasa ocean rate still unverified |
| 3 | Fri 1 Jan | Light | Why a Canal Can Run Out of Water | P | No | Panama Canal Authority Gatun water indicators and advisories (V) | Timely: draft cut to 49 ft from 27 Dec 2026 [ACP]; avoid news-clip footage |
| 4 | Tue 5 Jan | Main | Who Owns the Internet's Cables Now? | O | Yes: 2Africa | TeleGeography (V, non-commercial licence); FCC cable landing licences (B); company announcements (B) | Data licence. Build the ownership table from filings and announcements; draw routes yourself |
| 4 | Fri 8 Jan | Light | Why Texas Has Its Own Power Grid | D | No | EIA open data (V); ERCOT and FERC documents (B) | Stay out of the 2021 blackout as disaster content |
| 5 | Tue 12 Jan | Main | Why the Price of Shipping a Container Swings So Wildly | C | No | Drewry WCI (V); UNCTAD RMT 2026 (V) | Historical WCI series may be paid; check what is free |
| 5 | Fri 15 Jan | Light | Who Owns the World's Biggest Ports? | O | No | World Bank CPPI 2025 (V); terminal operators' annual reports (B) | Authority against operator confusion |
| 6 | Tue 19 Jan | Main | Why Las Vegas Drinks From a Shrinking Lake | P | No | US Bureau of Reclamation Lake Mead daily elevation (V) | No fear framing |
| 6 | Fri 22 Jan | Light | Why Ships Fly the Flags of Countries They Never Visit | D | Yes: Liberia's registry | UNCTADstat fleet by flag of registration (B) | Confirm the table exists and its year |
| 7 | Tue 26 Jan | Main | Why the Same Electricity Costs More Next Door | C | No | EIA retail price data (B); Eurostat electricity prices (B) | Mixed currencies and tax treatment |
| 7 | Fri 29 Jan | Light | Who Owns the World's Container Ships? | O | No | UNCTAD RMT 2026 (V); Alphaliner Top 100 (B) | Rankings change monthly; date every figure |
| 8 | Tue 2 Feb | Main | Why the Grid Has to Balance Every Second | P | No | EIA hourly grid data (V) | Explaining physics without errors; have the script checked against a textbook source |
| 8 | Fri 5 Feb | Light | The Railway Built to Reach Congo's Copper | D | Yes: the Lobito line | NOT VERIFIED today: look for US DFC, AfDB and operator documents | Nobody searches "Lobito"; primary data may be thin. Drop if the data check fails |
| 9 | Tue 9 Feb | Main | What It Costs to Turn Seawater Into Drinking Water | C | No | FAO AQUASTAT (V); a primary cost source NOT VERIFIED | Cost data is often vendor marketing |
| 9 | Fri 12 Feb | Light | Who Owns the Water Under the Great Plains? | O | No | USGS groundwater data (B) | Water law differs by state |
| 10 | Tue 16 Feb | Main | Why the Biggest Ships Fit in So Few Ports | P | No | World Bank CPPI 2025 annex (V); port authority depth data (B) | "So few" needs a count from data |
| 10 | Fri 19 Feb | Light | The Giant Dam That Keeps Not Getting Built | D | Yes: Inga, DR Congo | NOT VERIFIED today: World Bank project documents (B) | Long history; keep to dated decisions |
| 11 | Tue 23 Feb | Main | What It Costs to Bring Gas to Europe by Ship | C | No | Eurostat (B); EIA (V) | Touches war; keep to costs, no conflict footage |
| 11 | Fri 26 Feb | Light | Who Controls the World's Copper? | O | Yes: the Copperbelt | USGS Mineral Commodity Summaries 2026 (V) | "Controls" must mean a measured share |
| 12 | Tue 2 Mar | Main | Why Undersea Cables Break and How They Get Fixed | P | No | NOT VERIFIED: International Cable Protection Committee (B) | Data may be sparse; second cable video in the quarter |
| 12 | Fri 5 Mar | Light | How the World Agreed on One Metal Box | D | No | UNCTADstat container port throughput (B) | Well covered elsewhere; needs a fresh angle |
| 13 | Tue 9 Mar | Main | What a Blocked Shipping Lane Costs Per Day | C | Yes: the Suez Canal | IMF PortWatch daily chokepoints (V) | Disaster-adjacent; treat as economics |
| 13 | Fri 12 Mar | Light | Who Owns the Pipelines That Heat Europe? | O | No | NOT VERIFIED: ENTSOG transparency data (B) | Geopolitics; no war footage |

Seven of 22 carry the Hard Case in Africa, never two in a row, and no story type repeats back to back.

### Weekly schedule (38 hours)

Each week you publish two finished videos and build the two for the following week.

| Day | Hours | Work | Notebook steps |
|---|---|---|---|
| Mon | 6 | Main: lock check (1), source pack (2), start fact sheet (3) | Create the video notebook; upload sources; run the extraction prompt |
| Tue | 6 | Main: verify fact sheet (3), draft and rewrite script (3). 17:00 publish (already scheduled) | Run the conflict and gaps prompts |
| Wed | 6 | Main: finish script (1.5), claim audit and red team (1.5), voice (1), chart code (2) | Upload the final script; run the claim audit |
| Thu | 6 | Main: charts and maps (3), edit (2), thumbnail, title, description, schedule (1) | |
| Fri | 6 | Light: lock check (0.5), source pack (1), fact sheet (3.5), start script (1). 17:00 publish | New notebook; extraction, conflict, gaps |
| Sat | 6 | Light: script (1.5), audits (1), voice (0.5), chart and map (2.5), start edit (0.5) | Claim audit |
| Sun | 2 | Light: finish edit, package, schedule (1.5). Log hours and analytics (0.5) | |

Main total 24 hours; light total 14.

### Gates

| Gate | Test | If it fails, change this |
|---|---|---|
| Day 28, Sun 10 Jan | 40 hours a week or less; zero factual corrections; one video with 10K+ views mostly from non-subscribers | Hours: apply the catch-up rule permanently. Corrections: add a second fact-sheet pass the day after the first. Views: change titles and thumbnails on the next four videos, not the niche |
| Day 42, Sun 24 Jan | 45%+ of non-subscriber views from US, UK, CA, AU | Move the next three topics to US or UK subjects; use miles and dollars in titles; publish at 23:00 Kigali for one week as a test |
| Day 60, Thu 11 Feb | 35%+ average view percentage; non-legacy RPM above USD 3; browse and suggested views still growing after day 7 | Retention: shorten part 2, move the first chart before 0:45, review the voice. RPM: check the mid-roll setting and geography. Traffic: make the next videos follow-ups to your best performer |
| Day 90, Sat 13 Mar | Review all gates | If two checkpoints failed twice, move to the neighbouring niche (megaprojects or economic turning points). The chart templates, fact-sheet method and brand carry over |

### Catch-up rule

When a week is heading past 40 hours, cut in this order. Never cut the fact sheet, the claim audit or the red team.

1. Google Earth Studio shots and any stock-footage search.
2. Main video charts from six to four.
3. Light video length to exactly 8 minutes, with its one chart and one map.
4. Thumbnail variants: one, from the template.
5. If still over: skip that week's light video and publish one. A late or thin video costs more than a missed slot.

---

## Task 4: NotebookLM system

### Current limits (third-party trackers; none is Google's own page)

| Item | Finding | Source |
|---|---|---|
| Name | Reported renamed "Gemini Notebook" in July 2026 | [NLM-trackers] |
| Free plan | 100 notebooks; 50 sources per notebook; 500,000 words or 200 MB per source | [NLM-trackers], sources agree |
| Paid tiers | 100 sources (Plus), 300 (Pro); per-source size does not rise | [NLM-trackers] |
| Daily chats | Conflicting: 50 a day on Free and 200 on Plus, or a compute-based allowance since 2 Sep 2026 refreshing every 5 hours with an undisclosed weekly cap | [NLM-trackers] |
| Unticked sources | Still count against the cap | [NLM-trackers] |
| Current feature list | NOT VERIFIED; the search failed | Check Google's help page for the product |

Your student offer is Google AI Plus, so the Plus row should apply; confirm in the app.

### "Sike Core" notebook

Upload: the rules text below, the fact-sheet template, the brand kit, the originality checklist, your list of banned phrases, the unit style rules, and one finished script as a voice example.

Rules text:

```
SIKE CORE RULES
1. Use only the sources in this notebook. If the answer is not in them,
   say "not in sources".
2. Every figure must come with: unit, year of data, source title, page.
3. Never calculate, convert, round or estimate. Quote the source.
4. If sources disagree, show both. Do not choose.
5. Do not judge source quality. I grade sources myself.
6. Flag any figure labelled estimate, modelled, provisional or forecast.
7. Style for drafts: US spelling; US units first, metric in brackets;
   US dollars with the year; short spoken sentences; no filler.
8. Structure: puzzle, system, strain, Hard Case, what to watch.
9. Banned: fear framing, "shocking", advice, predictions, "documentary".
10. A source row not marked Verified = Y by me does not exist.
```

### Per-video routine

1. New notebook; upload only that video's sources (the PDFs and data files you downloaded, not links).
2. Extraction prompt (in Task 0e).
3. Conflict prompt:

```
Compare all sources. List every case where two sources give different
values, dates, names or definitions for the same thing. Table: topic |
source A value (page) | source B value (page) | likely reason (different
year, unit, definition) or "unclear". Do not say which is right.
```

4. Gaps prompt:

```
My video asks: [PUZZLE]. List what these sources do NOT cover that I
would need to answer it: missing years, missing places, missing cost
components, undefined terms. For each gap, name the kind of publisher
that would hold it. Do not fill the gaps yourself.
```

5. You verify every row on the page and fill the fact sheet.
6. Upload the final script, then run the claim audit:

```
Here is my final script. List every factual claim in it, numbered,
including claims without numbers. For each: quote the sentence | the
supporting passage and page from the sources, or "NOT IN SOURCES" |
whether the script's wording is stronger, weaker or equal to the source.
List separately every number in the script that differs in any digit,
unit or year from the source.
```

### Where it fails, and your check

All [reasoning].

| Weak spot | What goes wrong | Check |
|---|---|---|
| Wide or multi-page tables | Wrong row or column; headers lost | Find the cell on the PDF page |
| Charts and maps in PDFs | Values guessed from an image, or ignored | Use the data annex or spreadsheet |
| Scanned PDFs | Text missing or misread digits (1 and 7, 3 and 8) | Check whether text can be selected; if not, type key tables yourself |
| Mixed units in one table | Unit dropped | Unit column on the fact sheet, filled from the page |
| Dates | Publication year reported as the year of data | Read the table title and notes |
| Footnotes | Dropped | Read them |
| Spreadsheets | Support varies | Export the relevant sheet to PDF or CSV and spot-check |
| Citations | A citation shows where text came from, not that the summary is right | Click through each one used |

---

## Closing answers

### 1. Why is this niche a good fit, and where will AI mislead you?

It fits because the raw material is public, numeric and checkable: ports, canals, grids and cables are measured by agencies that publish tables, so an assistant can find and organise sources quickly while you confirm each number on the page, and your code turns those tables into visuals no one else has. AI will mislead you in the places where this niche is fussy: it will mix units (TEU and tonnes, 20-foot and 40-foot rates, nautical and statute miles), set figures from different years side by side, repeat rankings that are years out of date, confuse a cable's owners with its landing parties or a port authority with its terminal operator, and word a claim more strongly than the source does. It will also hand you a confident number with no source. Your fact sheet is the defence against all of these, which is why it is the one step that cannot be shortened.

### 2. What I must check by hand

1. **Country of residence in Studio and the country and payment method on your AdSense for YouTube profile**, against YouTube's Partner Program availability page.
2. **The IRS treaty list for Rwanda**, and with the RRA or an accountant: registration, regime, and credit for US withholding.
3. **Each topic's two lock checks** (top 10 results; dataset opened and licensed for commercial use), starting with the cables video.
4. **Current Studio labels** for scheduling and the notification box, and the current NotebookLM limits in the app.
5. **Every number in every script on the source page**, plus the Video 1 sea distance and ocean rate.

### 3. The three biggest risks

1. **Monetization and payout standing.** If Rwanda is not an eligible country and your account settings say otherwise, the whole revenue plan rests on something that can be withdrawn.
2. **Workload.** Two sourced videos a week alone, with new tools and little editing experience, is the likeliest point of failure; quality or fact-checking slipping under time pressure would damage the one thing that sets the channel apart.
3. **Platform enforcement against faceless, synthetic-voice channels.** Sweeps in 2026 hit this category broadly [Cliptude] [THR]. Your sourcing and original charts are the mitigation, but the decision is not yours.

---

## Source key

- **[Abondy]** [YouTube monetization countries list 2026](https://abondy.app/guides/youtube-monetization-countries)
- **[Bullock]** [Rwanda and YouTube Monetization: Why the Lists Disagree](https://www.lilachbullock.com/monetize-youtube-channel-in-rwanda/)
- **[YT-YPP-avail]** [YouTube Partner Program availability](https://support.google.com/youtube/answer/7101720?hl=en)
- **[AdSense-pay]** [Add your payment method for AdSense](https://support.google.com/adsense/answer/1714397?hl=en)
- **[KuakLabs]** [When does AdSense first pay on YouTube](https://kuaklabs.com/en/when-does-adsense-first-pay-youtube/)
- **[AIR]** [YouTube payment methods for creators in 2026](https://air.io/en/taxes-payments/rating-of-the-most-reliable-payment-methods-available-on-youtube-for-creators)
- **[State-ICS]** [US State Department, 2025 Investment Climate Statement: Rwanda](https://www.state.gov/reports/2025-investment-climate-statements/rwanda)
- **[KPMG]** [KPMG US treaty tracker](https://kpmg.com/kpmg-us/content/dam/kpmg/pdf/2024/tax/kpmg-treaty-development-tracker.pdf)
- **[W8-guide]** [W-8BEN treaty benefits guide](https://w8benform.com/guides/treaty-benefits-line-10/)
- **[YT-tax]** [US tax requirements for YouTube earnings](https://support.google.com/youtube/answer/10391362?hl=en)
- **[RRA-PIT]** [Rwanda Revenue Authority, personal income tax](https://www.rra.gov.rw/fileadmin/img/pit.html)
- **[HLB]** [HLB Rwanda Tax Guide 2026-2027](https://www.hlbrwanda.com/wp-content/uploads/2026/10/HLB-Rwanda-Tax-Guide-2026-2027.pdf)
- **[TaxPilot]** [Rwanda expat tax 2026](https://taxpilotapp.com/blog/rwanda-expat-tax)
- **[Heavnn]** [Rwanda Personal Income Tax 2026](https://university.heavnn.io/personal-income-tax-system-in-rwanda/)
- **[OpenAcc]** [RW Income Tax](https://www.openaccountants.com/skills/rw-income-tax)
- **[Gumroad]** [Gumroad: Getting paid](https://gumroad.com/help/article/13-getting-paid)
- **[YT-profile]** [Manage your YouTube channel's profile](https://support.google.com/youtube/answer/2657964?hl=en&co=GENIE.Platform%3DDesktop) and [Manage your channel branding](https://support.google.com/youtube/answer/10456525?hl=en&co=GENIE.Platform%3DDesktop)
- **[YT-notify]** [Skip sending upload notifications](https://support.google.com/youtube/answer/7457584?hl=en)
- **[YT-midroll]** [Manage mid-roll ad breaks in long videos](https://support.google.com/youtube/answer/6175006?hl=en)
- **[YT-YPP]** [Updates to the YouTube Partner Program](https://support.google.com/youtube/blog/451804019/updates-to-the-youtube-partner-program-new-earning-opportunities-changes-to-eligibility)
- **[YT-monet]** [YouTube channel monetization policies](https://support.google.com/youtube/answer/1311392?hl=en)
- **[YT-reused]** [FAQ: Reused content](https://support.google.com/youtube/community-guide/271248162)
- **[YT-disclosure]** [Disclosing altered or synthetic content](https://support.google.com/youtube/answer/14328491?hl=en)
- **[Tubefilter]** [YouTube clarifies inauthentic content policy, 13 Jul 2026](https://www.tubefilter.com/2026/07/13/youtube-inauthentic-content-monetization-policy-update/)
- **[THR]** [Hollywood Reporter, 13 Jun 2026](https://www.hollywoodreporter.com/business/digital/faceless-creators-youtube-ai-damage-1236617586/)
- **[Cliptude]** [YouTube Demonetized My Channel (2026)](https://cliptude.com/learn/youtube-demonetized/)
- **[TeleGeo]** [TeleGeography submarine cable FAQs](https://www2.telegeography.com/submarine-cable-faqs-frequently-asked-questions)
- **[UNCTAD-TC]** [UNCTADstat transport costs](https://unctadstat.unctad.org/datacentre/dataviewer/US.TransportCosts)
- **[UNCTAD-LSCI]** [UNCTADstat liner shipping connectivity index](https://unctadstat.unctad.org/datacentre/dataviewer/US.LSCI)
- **[RMT-2026]** [UNCTAD Review of Maritime Transport 2026](https://unctad.org/publication/review-maritime-transport-2026)
- **[WB-CPPI]** [World Bank Container Port Performance Index 2025](https://www.worldbank.org/en/topic/transport/publication/cppi)
- **[PortWatch]** [IMF PortWatch daily chokepoints data](https://portwatch.imf.org/datasets/imf-dataviz::daily-chokepoints-data)
- **[NCTTCA]** [Northern Corridor Transport Observatory 21st edition](https://www.ttcanc.org/wp-content/uploads/2026/08/EN-21-TOP-Report.pdf)
- **[Drewry]** [Drewry World Container Index](https://www.drewry.co.uk/supply-chain-advisors/supply-chain-expertise/world-container-index-assessed-by-drewry)
- **[EIA]** [EIA World Oil Transit Chokepoints](https://www.eia.gov/international/analysis/special-topics/World_Oil_Transit_Chokepoints) and [EIA open data](https://www.eia.gov/opendata/browser/electricity/rto/interchange-data)
- **[USGS]** [USGS Mineral Commodity Summaries 2026](https://pubs.usgs.gov/publication/mcs2026)
- **[ACP]** [Panama Canal Authority draft adjustment](https://pancanal.com/en/the-panama-canal-announces-draft-adjustment-as-part-of-its-operational-water-strategy/) and [Gatun water indicators](https://evtms-rpts.pancanal.com/eng/h2o/GatunWaterIndicators.pdf)
- **[USBR]** [Lake Mead daily elevation](https://data.usbr.gov/catalog/4370/item/6123)
- **[FAO]** [FAO AQUASTAT water withdrawal by sector](https://data.apps.fao.org/catalog/dataset/water-withdrawal-by-sector-national-year)
- **[ENTSO-E]** [ENTSO-E Transparency Platform](https://transparency.entsoe.eu/)
- **[OHRLLS]** [UN-OHRLLS, transport costs in landlocked developing countries](https://www.un.org/ohrlls/sites/www.un.org.ohrlls/files/report_estimating_trade_and_transport_costs_in_lldcs_english.pdf)
- **[OutlierKit]** [GoDocs](https://outlierkit.com/channel/godocumentaries), [The Invisible Hand](https://outlierkit.com/channel/theinvisiblehandco)
- **[Starbelo]** [What Faceless AI Creators Copy From YouTube's Giants](https://starbelo.com/guides/faceless-ai-creators-youtube-giants/)
- **[YTPro]** [Tradeoff Layer stats](https://www.ytproanalytics.com/yt-stats/channel/UCK4OLqlggZDluZ_jNwI9AoQ)
- **[YT page snippet]** [GoDocs](https://www.youtube.com/@GoDocumentaries), [Engineering The Impossible](https://www.youtube.com/channel/UCfuBtB3zJtdz_Z8YI23PHAQ/videos), [Chokepoint Lab](https://www.youtube.com/@chokepointlab/shorts)
- **[NLM-trackers]** [fast.io](https://fast.io/resources/notebooklm-limits/), [Linkly](https://linkly.ai/blog/notebooklm-limits), [presentationscout](https://presentationscout.com/blog/notebooklm-limits/)
