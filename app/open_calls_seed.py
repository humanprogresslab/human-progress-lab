"""Open calls: "notes we'd like written" prompts, seeded per catalog problem.

Each entry maps a problem slug to 2-3 ``(title, brief_hint, thread_type)``
prompts. ``thread_type`` is the composer type pre-selected when someone clicks
"Write this note" (``existing_work`` for map-the-landscape prompts,
``progress_update`` for evidence / results prompts).

Critical and High priority problems have hand-written prompts naming the
specific technical, clinical, regulatory, or economic bottleneck. The rest are
written per problem and per domain rather than from a single template.
"""
from __future__ import annotations

EW = "existing_work"
PU = "progress_update"

OPEN_CALL_PROMPTS: dict[str, list[tuple[str, str, str]]] = {
    # ------------------------------------------------------------------ Critical
    "pandemic-early-detection-and-rapid-response": [
        ("Which wastewater, genomic, or clinical signals detect a novel outbreak earliest?",
         "Compare lead time and false-alarm rates across wastewater surveillance, metagenomic sequencing, and syndromic data.", PU),
        ("What breaks between detecting an outbreak and mounting a response?",
         "Trace a recent outbreak from first signal to public action and name the handoff, legal, or capacity delay that cost the most time.", PU),
        ("Which labs, networks, or startups building pathogen-agnostic surveillance are missing from our map?",
         "Name groups doing open genomic surveillance or early-warning analytics that are not yet in our research notes, with a source.", EW),
    ],
    "antimicrobial-resistance": [
        ("Why have so few new antibiotic classes reached patients since the 1980s?",
         "Separate the science problem (finding novel targets) from the market problem (low returns on reserve antibiotics).", PU),
        ("Do subscription or pull-incentive models actually bring new antibiotics to market?",
         "Look at the UK subscription pilot, PASTEUR Act proposals, and similar schemes, and what evidence exists on their effect.", EW),
        ("Where do rapid diagnostics change prescribing enough to slow resistance?",
         "Find trials or health-system data showing point-of-care tests cut unnecessary antibiotic use, and where they failed to.", PU),
    ],
    # ---------------------------------------------------------------------- High
    "screening-synthetic-dna-orders-to-prevent-the-misuse-of-dangerous-pathogens": [
        ("How well do current DNA-synthesis screening systems catch hazardous sequences?",
         "Summarize what is known about screening coverage, obfuscated or variant sequences, and gaps among smaller or benchtop synthesizers.", PU),
        ("What would mandatory screening cost providers, and who pays?",
         "Estimate compliance cost for commercial and benchtop synthesis and the policy options (regulation, funding, standards) on the table.", PU),
        ("Which screening tools, providers, or standards bodies are missing from our map?",
         "List synthesis companies, screening software efforts, and standards groups not yet in our notes, with sources.", EW),
    ],
    "developing-broad-spectrum-antivirals-ready-for-the-next-viral-outbreak": [
        ("Which viral families still have no approved antiviral, and why?",
         "Map approved antivirals by family and identify the families most likely to cause the next outbreak for which no antiviral is ready.", EW),
        ("What stops promising broad-spectrum candidates from reaching stockpiles?",
         "Cover clinical trial design for sporadic outbreaks, manufacturing readiness, and procurement commitments.", PU),
        ("Is there a credible plan to have antivirals ready on day one of an outbreak?",
         "Look at proposals for pre-positioned antiviral libraries or platform trials and how far they have progressed.", EW),
    ],
    "diagnosing-unknown-infections-fast-with-pathogen-agnostic-tests-near-the-patient": [
        ("How close is metagenomic sequencing to a same-day, near-patient diagnosis?",
         "Compare turnaround time, cost per sample, and accuracy of sequencing-based tests against culture and PCR panels.", PU),
        ("What regulatory pathway exists for pathogen-agnostic diagnostic tests?",
         "Explain how regulators evaluate tests that can detect organisms not known in advance, and where that slows approval.", PU),
        ("Which groups building portable sequencing or host-response tests are missing from our map?",
         "Name labs, companies, or clinical programs working on agnostic diagnostics that our notes do not yet cover.", EW),
    ],
    "getting-outbreak-vaccines-to-people-faster-with-heat-stable-needle-free-vaccines": [
        ("How much time could thermostable or needle-free vaccines save in an outbreak?",
         "Quantify cold-chain and administration bottlenecks in recent campaigns and what formulation or delivery changes would remove them.", PU),
        ("Where do microarray patches or oral formulations stand in clinical trials?",
         "Summarize the latest trial results for needle-free delivery and the manufacturing hurdles to scaling it.", PU),
        ("Which manufacturers or partnerships working on heat-stable vaccines are missing from our map?",
         "Identify developers and funders of thermostable or patch vaccines not yet in our research notes.", EW),
    ],
    "foundational-learning-in-low-income-countries": [
        ("Which foundational literacy and numeracy programs have scaled and kept their learning gains?",
         "Compare Teaching at the Right Level, structured pedagogy, and similar programs on cost per child and durability at scale.", EW),
        ("What blocks governments from adopting proven learning programs nationwide?",
         "Look at teacher capacity, curriculum alignment, financing, and political cycles in countries that tried to scale.", PU),
        ("How is learning poverty measured consistently across low-income countries?",
         "Summarize the assessment data available and where measurement gaps make progress hard to track.", PU),
    ],
    "long-duration-energy-storage": [
        ("What duration of storage does a mostly renewable grid actually need?",
         "Summarize modeling on multi-day and seasonal storage needs and how it changes with transmission and firm clean power.", PU),
        ("Which long-duration technologies are closest to competitive cost per kWh stored?",
         "Compare iron-air, flow batteries, pumped hydro, thermal, and compressed-air storage on cost, efficiency, and deployment.", EW),
        ("How should markets pay for storage that runs only a few times a year?",
         "Explain the revenue problem for rare-use capacity and the market designs or contracts proposed to solve it.", PU),
    ],
    "safe-drinking-water-and-sanitation-access": [
        ("Why do many rural water points fail within a few years of installation?",
         "Find data on breakdown rates and the maintenance, financing, and supply-chain models that keep services working.", PU),
        ("Which sanitation approaches reduce disease most cost-effectively?",
         "Compare community-led sanitation, subsidized toilets, and sewered options on health outcomes and sustained use.", EW),
        ("Which organizations delivering durable water and sanitation services are missing from our map?",
         "Name utilities, NGOs, or service providers with strong uptime records that our notes do not yet cover.", EW),
    ],
    # ---------------------------------------------------------------- Biosecurity
    "making-indoor-air-safer-with-far-uvc-light-that-inactivates-airborne-pathogens": [
        ("What does real-world evidence say about far-UVC reducing infections in occupied rooms?",
         "Separate lab inactivation results from occupied-space trials, and note ozone or skin-safety findings.", PU),
        ("What would safe far-UVC installation cost per classroom or clinic?",
         "Estimate fixture, installation, and maintenance costs and compare with ventilation upgrades.", PU),
    ],
    # -------------------------------------------------------------------- Climate
    "carbon-dioxide-removal-at-scale": [
        ("Which carbon removal pathways can verify permanent storage credibly today?",
         "Compare direct air capture, enhanced weathering, biochar, and biomass storage on measurement and permanence.", EW),
        ("What does a metric ton of durable removal cost now, and what drives it down?",
         "Gather current price data from offtake deals and the cost curves companies project.", PU),
    ],
    "detecting-methane-super-emitters-from-space-so-leaks-can-be-fixed": [
        ("How often are satellite-detected methane leaks actually fixed?",
         "Look for follow-up data on notifications sent to operators and the share that led to repairs.", PU),
        ("Which satellites and analytics providers cover methane super-emitters, and where are the gaps?",
         "Map public and commercial methane-monitoring missions and their detection limits.", EW),
    ],
    "giving-communities-earlier-warnings-of-floods-and-extreme-weather-with-ai-foreca": [
        ("Do AI weather forecasts improve flood warnings where data is sparse?",
         "Compare AI and physics-based forecasts on extreme events, especially in regions with few gauges.", PU),
        ("What stops an accurate forecast from becoming a warning people act on?",
         "Trace last-mile alert delivery, trust, and evacuation capacity in recent flood disasters.", PU),
        ("Which early-warning initiatives for vulnerable regions are missing from our map?",
         "Name forecasting groups, humanitarian programs, or national services doing notable work not yet in our notes.", EW),
    ],
    "detecting-wildfires-early-enough-to-stop-them-from-spreading": [
        ("How early can cameras, satellites, and sensors detect a wildfire ignition?",
         "Compare detection times and false alarms across camera networks, satellite passes, and ground sensors.", PU),
        ("What limits rapid response after a fire is detected early?",
         "Look at dispatch, aircraft availability, and terrain constraints that decide whether early detection matters.", PU),
    ],
    "warning-vulnerable-people-about-dangerous-heat-before-it-strikes": [
        ("Which heat-health warning systems have measurably reduced deaths?",
         "Find evaluations of heat action plans and alert systems with mortality outcomes.", EW),
        ("How do heat warnings reach people without phones, cooling, or stable housing?",
         "Cover outreach models for outdoor workers, older adults, and informal settlements.", PU),
    ],
    "cutting-methane-emissions-from-cattle-with-feed-additives": [
        ("How much do methane-reducing feed additives cut emissions in real herds?",
         "Compare trial results for 3-NOP, seaweed, and other additives in feedlot versus grazing cattle.", PU),
        ("What does it cost a farmer to adopt a feed additive, and who pays?",
         "Estimate per-animal cost and the incentives, credits, or supply-chain programs that could cover it.", PU),
        ("Which additive developers or grazing delivery methods are missing from our map?",
         "Name companies and research groups working on pasture delivery (boluses, supplements) not yet in our notes.", EW),
    ],
    # ------------------------------------------------------------------ Education
    "giving-every-student-an-effective-personal-ai-tutor": [
        ("Do AI tutors improve learning, or just help students finish tasks?",
         "Look for randomized or classroom studies comparing AI tutors with and without guardrails that make students think.", PU),
        ("What would an AI tutor cost per student in low-resource schools?",
         "Estimate device, connectivity, and model costs and compare with human tutoring programs.", PU),
    ],
    "making-phones-and-learning-tools-accessible-to-sign-language-users": [
        ("How well does sign-language recognition work across different sign languages?",
         "Summarize accuracy and dataset coverage, noting how few sign languages have large training data.", PU),
        ("Which sign-language datasets, tools, or Deaf-led organizations are missing from our map?",
         "Name efforts building sign-language technology with Deaf communities that our notes do not cover.", EW),
    ],
    "reducing-teacher-workload-with-ai-lesson-planning-assistants": [
        ("How many hours do AI planning tools actually save teachers?",
         "Find usage data or studies measuring time saved and the quality of AI-generated lesson plans.", PU),
        ("What do teachers say they need from planning assistants?",
         "Summarize teacher surveys or pilots on curriculum alignment, local context, and trust.", PU),
    ],
    "making-speech-technology-work-for-low-resource-languages": [
        ("Which low-resource languages now have usable speech recognition, and which are still left out?",
         "Map language coverage of major speech models and the error rates for underrepresented languages.", EW),
        ("What data collection approaches work for languages with little recorded speech?",
         "Compare community recording efforts, self-supervised pretraining, and transfer from related languages.", PU),
    ],
    "helping-blind-and-low-vision-people-understand-the-visual-world-with-ai": [
        ("How do blind and low-vision users actually use AI description tools day to day?",
         "Look for user studies on accuracy, trust, and where AI descriptions fail or mislead.", PU),
        ("Which assistive AI apps or research groups for blind users are missing from our map?",
         "Name products and labs working on scene description, navigation, or reading assistance not yet in our notes.", EW),
    ],
    # --------------------------------------------------------------------- Energy
    "demonstrating-net-energy-fusion-power-for-clean-firm-electricity": [
        ("What engineering problems remain between fusion gain and a working power plant?",
         "Cover tritium breeding, materials that survive neutron damage, heat extraction, and maintenance.", PU),
        ("Which fusion approaches and companies are missing from our map?",
         "List magnetic, inertial, and alternative fusion efforts and their stated timelines, with sources.", EW),
    ],
    "raising-solar-panel-efficiency-with-perovskite-silicon-tandem-cells": [
        ("How long do perovskite tandem cells last outdoors?",
         "Summarize stability and degradation data from field tests compared with 25-year silicon warranties.", PU),
        ("Which manufacturers are closest to commercial tandem module production?",
         "Map pilot lines and announced commercial launches, with efficiency and durability claims.", EW),
    ],
    "reducing-dependence-on-lithium-with-sodium-ion-batteries": [
        ("Where do sodium-ion batteries beat lithium iron phosphate on cost today?",
         "Compare cell costs, energy density, and cycle life, and the applications where sodium-ion makes sense.", PU),
        ("What supply chain does sodium-ion manufacturing still depend on?",
         "Look at cathode materials, hard carbon anodes, and production capacity outside China.", PU),
    ],
    "making-clean-firm-power-widely-available-with-enhanced-geothermal-systems": [
        ("What did recent enhanced geothermal pilots prove about cost and output?",
         "Summarize results from commercial EGS pilots, including flow rates, decline, and drilling costs.", PU),
        ("Where can enhanced geothermal be built beyond today's hydrothermal sites?",
         "Look at resource assessments and drilling depth versus cost across regions.", PU),
    ],
    "building-advanced-nuclear-reactors-that-are-cheaper-and-safer-to-deploy": [
        ("Why have recent nuclear builds run so far over budget, and what would change that?",
         "Compare cost overruns across projects and the role of design standardization, licensing, and workforce.", PU),
        ("Where do small modular and advanced reactor designs stand in licensing?",
         "Summarize regulatory approvals, first-of-a-kind projects, and fuel supply constraints such as HALEU.", EW),
    ],
    "producing-low-emissions-hydrogen-cheaply-enough-to-decarbonize-industry": [
        ("What would electrolytic hydrogen need to cost to compete in industry?",
         "Compare current green hydrogen costs with fossil hydrogen and the electricity price and utilization needed.", PU),
        ("Which industrial uses of clean hydrogen are real, and which are hype?",
         "Separate uses without alternatives (fertilizer, steel, chemicals) from those better served by electrification.", EW),
    ],
    # ----------------------------------------------------------------------- Food
    "making-animal-free-dairy-proteins-at-scale-through-precision-fermentation": [
        ("What is the unit cost of precision-fermented dairy protein versus conventional dairy?",
         "Find cost estimates, fermentation yields, and the scale needed to reach price parity.", PU),
        ("Which regulatory approvals have precision-fermented proteins received, and where?",
         "Map approvals by country and the labeling or safety questions that slow them.", EW),
    ],
    "breeding-climate-and-stress-tolerant-staple-crops-with-genome-editing": [
        ("Which genome-edited crops have reached farmers, and with what results?",
         "List approved or released edited varieties and evidence on yield under drought, heat, or disease.", EW),
        ("How do regulations treat gene-edited crops differently from GMOs?",
         "Compare regulatory approaches across major growing regions and their effect on smallholder access.", PU),
    ],
    "diagnosing-crop-pests-and-diseases-for-smallholder-farmers-with-smartphone-ai": [
        ("How accurate are smartphone crop-diagnosis apps in farmers' fields?",
         "Compare lab accuracy with field performance across crops, lighting, and phone quality.", PU),
        ("Do diagnosis apps change what farmers do, and do yields improve?",
         "Look for evidence on advice uptake, treatment choices, and outcomes for smallholders.", PU),
    ],
    "cutting-fresh-food-waste-in-grocery-supply-chains-with-ai-forecasting": [
        ("How much food waste do AI forecasting tools cut for grocers?",
         "Find reported reductions in waste and stockouts, and how they were measured.", PU),
        ("Which forecasting or markdown optimization providers are missing from our map?",
         "Name companies and retailer programs tackling fresh-food waste not yet in our notes.", EW),
    ],
    "preventing-post-harvest-losses-with-affordable-cold-storage-for-smallholder-farm": [
        ("What share of perishable harvests do smallholders lose, and where does cold storage help most?",
         "Gather loss estimates by crop and region and evidence that cooling raises farmer income.", PU),
        ("Which pay-as-you-store or solar cold-room models are financially sustainable?",
         "Compare business models for shared cold storage and their utilization and repayment records.", EW),
    ],
    "helping-smallholder-farmers-use-the-right-fertilizer-with-fast-low-cost-soil-tes": [
        ("How accurate are low-cost or portable soil tests compared with lab analysis?",
         "Compare sensor, test-kit, and spectroscopy approaches on nutrient recommendations.", PU),
        ("Do soil-test recommendations change fertilizer use and yields for smallholders?",
         "Look for trials showing whether farmers follow recommendations and the effect on yield and cost.", PU),
    ],
    # --------------------------------------------------------------------- Health
    "finding-many-cancers-early-with-a-single-blood-test": [
        ("How well do multi-cancer early detection tests find early-stage cancers?",
         "Summarize sensitivity by stage and cancer type, and false-positive rates, from trials.", PU),
        ("Does earlier detection by blood test actually reduce cancer deaths?",
         "Explain what outcome trials are underway and why stage shift alone is not proof of benefit.", PU),
        ("Which multi-cancer detection developers or trials are missing from our map?",
         "Name companies, cohorts, and national screening trials not yet in our notes.", EW),
    ],
    "discovering-new-medicines-faster-with-ai-driven-drug-design": [
        ("Have AI-designed drug candidates succeeded in clinical trials?",
         "Track AI-discovered candidates through trial phases and compare success rates with conventional discovery.", PU),
        ("Where does AI speed up drug discovery, and where is the bottleneck elsewhere?",
         "Separate target identification and molecule design from clinical trials, manufacturing, and approval time.", PU),
    ],
    "screening-people-with-diabetes-for-eye-disease-in-primary-care-with-autonomous-a": [
        ("Does autonomous AI screening increase follow-up eye care for people with diabetes?",
         "Find evidence on screening uptake, referral completion, and outcomes in primary care.", PU),
        ("What does deploying autonomous retinal screening cost a clinic?",
         "Cover camera cost, reimbursement, workflow, and image-quality issues.", PU),
    ],
    "finding-undiagnosed-tuberculosis-with-ai-reading-of-chest-x-rays": [
        ("How does AI chest X-ray reading perform in TB screening programs?",
         "Summarize accuracy against WHO targets and performance across populations and equipment.", PU),
        ("What happens after an AI flags possible TB: are people confirmed and treated?",
         "Look at confirmatory testing capacity and treatment linkage after screening.", PU),
    ],
    "giving-rural-pregnant-women-access-to-ultrasound-with-ai-assisted-portable-devic": [
        ("Can midwives and nurses capture diagnostic-quality ultrasound with AI guidance?",
         "Find studies on image quality and detection of high-risk pregnancies by non-specialists.", PU),
        ("Which portable ultrasound programs for rural maternal care are missing from our map?",
         "Name device makers, NGOs, and health ministries running AI-assisted obstetric ultrasound not yet in our notes.", EW),
    ],
    "detecting-sepsis-early-enough-to-treat-it-in-hospitals": [
        ("Do sepsis prediction alerts improve patient outcomes?",
         "Compare studies of predictive alerts on mortality and treatment timing, including alert fatigue.", PU),
        ("Why do hospitals still miss sepsis despite screening protocols?",
         "Look at workflow, staffing, and diagnostic uncertainty that delay recognition and antibiotics.", PU),
    ],
    # ------------------------------------------------------------- Infrastructure
    "connecting-new-clean-power-and-storage-to-the-grid-faster": [
        ("How long do clean energy projects wait in interconnection queues, and why?",
         "Gather queue wait times and withdrawal rates, and the study processes that cause delays.", PU),
        ("Which interconnection reforms have actually sped up grid connections?",
         "Compare reforms such as cluster studies and first-ready, first-served rules and their results.", EW),
    ],
    "inspecting-aging-bridges-and-roads-faster-and-more-consistently": [
        ("How consistent are human bridge inspections, and can drones or sensors improve them?",
         "Look at inspector variability studies and evidence on automated inspection accuracy.", PU),
        ("Which agencies or companies using AI or drones for infrastructure inspection are missing from our map?",
         "Name deployments and research groups not yet in our notes.", EW),
    ],
    "keeping-power-on-during-disasters-with-resilient-community-microgrids": [
        ("How did community microgrids perform in recent disasters?",
         "Find cases where microgrids kept critical facilities powered and where they failed.", PU),
        ("What makes a community microgrid affordable to build and maintain?",
         "Cover capital cost, ownership models, and utility rules that affect viability.", PU),
    ],
    "decarbonizing-heating-with-heat-pumps-and-cleaner-district-heating": [
        ("How do heat pumps perform in cold climates and older buildings?",
         "Summarize field performance data in cold regions and retrofit requirements.", PU),
        ("What is the installed cost of a heat pump versus a gas boiler, and what closes the gap?",
         "Compare upfront and running costs and the incentives or installer capacity that affect uptake.", PU),
    ],
    "building-affordable-housing-faster-and-at-lower-cost": [
        ("Which rules add the most time and cost to building affordable housing?",
         "Look at zoning, permitting timelines, parking minimums, and approval processes with cost data.", PU),
        ("Does factory-built or modular housing lower costs in practice?",
         "Compare modular and conventional construction costs and why some modular firms struggled.", EW),
        ("Which housing innovations or policy reforms with measured results are missing from our map?",
         "Name programs, builders, or cities that cut cost or time with evidence, not yet in our notes.", EW),
    ],
    "connecting-remote-schools-and-communities-to-reliable-internet": [
        ("What does it cost to connect a remote school, and which technologies are cheapest?",
         "Compare fiber, fixed wireless, satellite, and community networks on cost per connection and reliability.", PU),
        ("Which community network or school connectivity programs are missing from our map?",
         "Name initiatives connecting remote schools with evidence of sustained service.", EW),
    ],
    # ------------------------------------------------------------------ Materials
    "producing-low-carbon-cement-and-concrete-at-commercial-scale": [
        ("What is the cost premium of low-carbon cement versus ordinary Portland cement?",
         "Compare prices for limestone calcined clay, supplementary cementitious materials, and carbon-captured cement.", PU),
        ("Do building codes and standards allow low-carbon cement blends?",
         "Explain prescriptive versus performance-based standards and where codes slow adoption.", PU),
    ],
    "recycling-hard-to-recycle-pet-plastics-with-engineered-enzymes": [
        ("Can enzymatic PET recycling compete with virgin plastic on cost?",
         "Compare enzyme recycling costs and yields with virgin PET and mechanical recycling.", PU),
        ("Which enzymatic or chemical recycling plants are operating at commercial scale?",
         "Map plants, capacities, and announced projects, noting delays or closures.", EW),
    ],
    "recovering-critical-battery-minerals-through-large-scale-battery-recycling": [
        ("How much lithium, nickel, and cobalt can battery recycling recover, and at what cost?",
         "Compare recovery rates and economics of hydrometallurgical and direct recycling.", PU),
        ("Will there be enough end-of-life batteries to supply recyclers this decade?",
         "Look at feedstock forecasts, manufacturing scrap, and collection rates.", PU),
    ],
    "discovering-useful-new-materials-faster-with-ai-and-autonomous-labs": [
        ("Have AI-predicted materials been synthesized and shown useful properties?",
         "Separate predicted candidates from experimentally verified materials with practical performance.", PU),
        ("Which autonomous labs or materials databases are missing from our map?",
         "Name self-driving lab efforts and open materials datasets not yet in our notes.", EW),
    ],
    "making-steel-without-coal-using-green-hydrogen": [
        ("What is the cost gap between green hydrogen steel and coal-based steel?",
         "Compare production costs and the hydrogen price and electricity cost that close the gap.", PU),
        ("Which hydrogen steel projects have reached production, and which slipped?",
         "Track announced plants, final investment decisions, and delays.", EW),
    ],
    "producing-nitrogen-fertilizer-with-low-carbon-ammonia": [
        ("What does low-carbon ammonia cost compared with conventional ammonia?",
         "Compare green and blue ammonia costs with fossil ammonia and the effect on fertilizer prices.", PU),
        ("Which low-carbon ammonia projects are operating or under construction?",
         "Map projects, capacities, and offtake agreements.", EW),
    ],
    # ------------------------------------------------------------------- Robotics
    "removing-weeds-without-herbicides-or-hand-labor-using-ai-laser-weeding-robots": [
        ("What does laser or robotic weeding cost per acre versus herbicides or hand weeding?",
         "Compare operating costs, speed, and effectiveness across crops.", PU),
        ("Can smallholder or lower-income farms access weeding robots?",
         "Look at service models, smaller machines, and financing for farms that cannot buy robots.", PU),
    ],
    "automating-harvest-of-delicate-fruits-and-vegetables-amid-farm-labor-shortages": [
        ("Which delicate crops can robots harvest reliably today?",
         "Compare robotic harvesting success rates and speed for strawberries, apples, and other delicate produce.", PU),
        ("Why have many harvesting robot startups struggled commercially?",
         "Look at reliability, crop variability, seasonality, and cost versus hand labor.", EW),
    ],
    "restoring-mobility-for-people-with-paralysis-using-wearable-robotic-exoskeletons": [
        ("Do exoskeletons improve daily life for people with paralysis outside the clinic?",
         "Find evidence on home and community use, not just rehabilitation sessions.", PU),
        ("What do personal exoskeletons cost, and does insurance cover them?",
         "Summarize prices, reimbursement decisions, and affordability barriers.", PU),
    ],
    "searching-collapsed-buildings-for-disaster-survivors-with-robots": [
        ("How have robots actually been used in disaster search and rescue?",
         "Review deployments after earthquakes and collapses and what responders found useful or not.", EW),
        ("What limits robots from finding survivors under rubble?",
         "Cover mobility in debris, sensing through rubble, communications, and operator training.", PU),
    ],
    "supporting-overstretched-elder-care-workers-with-care-robots": [
        ("Which care robots reduce workload for caregivers without reducing quality of care?",
         "Find studies on lifting aids, monitoring, and social robots in elder care and staff outcomes.", PU),
        ("How do older adults and care workers feel about robots in care?",
         "Summarize acceptance, dignity, and privacy concerns from users and staff.", PU),
    ],
    # --------------------------------------------------------- Water & Sanitation
    "finding-and-fixing-hidden-leaks-in-urban-water-networks": [
        ("How much treated water do cities lose to leaks, and how much is found in time?",
         "Gather non-revenue water figures and evidence on leak detection programs.", PU),
        ("Which acoustic, satellite, or AI leak detection methods work best?",
         "Compare detection methods on accuracy, cost, and suitability for different pipe networks.", EW),
    ],
    "destroying-pfas-forever-chemicals-in-water-and-waste": [
        ("Which PFAS destruction methods actually break down the chemicals, and at what cost?",
         "Compare supercritical water oxidation, electrochemical, plasma, and thermal methods on destruction efficiency and byproducts.", EW),
        ("What do new PFAS drinking-water limits require of utilities?",
         "Summarize regulatory limits and the treatment and cost burden on water systems.", PU),
    ],
    "removing-arsenic-from-drinking-water-with-low-cost-rural-treatment": [
        ("Which low-cost arsenic removal methods keep working in rural communities?",
         "Compare filters, adsorption, and safe well switching on performance, maintenance, and sustained use.", EW),
        ("How many people still drink arsenic-contaminated water, and where?",
         "Summarize exposure estimates by country and gaps in testing coverage.", PU),
    ],
    "recycling-treated-wastewater-into-safe-drinking-water": [
        ("How do communities come to accept direct potable reuse?",
         "Look at public trust and communication in places that adopted or rejected water reuse.", PU),
        ("What does potable reuse cost compared with other new water supplies?",
         "Compare costs and energy use with desalination and imported water.", PU),
    ],
    "giving-rain-fed-smallholder-farmers-affordable-irrigation": [
        ("Which affordable irrigation options raise smallholder incomes most?",
         "Compare treadle, solar, and drip irrigation on cost, yield gains, and payback.", EW),
        ("What stops smallholders from adopting irrigation they could afford?",
         "Look at financing, water access, maintenance, and market access for irrigated crops.", PU),
    ],
    "automating-recycling-sorting-at-material-recovery-facilities-with-ai-vision-robots": [
        ("Which contaminants and film plastics still defeat AI sorting robots in MRFs?",
         "Compare purity, throughput, and retrofit cost across commercial robotic sorting lines.", PU),
        ("Which MRF operators or robot makers are missing from our map?",
         "Name facilities and vendors already running AI vision sorting, with a source.", EW),
    ],
    "clearing-landmines-and-unexploded-ordnance-faster-with-autonomous-demining-robots": [
        ("What still blocks autonomous demining robots from certified clearance?",
         "Cover false alarms from metal fragments, vegetation, and the human sign-off rules that keep robots from finishing the job.", PU),
        ("Which demining programs or robot teams are missing from our map?",
         "List fielded unmanned clearance systems and the countries using them, with sources.", EW),
    ],
    "decarbonizing-ocean-shipping-with-green-methanol-ammonia-and-wind-propulsion": [
        ("Where will ships actually bunker green methanol or ammonia at scale?",
         "Map fuel supply, port readiness, and the cost gap versus conventional bunker fuel.", PU),
        ("Which shipping lines or fuel projects are missing from our map?",
         "Name operators already trialing alternative marine fuels or wind assistance, with sources.", EW),
    ],
    "scaling-sustainable-aviation-fuel-beyond-waste-oils-with-e-fuels-and-atj": [
        ("What keeps e-fuels and alcohol-to-jet from beating waste-oil SAF on cost?",
         "Compare feedstock limits, offtake contracts, and production cost for pathways beyond HEFA.", PU),
        ("Which SAF producers or airline offtake deals are missing from our map?",
         "List projects scaling non-HEFA sustainable aviation fuel, with sources.", EW),
    ],
    "restoring-heat-resilient-coral-reefs-at-scale-to-protect-coastal-communities": [
        ("Can heat-resilient coral restoration survive the next marine heatwave?",
         "Summarize survival after bleaching and the cost of scaling nursery-grown corals.", PU),
        ("Which reef restoration programs are missing from our map?",
         "Name groups breeding heat-tolerant corals or planting them on reefs, with sources.", EW),
    ],
    "stopping-illegal-unreported-and-unregulated-fishing-with-satellite-tracking-and-ai": [
        ("Where does satellite and AI detection still fail to stop illegal fishing?",
         "Cover high-seas transshipment, dark vessels, and the enforcement gap after a detection.", PU),
        ("Which vessel-tracking or fisheries enforcement programs are missing from our map?",
         "List satellite, AIS, and patrol efforts that publish results, with sources.", EW),
    ],
    "preventing-maternal-deaths-from-postpartum-hemorrhage-with-heat-stable-drugs": [
        ("What still stops heat-stable PPH drugs and drapes from reaching births?",
         "Cover cold-chain limits for oxytocin, supply, and training gaps in low-resource facilities.", PU),
        ("Which maternal-health programs scaling PPH tools are missing from our map?",
         "Name trials, ministries, or suppliers already using heat-stable uterotonics or calibrated drapes.", EW),
    ],
    "eliminating-malaria-with-next-generation-vaccines-and-vector-control": [
        ("What still limits malaria vaccines and vector control in high-burden regions?",
         "Cover insecticide resistance, funding gaps, and how well current vaccines hold up in the field.", PU),
        ("Which malaria vaccine or vector-control programs are missing from our map?",
         "List next-generation vaccines, gene-drive research, and national campaigns, with sources.", EW),
    ],
    "lowering-the-energy-and-brine-footprint-of-seawater-desalination": [
        ("Which brine and energy options actually cut desalination's footprint?",
         "Compare zero-liquid-discharge costs with ocean outfall impacts and renewable-powered plants.", PU),
        ("Which desalination projects or brine-treatment efforts are missing from our map?",
         "Name plants or pilots reporting energy use and brine handling, with sources.", EW),
    ],
    "screening-young-children-early-for-dyslexia-and-reading-difficulties-at-scale": [
        ("Which school screening tools actually lead to classroom reading support?",
         "Compare the many dyslexia screens in use and whether a positive screen changes instruction.", PU),
        ("Which national or school-system screening programs are missing from our map?",
         "List places that already screen early for reading difficulties, with sources.", EW),
    ],
    "electrifying-industrial-process-heat-with-thermal-batteries-and-high-temperature-heat-pumps": [
        ("What still keeps factories on fossil boilers instead of electrified heat?",
         "Cover temperature limits, uptime, electricity prices, and retrofit cost for thermal batteries and heat pumps.", PU),
        ("Which industrial heat projects are missing from our map?",
         "Name commercial thermal-battery or high-temperature heat-pump deployments, with sources.", EW),
    ],
    "preventing-deaths-and-disability-from-snakebite-envenoming-with-recombinant-and-ai-designed-antivenoms": [
        ("What still blocks recombinant or AI-designed antivenoms from reaching patients?",
         "Cover clinical evidence, manufacturing, cold chain, and access in high-burden regions.", PU),
        ("Which antivenom research groups or access programs are missing from our map?",
         "List recombinant, monoclonal, or improved antivenom efforts, with sources.", EW),
    ],
    "replacing-lead-drinking-water-pipes-faster-with-predictive-mapping-and-lower-cost-removal": [
        ("What still slows full replacement of lead drinking-water pipes?",
         "Cover mapping unknown service lines, homeowner cost share, and excavation expense.", PU),
        ("Which cities or mapping programs replacing lead pipes are missing from our map?",
         "Name utilities using predictive inventories or lower-cost replacement methods, with sources.", EW),
    ],
    "cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits": [
        ("Why do road-safety audit recommendations so often go unimplemented?",
         "Cover funding, lead-agency capacity, and whether audits reach domestically funded roads.", PU),
        ("Which road-safety audit or International Road Assessment Programme (iRAP) programs are missing from our map?",
         "List audits that led to implemented fixes, with sources.", EW),
    ],
    "replacing-pfas-forever-chemicals-in-textiles-coatings-and-food-packaging-with-fluorine-free-materials": [
        ("Which uses of PFAS still lack a fluorine-free replacement that performs?",
         "Compare textiles, coatings, and food packaging on performance, cost, and regulation.", PU),
        ("Which fluorine-free material programs are missing from our map?",
         "Name companies or research projects replacing PFAS in products, with sources.", EW),
    ],
    "replacing-wild-caught-fishmeal-in-aquaculture-with-insect-algal-and-microbial-feed-proteins": [
        ("What still keeps aquaculture dependent on wild-caught fishmeal?",
         "Compare insect, algal, and microbial proteins on cost, nutrition, and scale.", PU),
        ("Which alternative aquafeed producers are missing from our map?",
         "List commercial insect, algae, or microbial feed ingredients, with sources.", EW),
    ],
    "expanding-access-to-sickle-cell-screening-pediatric-hydroxyurea-and-curative-therapies": [
        ("What still blocks newborn screening and pediatric hydroxyurea for sickle cell disease?",
         "Cover diagnosis gaps, dose flexibility for young children, and access to curative therapies.", PU),
        ("Which sickle-cell screening or treatment programs are missing from our map?",
         "Name national newborn screening, hydroxyurea access, or gene-therapy efforts, with sources.", EW),
    ],
    "phasing-down-super-polluting-hfc-refrigerants-with-low-gwp-and-efficient-cooling": [
        ("What still slows the switch from HFC refrigerants to low-GWP cooling?",
         "Cover equipment cost, technician training, efficiency, and Kigali Amendment timelines.", PU),
        ("Which HFC phase-down or natural-refrigerant programs are missing from our map?",
         "List policies or deployments already cutting high-GWP refrigerants, with sources.", EW),
    ],
    "scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste": [
        ("What keeps chemical textile recycling stuck between pilot and commercial scale?",
         "Cover feedstock collection, fiber quality, offtake, and plant financing.", PU),
        ("Which textile-to-textile recyclers are missing from our map?",
         "Name commercial or restarting fiber-recycling plants, with sources.", EW),
    ],
    "securing-biological-ai-design-tools-against-pathogen-misuse": [
        ("Which biosecurity checks can keep pace with AI biological design tools?",
         "Cover screening evasion, evaluation of hazardous capabilities, and training- or inference-time safeguards.", PU),
        ("Which AI-biology evaluation or governance efforts are missing from our map?",
         "List labs, standards, or policy work on securing biological design tools, with sources.", EW),
    ],
    "controlling-toxic-freshwater-harmful-algal-blooms-and-nutrient-runoff": [
        ("Which bloom controls work beyond a single season?",
         "Compare in-lake treatments with nutrient-runoff reduction on effectiveness and recurrence.", PU),
        ("Which lake restoration or nutrient-runoff programs are missing from our map?",
         "Name drinking-water systems tackling toxic freshwater blooms, with sources.", EW),
    ],
    "reducing-preterm-newborn-deaths-with-immediate-kangaroo-mother-care": [
        ("What still blocks immediate kangaroo mother care from becoming routine after preterm birth?",
         "Cover staff shortages, parental knowledge, and newborn-unit practices reported in low- and middle-income studies.", PU),
        ("Which immediate kangaroo mother care programs are missing from our map?",
         "Name hospitals or studies integrating immediate kangaroo mother care, with sources.", EW),
    ],
    "replacing-polluting-cooking-fuels-with-affordable-clean-cooking": [
        ("Why do many households counted as having clean cooking still use traditional biomass?",
         "Look at fuel stacking, affordability, and the gap between access counts and daily use.", PU),
        ("Which clean cooking programs or stove providers are missing from our map?",
         "Name delivery models already expanding cleaner cooking, with sources.", EW),
    ],
    "recovering-rare-earth-elements-from-used-permanent-magnets": [
        ("What keeps end-of-life permanent magnet recycling below useful collection rates?",
         "Cover collection, magnet design, and why recycling still prioritizes other metals.", PU),
        ("Which rare earth magnet recyclers or recovery processes are missing from our map?",
         "Name plants or pilots recovering rare earths from used magnets, with sources.", EW),
    ],
    "connecting-school-vision-screening-to-eyeglasses-for-children": [
        ("Why do many children referred after school vision screening never get eyeglasses?",
         "Compare referral compliance with programs that provide on-site follow-up care.", PU),
        ("Which school vision screening and eyeglass programs are missing from our map?",
         "Name screening models that connect children to prescriptions and follow-up, with sources.", EW),
    ],
    "restoring-degraded-mangrove-forests-for-coastal-protection": [
        ("Why do mangrove plantings fail on mudflats, seagrass meadows, and other unsuitable sites?",
         "Cover site selection, restoring water flows, and assessing natural recovery before planting.", PU),
        ("Which mangrove restoration projects are missing from our map?",
         "Name community restoration efforts that combine hydrology repair and planting, with sources.", EW),
    ],
    "eliminating-cervical-cancer-through-hpv-vaccination-and-screening": [
        ("What still keeps cervical screening coverage low in high-burden regions?",
         "Cover trained staff, screening services, travel distance, and follow-up after abnormal results.", PU),
        ("Which human papillomavirus (HPV) vaccination or cervical screening programs are missing from our map?",
         "Name country programs expanding vaccination, screening, or treatment of early cell changes that can become cancer, with sources.", EW),
    ],
    "bringing-affordable-electricity-to-people-without-power": [
        ("Why can households without electricity not afford even basic service?",
         "Look at connection costs, tariffs, and the gap between being connected and being able to pay.", PU),
        ("Which electricity-access programs are missing from our map?",
         "Name grid, mini-grid, or off-grid efforts connecting people who lack power, with sources.", EW),
    ],
    "reaching-children-with-severe-wasting-with-therapeutic-food": [
        ("What still prevents children with severe wasting from receiving timely treatment?",
         "Cover awareness, time and cost barriers, and the share of children reached with ready-to-use therapeutic food.", PU),
        ("Which wasting treatment or RUTF programs are missing from our map?",
         "Name supply, screening, or community treatment efforts, with sources.", EW),
    ],
    "giving-every-child-quality-pre-primary-education": [
        ("What keeps pre-primary enrolment stalled despite the returns to early education?",
         "Cover financing gaps, trained educators, and access for children entering primary school.", PU),
        ("Which pre-primary programs or financing efforts are missing from our map?",
         "Name systems expanding at least one year of quality pre-primary education, with sources.", EW),
    ],
    "rewetting-drained-peatlands-to-cut-emissions-and-prevent-fires": [
        ("What still makes tropical peatland rewetting uneven in its effects on fire and emissions?",
         "Cover canal blocking, governance, and funding that does not match ecological priorities.", PU),
        ("Which peatland restoration projects are missing from our map?",
         "Name rewetting or canal-blocking efforts, with sources.", EW),
    ],
    "preventing-drowning-deaths-through-childcare-barriers-and-swimming-skills": [
        ("Why do many countries still lack national programmes for supervised childcare and swimming lessons?",
         "Use WHO drowning-prevention implementation figures and the proven measures that remain uncommon.", PU),
        ("Which drowning-prevention programs are missing from our map?",
         "Name childcare, barrier, or swim-skill efforts, with sources.", EW),
    ],
    "diagnosing-and-curing-hepatitis-c-with-direct-acting-antivirals": [
        ("What still keeps people diagnosed with hepatitis C from starting curative treatment?",
         "Cover stigma, limited infrastructure, weak referral systems, and simplified primary-care treatment.", PU),
        ("Which hepatitis C testing or treatment programs are missing from our map?",
         "Name elimination or outreach efforts, with sources.", EW),
    ],
    "halting-deforestation-by-protecting-standing-forests": [
        ("What still leaves forest protection short of the finance needed to keep standing forests intact?",
         "Cover protected areas, agricultural conversion, and gaps in forest-conservation funding.", PU),
        ("Which forest protection or anti-deforestation programs are missing from our map?",
         "Name protected-area or REDD-style efforts, with sources.", EW),
    ],
}

