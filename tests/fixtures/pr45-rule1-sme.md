# PR #45: review of plain-language short answers

Reviewed head: `4888932c99e9a4779f7ef7c618e5441e9b7a8e49`. Read-only review.

Reviewed all **47** rows in full. The old and new text matches the previous and current versions of `data/short-answers.csv` at this head. Flagged **18** rows: **6 must-fix** and **12 should-fix**. The other **29** rows need no change.

**Verdict: pass with fixes.** Apply the must-fix replacements before merging.

None of the 95 current short answers contains "meaning", and no changed row loses or changes a number or date. The cervical cancer answer, including the 23.1-expected baseline and the observational-study caveat, is unchanged, as are the kangaroo-care and drowning answers. None of the changed answers currently contains INPE preliminary wording or malaria observational wording. Row 40's refrigerated-storage wording is supported by that page, which says standard oxytocin degrades without cold-chain refrigeration.

## finding-many-cancers-early-with-a-single-blood-test

- Row: 1
- Severity: must-fix
- Problem: The trial name NHS-Galleri, which the catalog uses, was replaced with "National Health Service Galleri", expanding an acronym inside a study name.
- Word count: 60 (previous rewrite: 64)

Replacement:

Many deadly cancers are found only after symptoms appear, when treatment is harder. Multi-cancer early detection tests exist, but the first large randomized trial (NHS-Galleri, 2026), which randomly assigns people to groups, did not reduce late-stage diagnoses overall. Randomized trials have not yet proven that multi-cancer blood tests reduce combined cancers found at a late stage or overall cancer deaths.

## demonstrating-net-energy-fusion-power-for-clean-firm-electricity

- Row: 6
- Severity: should-fix
- Problem: The last sentence explains three technical terms (plasma, first-wall materials, and tritium breeding), exceeding the limit of one explanation per sentence.
- Word count: 88 (previous rewrite: 77)

Replacement:

Fusion could provide abundant, low-carbon electricity available whenever it is needed, but no fusion machine has yet produced more energy than it consumes in a power-plant-relevant way. On September 9, 2026, Tokamak Energy announced completion of a 14-month test campaign on its Demo4 fusion magnet system. Beyond net energy from plasma, an electrically charged gas, fusion power plants still lack a closed fuel cycle that lets the plant produce its own tritium fuel. They also lack qualified neutron-resistant materials for the inner wall that directly faces the plasma.

## raising-solar-panel-efficiency-with-perovskite-silicon-tandem-cells

- Row: 7
- Severity: should-fix
- Problem: "utility-scale adoption proven enough for banks to finance large plants" is awkward and leaves unclear what must be proven.
- Word count: 73 (previous rewrite: 72)

Replacement:

Conventional silicon solar cells are approaching practical efficiency limits, so getting more power from the same area and cost matters for the energy transition. Perovskite-on-silicon tandem cells add a perovskite layer to capture more sunlight and are now being shipped commercially, but in small volumes. Proving 25-year outdoor durability and moisture/heat stability for the perovskite top cell remains the main hurdle to utility-scale adoption, because banks need this proof before financing large plants.

## finding-and-fixing-hidden-leaks-in-urban-water-networks

- Row: 10
- Severity: must-fix
- Problem: The rewrite merges two separate methods, in-pipe sensors and acoustic analytics, into "In-pipe sensors that listen for leak sounds".
- Word count: 74 (previous rewrite: 72)

Replacement:

Water utilities lose large volumes of treated water through leaks in aging pipes, worsening scarcity. In-pipe sensors and methods that listen for leak sounds locate hidden leaks so utilities can repair them and reduce losses. In Vietnam, lack of financing and poor construction and repair quality stall non-revenue water reduction (cutting the share of supplied water that is never billed, including losses from leaks, theft, and metering errors, and water supplied free of charge).

## destroying-pfas-forever-chemicals-in-water-and-waste

- Row: 11
- Severity: should-fix
- Problem: In the list "drinking water, biosolids or treated sewage sludge, and industrial waste", "or" can read as presenting two alternatives rather than explaining biosolids, and the last clause is awkward.
- Word count: 69 (previous rewrite: 71)

Replacement:

Per- and polyfluoroalkyl substances (PFAS) persist in drinking water, treated sewage sludge, and industrial waste, and conventional treatment only concentrates them for disposal elsewhere. Destruction technologies such as supercritical water oxidation, which breaks chemicals down with extremely hot, high-pressure water, break PFAS down, but are only now moving into municipal projects. These technologies face high energy, pressure, and corrosion costs and, for dilute water, require concentrating the chemicals first.

## recycling-treated-wastewater-into-safe-drinking-water

- Row: 12
- Severity: should-fix
- Problem: The rewrite drops the explanation that Singapore PUB is the national water agency, leaving the abbreviation unexplained.
- Word count: 66 (previous rewrite: 60)

Replacement:

Many regions face growing water stress while treated wastewater is discharged unused; cities and communities facing shortages would benefit from a drought-resilient water source. Singapore PUB is the national water agency. It supplies about 40% of Singapore's water demand with NEWater, its highly purified recycled water. Public skepticism, fragmented state permitting rules, and high advanced-treatment energy costs slow sending treated wastewater straight into the drinking-water supply.

## giving-rain-fed-smallholder-farmers-affordable-irrigation

- Row: 13
- Severity: should-fix
- Problem: "sold as pay-as-you-go, paying in small amounts over time" drops "financing" and reads as if the pumps themselves make the payments.
- Word count: 77 (previous rewrite: 74)

Replacement:

Most small-scale farmers in places like Kenya rely entirely on rainfall, leaving harvests and incomes exposed to drought; small-scale farm families would benefit from reliable water for crops. Solar-powered irrigation pumps sold through financing that lets farmers pay in small amounts over time can make irrigation affordable as a stand-alone option, away from the power grid, but irrigation potential remains largely untapped. Upfront pump financing gaps and unregulated groundwater depletion constrain sustainable solar irrigation for small-scale farmers.

## recovering-critical-battery-minerals-through-large-scale-battery-recycling

- Row: 18
- Severity: should-fix
- Problem: The noun stack "low-value lithium iron phosphate (LFP) battery chemical designs" is awkward.
- Word count: 71 (previous rewrite: 69)

Replacement:

Lithium, cobalt, nickel, and copper are costly to mine and come from concentrated supply chains, while used batteries hold large amounts of these materials; manufacturers, consumers, and communities affected by mining would benefit from recovering them. Recycling already recovers critical minerals at significant scale in some regions. Sparse end-of-life electric vehicle (EV) battery volumes, hazardous transport costs, and the low-value chemical designs of lithium iron phosphate (LFP) batteries squeeze recycler margins.

## searching-collapsed-buildings-for-disaster-survivors-with-robots

- Row: 23
- Severity: should-fix
- Problem: "changes from place to place" no longer clearly refers to changes in radio signals.
- Word count: 67 (previous rewrite: 64)

Replacement:

After earthquakes and building collapses, rescuers cannot safely reach many voids where survivors may be trapped. Snake-like and other search robots with cameras can enter tight spaces and help teams locate survivors, and have been used in real disaster responses, but are not yet standard rescue equipment. Severe weakening of radio signals and changes in those signals from place to place inside collapsed buildings disrupt emergency-responder communications.

## connecting-new-clean-power-and-storage-to-the-grid-faster

- Row: 29
- Severity: must-fix
- Problem: The rewrite drops "better use of existing lines", and both remaining explanations are awkward ("waiting in interconnection queues, lists to connect to the grid" and "reconductoring, replacing power lines...").
- Word count: 69 (previous rewrite: 67)

Replacement:

Thousands of gigawatts of proposed generation and storage are on waiting lists to connect to the grid. Faster interconnection processes and better use of existing lines, by restringing them with higher-capacity wire, can add capacity sooner. The International Energy Agency said in 2026 that planning, permitting, and completing new grid infrastructure can take 5 to 15 years, compared with 1 to 5 years for new solar and wind projects.

## keeping-power-on-during-disasters-with-resilient-community-microgrids

- Row: 30
- Severity: should-fix
- Problem: The first use of "microgrids" no longer tells the reader that they are local power systems.
- Word count: 66 (previous rewrite: 64)

Replacement:

Storms and fragile grids leave communities without power for days or weeks, disrupting water, health care and communications; residents of disaster-prone and remote areas would benefit most. Solar, storage, and local power systems that can operate independently of the main grid can keep critical services running. Missing utility prices and rules for connecting local power systems slow interconnection approvals, and unvalued resilience benefits block community projects.

## decarbonizing-heating-with-heat-pumps-and-cleaner-district-heating

- Row: 31
- Severity: should-fix
- Problem: "heat piped through a neighborhood a year from treated wastewater" puts the time phrase in an awkward position.
- Word count: 72 (previous rewrite: 70)

Replacement:

Heating buildings relies heavily on fossil fuels, driving emissions and exposure to fuel price swings; households, cities, and the climate would benefit from cleaner, more efficient heating. Helen's Eiranranta heat pump plant in Helsinki began operating in 2026 and produces about 300 gigawatt-hours (GWh) of heat a year from treated wastewater and pipes it through a neighborhood. High upfront installation costs, unfavorable electricity-to-gas price ratios, and skilled installer shortages stall heat pumps.