from .seed_accepted_catalog_batch_007 import NEW_PROBLEMS as _BATCH_007_PROBLEMS
from .seed_accepted_catalog_obesity_glp1 import NEW_PROBLEMS as _OBESITY_GLP1_PROBLEMS
from .seed_accepted_catalog_cancer_vaccines import NEW_PROBLEMS as _CANCER_VACCINES_PROBLEMS

for _problem in (
    list(_BATCH_007_PROBLEMS)
    + list(_OBESITY_GLP1_PROBLEMS)
    + list(_CANCER_VACCINES_PROBLEMS)
):
    OPEN_CALL_PROMPTS[_problem["slug"]] = [
        (item["question"], "", PU) for item in _problem.get("open_questions") or []
    ]


def fallback_prompts(title: str, domain: str) -> list[tuple[str, str, str]]:
    """Specific-enough prompts for problems added after this list was written."""
    topic = (title or "this problem").strip().rstrip(".")
    field = (domain or "this field").strip()
    return [
        ("What is the main bottleneck holding back progress on " + topic + "?",
         "Name the technical, economic, regulatory, or adoption constraint that matters most in " + field + ", with evidence.", PU),
        ("Which labs, startups, or programs working on " + topic + " are missing from our map?",
         "Point to existing work not yet in our research notes, with a source link and what it does or does not solve.", EW),
    ]