## decarbonizing-ocean-shipping-with-green-methanol-ammonia-and-wind-propulsion

- Row: 37
- Severity: must-fix
- Problem: The rewrite drops "fossil" from "heavy fossil bunker fuels", an important distinction on a shipping decarbonization page.
- Word count: 71 (previous rewrite: 70)

Replacement:

International maritime shipping carries the vast majority of global trade while burning heavy fossil ship fuels that drive roughly 3% of global greenhouse gas emissions. On June 1, 2026, the International Windship Association reported that more than 100 large cargo ships (over 400 gross metric tons) had wind propulsion systems installed. Scarce green fuel supply, high fuel cost premiums, and lack of global ship refueling facilities at ports block fleetwide adoption.

## eliminating-malaria-with-next-generation-vaccines-and-vector-control

- Row: 41
- Severity: must-fix
- Problem: The rewrite drops "African", broadening a claim about insecticide resistance in African malaria vectors.
- Word count: 67 (previous rewrite: 66)

Replacement:

Malaria remains one of the deadliest preventable infectious diseases, disproportionately killing young children in sub-Saharan Africa. As of January 28, 2026, 25 malaria-endemic countries in Africa had introduced malaria vaccines (RTS,S and R21) into routine childhood immunization programs with Gavi support, with over 39 million doses delivered. Widespread insecticide resistance in African mosquitoes that carry malaria and persistent funding gaps erode gains from bed nets and vaccines.

## preventing-deaths-and-disability-from-snakebite-envenoming-with-recombinant-and-ai-designed-antivenoms

- Row: 43
- Severity: should-fix
- Problem: The second sentence explains two terms, and its explanation of target product profiles is separated from that term; the last sentence is also awkward.
- Word count: 86 (previous rewrite: 86)

Replacement:

Venomous snakebites kill over 100,000 people each year and leave roughly 300,000 more with permanent disabilities such as amputations, disproportionately harming rural agricultural workers and children in South Asia and sub-Saharan Africa. On December 31, 2025, WHO published its first set of minimum and optimum characteristics for new snakebite treatments. These cover small-molecule drugs and engineered antibody medicines made in living cells. Fragmented low-income markets, cold-chain dependence, and complex multi-toxin venoms stall efforts to move lab findings into patient trials and to improve rural antivenom access.

## replacing-pfas-forever-chemicals-in-textiles-coatings-and-food-packaging-with-fluorine-free-materials

- Row: 44
- Severity: should-fix
- Problem: "whether replacements prove harmful too" loses the idea of risk, and the last sentence leaves "regrettable substitutes" as jargon.
- Word count: 79 (previous rewrite: 74)

Replacement:

Per- and polyfluoroalkyl substances (PFAS) are prized for grease-, water-, and stain-resistance in food packaging, outdoor textiles, and industrial coatings, but persist indefinitely in ecosystems and human bloodstreams. A 2025 Environmental Science & Technology review maps fluorine-free substitutes across food-contact paper, textiles, and coatings, and evaluates whether they perform as well as PFAS, along with the risk that replacements prove harmful too. Matching PFAS oil/grease repellency, wash durability, and low coating cost without introducing other harmful substances remains difficult.

## securing-biological-ai-design-tools-against-pathogen-misuse

- Row: 45
- Severity: should-fix
- Problem: "risks that the same tools can be used for benefit or harm" is awkward and describes beneficial use as part of the risk, and the rewrite drops "synthetic" from the proteins.
- Word count: 75 (previous rewrite: 77)

Replacement:

Protein language models and AI-enabled biological design tools accelerate vaccine and therapeutic discovery, but when paired with automated laboratory workflows, the same tools can be used for harm as well as benefit. Harmful uses include generating synthetic proteins similar to existing proteins that can evade biosecurity screening or optimizing viral fitness. No responsive governance framework ties biosecurity guardrails to AI biological tool advances, even as many of 21 identified hazardous capabilities already reach moderate risk.

## controlling-toxic-freshwater-harmful-algal-blooms-and-nutrient-runoff

- Row: 46
- Severity: must-fix
- Problem: The rewrite drops "targeted" from "targeted in situ treatments".
- Word count: 68 (previous rewrite: 67)

Replacement:

Toxic freshwater cyanobacterial harmful algal blooms (CyanoHABs) are rising in incidence and magnitude worldwide, threatening drinking water supplies, public health, and freshwater ecosystems. Durable control requires pairing early monitoring and targeted treatments applied in the water body itself with upstream external nutrient-load reductions and internal sediment-phosphorus management. In-water cyanobacterial bloom controls have poorly documented effectiveness across water-body types, risk unintended ecological harm, and fail without addressing nutrient loads.
