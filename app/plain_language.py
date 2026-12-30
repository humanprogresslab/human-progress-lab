"""Plain-language rewrite rules for catalog copy.

The rewrite pass spells out acronyms on first use on a page and replaces
unexplained technical terms with what they actually do. Numbers, claims, and
source URLs stay unchanged. License strings in photo credits stay as-is.
"""
from __future__ import annotations

import re

# Longest phrases first. Replacements keep claims and numbers intact.
PHRASE_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    (
        "help from other customers' bills",
        "slightly higher charges for other customers so poorer households can afford a basic supply",
    ),
    (
        "help from other customers’ bills",
        "slightly higher charges for other customers so poorer households can afford a basic supply",
    ),
    (
        "a 2024 peer-reviewed geriatric-care review",
        "a 2024 peer-reviewed review of care for older people",
    ),
    (
        "a 2024 PMC geriatric-care review",
        "a 2024 peer-reviewed review of care for older people",
    ),
    ("geriatric-care review", "review of care for older people"),
    ("geriatric-care", "care for older people"),
    (
        "Look at connection costs, tariffs, and the gap between being connected and being able to pay.",
        "Look at connection costs, electricity prices, and the gap between being connected and being able to pay.",
    ),
    (
        "utilities lack standardized microgrid interconnection tariffs or compensation for outage-resilience value",
        "utilities lack standard prices for connecting a local power island to the main grid, or payment for the value of keeping power on during outages",
    ),
    (
        "Missing utility microgrid tariffs, slow interconnection approvals, and unvalued resilience benefits block community projects.",
        "Missing utility prices for connecting local power islands, slow approval to hook up to the main grid, and unpaid benefits of keeping power on block community projects.",
    ),
    (
        "breeding coral, and the algae that live inside coral, so they can better handle heat",
        "breeding coral that can better handle heat, and evolving heat-tolerant algae in the lab and introducing them into corals",
    ),
    (
        "A January 2026 review of seven studies of women's experiences in sub-Saharan Africa",
        "A January 2026 review of seven studies of women's and health workers' experiences in sub-Saharan Africa",
    ),
    (
        "A January 2026 review of seven studies of women’s experiences in sub-Saharan Africa",
        "A January 2026 review of seven studies of women’s and health workers’ experiences in sub-Saharan Africa",
    ),
    (
        "use artificial intelligence, cameras, and sensors to rate how safe roads are",
        "use artificial intelligence (AI), cameras, and sensors to rate how safe roads are",
    ),
    (
        "ocean heatwaves are bleaching reefs worldwide faster than natural recovery",
        "ocean heatwaves are bleaching reefs worldwide — heat-stressed coral turns white after losing the algae that feed it — faster than natural recovery",
    ),
    (
        "most projects omit heat resilience.",
        "most projects omit the ability to survive hotter water.",
    ),
    (
        "most projects omit heat resilience",
        "most projects omit the ability to survive hotter water",
    ),
    ("heat-resilient coral reefs", "coral reefs that can survive hotter water"),
    ("heat-resilient coral", "coral that can survive hotter water"),
    ("heat-resilient", "able to survive hotter water"),
    ("heat resilience", "the ability to survive hotter water"),
    ("structured pedagogy", "a structured teaching method with lesson plans and teacher guides"),
    ("scaling them with fidelity", "scaling them without watering them down"),
    ("Scaling with fidelity", "Scaling without watering the program down"),
    ("better stewardship", "more careful use of antibiotics"),
    ("antimicrobial stewardship", "careful use of antibiotics"),
    ("Antimicrobial Stewardship", "Careful antibiotic use"),
    ("rapid diagnostics", "fast tests"),
    ("point-of-care diagnostics", "tests done at the clinic"),
    ("point-of-care tests", "tests done at the clinic"),
    ("point-of-care clinics", "clinics"),
    ("point-of-care", "at the clinic"),
    ("bacterial-vs-viral biomarker tests", "tests that tell bacterial infections from viral ones"),
    ("culture-free bloodstream platforms", "blood-infection tests that skip growing bacteria in a lab dish"),
    ("in vitro diagnostics", "lab tests"),
    ("multiplex platforms", "tests that look for many infections at once"),
    ("intermediate (level II) labs", "mid-level hospital labs"),
    ("pull incentives", "rewards paid when a useful product reaches patients"),
    ("'pull' incentives", "rewards paid when a useful product reaches patients"),
    ("push funding", "up-front research funding"),
    ("clinical or preclinical candidates", "candidates in human trials or still being tested before human trials"),
    ("preclinical candidates", "candidates tested before human trials"),
    ("preclinical", "before human trials"),
    ("round-trip efficiency", "how much stored energy comes back out"),
    ("round-trip cost", "cost of storing and returning energy"),
    ("cap-and-floor", "price floor and ceiling"),
    ("first-of-a-kind", "first commercial"),
    ("unbankable", "too risky for lenders"),
    ("merchant power markets", "electricity markets that pay only for power sold on the day"),
    ("short-duration arbitrage", "buying cheap power and selling it a few hours later"),
    ("clean, firm electricity", "clean electricity available whenever it is needed"),
    ("clean, firm power", "clean power available whenever it is needed"),
    ("firm clean power", "clean power available whenever it is needed"),
    ("firm power", "power available whenever it is needed"),
    ("firm electricity", "electricity available whenever it is needed"),
    ("firm, low-carbon electricity", "low-carbon electricity available whenever it is needed"),
    ("firm low-carbon electricity", "low-carbon electricity available whenever it is needed"),
    ("safely managed drinking water", "drinking water that is on the premises, available when needed, and free from contamination"),
    ("safely managed sanitation", "toilets that safely contain and treat waste"),
    ("fecal waste", "human waste"),
    ("faecal sludge", "toilet waste"),
    ("faecal", "fecal"),
    ("non-functional", "broken"),
    ("measurement, reporting, and verification", "checking, reporting, and independently confirming results"),
    ("enhanced weathering", "spreading crushed rock that locks carbon dioxide into minerals"),
    ("direct air capture", "machines that pull carbon dioxide out of outdoor air"),
    ("Direct air capture", "Machines that pull carbon dioxide out of outdoor air"),
    ("offtake deals", "advance purchase deals"),
    ("offtake", "advance purchase"),
    ("pathogen genomic surveillance", "tracking outbreak germs by reading their genetic material"),
    ("genomic surveillance", "tracking outbreak germs by reading their genetic material"),
    ("wastewater surveillance", "testing sewage for signs of infection in a community"),
    ("Wastewater surveillance", "Testing sewage for signs of infection in a community"),
    ("metagenomic sequencing", "reading all the genetic material in a sample to see which germs are present"),
    ("syndromic data", "counts of people with fever, cough, and other symptoms"),
    ("pathogen-agnostic", "able to detect unknown infections, not only suspected ones"),
    ("bioinformatics", "computer analysis of genetic data"),
    ("surge manufacturing", "rapidly scaled-up production"),
    ("primary endpoint", "main result the trial was designed to measure"),
    ("late-stage diagnoses", "cancers found at a late stage"),
    ("false positives", "false alarms"),
    ("false-positive", "false-alarm"),
    ("stage shift", "finding cancer earlier"),
    ("generative design", "computer design of new molecules"),
    ("structure prediction", "predicting the shape of a protein"),
    ("hit generation", "finding promising starter molecules"),
    ("clinical attrition", "drugs failing in human trials"),
    ("idiopathic pulmonary fibrosis", "a scarring lung disease with no known cause"),
    ("Diabetic retinopathy", "Damage to the eye from diabetes"),
    ("diabetic retinopathy", "eye damage from diabetes"),
    ("autonomous AI cameras", "cameras that use artificial intelligence to grade eye photos without a specialist"),
    ("ungradable image", "photo too unclear to grade"),
    ("ungradable fundus image", "eye photo too unclear to grade"),
    ("fundus image", "photo of the back of the eye"),
    ("camera capex", "camera purchase cost"),
    ("clinic workflow friction", "disruption to clinic routines"),
    ("workflow friction", "disruption to clinic routines"),
    ("Computer-aided detection", "Software that reads medical images"),
    ("computer-aided detection", "software that reads medical images"),
    ("threshold calibration", "setting the cutoff for a positive result"),
    ("sputum", "mucus coughed up from the lungs"),
    ("molecular testing", "lab tests that detect a germ's genetic material"),
    ("molecular tests", "lab tests that detect a germ's genetic material"),
    ("near-point-of-care", "usable close to the patient"),
    ("specialist sonographers", "ultrasound specialists"),
    ("scan acquisition", "taking the scan"),
    ("emergency obstetric referral", "sending a pregnant woman onward for emergency birth care"),
    ("electronic health records", "digital patient charts"),
    ("external validations", "tests of the tool in hospitals that did not build it"),
    ("alert burden", "too many alarms for staff"),
    ("alert fatigue", "staff ignoring alarms because there are too many"),
    ("external generalization", "working as well in other hospitals"),
    ("clinical actionability", "whether staff can act on the alert"),
    ("precision fermentation", "using microbes in tanks to make specific proteins"),
    ("Precision fermentation", "Using microbes in tanks to make specific proteins"),
    ("beta-lactoglobulin", "a main whey protein"),
    ("bioreactor capacity", "factory tank capacity"),
    ("fermentation capex", "factory construction cost"),
    ("downstream purification", "separating and cleaning the finished protein"),
    ("above conventional price parity", "above the conventional price"),
    ("price parity", "the same price"),
    ("fishmeal parity", "price parity with dried ground fish used as animal feed"),
    ("genome editing", "making targeted changes to DNA"),
    ("Genome editing", "Making targeted changes to DNA"),
    ("genome-edited", "DNA-edited"),
    ("rabi season", "winter growing season"),
    ("smallholder farmers", "small-scale farmers"),
    ("smallholder families", "small-scale farm families"),
    ("smallholders", "small-scale farmers"),
    ("Smallholder farmers", "Small-scale farmers"),
    ("Smallholder", "Small-scale"),
    ("smallholder access", "access for small-scale farmers"),
    ("smallholder", "small-scale"),
    ("agronomists", "crop advisers"),
    ("post-harvest losses", "food that spoils after harvest"),
    ("post-harvest", "after harvest"),
    ("pay-as-you-go", "pay-as-you-use"),
    ("rain-fed", "rainfall-dependent"),
    ("net-energy fusion", "fusion that produces more energy than it consumes"),
    ("net fusion energy", "more fusion energy out than energy put in"),
    ("tokamaks", "doughnut-shaped fusion machines"),
    ("tokamak", "doughnut-shaped fusion machine"),
    ("high-temperature superconducting magnets", "very strong magnets cooled to extreme cold"),
    ("perovskite-silicon tandem cells", "solar cells that stack a perovskite layer on silicon to catch more sunlight"),
    ("Perovskite-on-silicon tandem cells", "Solar cells that stack a perovskite layer on silicon to catch more sunlight"),
    ("a perovskite layer", "a thin crystal layer called perovskite"),
    ("perovskite layer", "thin crystal layer called perovskite"),
    ("sodium-ion batteries", "batteries that use sodium instead of lithium"),
    ("Sodium-ion batteries", "Batteries that use sodium instead of lithium"),
    ("enhanced geothermal systems", "geothermal systems that engineer underground heat reservoirs where natural ones are missing"),
    ("Enhanced geothermal systems", "Geothermal systems that engineer underground heat reservoirs where natural ones are missing"),
    ("molten-salt", "molten salt"),
    ("small modular designs", "smaller factory-built reactor designs"),
    ("electrolysis", "splitting water with electricity"),
    ("carbon capture", "trapping carbon dioxide before it reaches the air"),
    ("decarbonize industry", "cut industry's carbon emissions"),
    ("decarbonize", "cut carbon emissions from"),
    ("Decarbonizing", "Cutting carbon emissions from"),
    ("decarbonizing", "cutting carbon emissions from"),
    ("decarbonization", "cutting carbon emissions"),
    ("acoustic analytics", "listening for leak sounds"),
    ("In-pipe sensors", "Sensors inside pipes"),
    (
        "Destruction technologies such as supercritical water oxidation break PFAS down",
        "Destruction methods such as extremely hot, high-pressure water can break PFAS down",
    ),
    ("supercritical water oxidation", "extremely hot, high-pressure water treatment"),
    ("biosolids", "treated sewage sludge"),
    ("hypersaline brine", "very salty leftover water"),
    ("imaging spectrometers", "cameras that read chemical fingerprints of gases"),
    ("super-emitters", "sites releasing very large amounts"),
    ("super-emitter", "site releasing a very large amount"),
    ("feed additives", "ingredients mixed into feed"),
    ("clinker substitutes", "replacements for the baked ingredient in cement"),
    ("calcined clay", "clay heated to make a cement ingredient"),
    ("Electrochemical", "Electricity-driven chemical"),
    ("electrochemical", "electricity-driven chemical"),
    ("downcycled", "turned into lower-quality products"),
    ("food-grade recycling", "recycling clean enough for food packaging"),
    ("engineered enzymes", "lab-designed proteins that speed up chemical breakdown"),
    ("Engineered enzymes", "Lab-designed proteins that speed up chemical breakdown"),
    ("enzymatic recycling", "recycling that uses enzymes to break plastic into reusable building blocks"),
    ("end-of-life batteries", "used batteries"),
    ("self-driving labs", "labs where robots run experiments"),
    ("Deep learning", "A form of artificial intelligence that learns patterns from large datasets"),
    ("deep learning", "a form of artificial intelligence that learns patterns from large datasets"),
    ("direct reduction", "pulling oxygen out of iron ore"),
    ("green hydrogen", "hydrogen made with clean electricity"),
    ("green steel", "steel made with little or no coal"),
    ("Renewable ammonia", "Ammonia made with clean energy"),
    ("renewable ammonia", "ammonia made with clean energy"),
    ("laser-weeding", "laser weeding"),
    ("computer-vision", "camera-based"),
    ("exoskeletons", "wearable powered frames that help a person stand and walk"),
    ("exoskeleton", "wearable powered frame that helps a person stand and walk"),
    ("generative AI tutors", "AI tutors that write and adapt explanations"),
    ("Generative AI", "AI that writes text and other content"),
    ("generative AI", "AI that writes text and other content"),
    ("low-resource languages", "languages with little digital text or speech data"),
    ("Open multilingual models", "Open speech models covering many languages"),
    ("interconnection queues", "waiting lists to connect new power plants to the grid"),
    ("reconductoring", "replacing power lines with higher-capacity wire"),
    ("grid-enhancing technologies", "devices that let existing power lines carry more electricity"),
    ("microgrids", "local power systems that can run apart from the main grid"),
    ("microgrid", "local power system that can run apart from the main grid"),
    ("district heating", "piped heat shared across a neighborhood"),
    ("building retrofits", "upgrades to existing buildings"),
    ("retrofitting", "upgrading"),
    ("retrofits", "upgrades"),
    ("retrofit", "upgrade"),
    ("factory-built modular housing", "factory-built housing"),
    ("modular housing", "factory-built housing"),
    ("Satellite broadband", "Internet delivered by satellite"),
    ("nucleic-acid tests", "tests that look for a germ's genetic material"),
    ("broad-spectrum antivirals", "antiviral drugs that work against many viruses"),
    ("viral families", "related groups of viruses"),
    ("far-UVC lights", "far-ultraviolet lamps"),
    ("Far-UVC lights", "Far-ultraviolet lamps"),
    ("Far-UVC light", "A type of ultraviolet light called far-UVC"),
    ("far-UVC light", "a type of ultraviolet light called far-UVC"),
    ("Far-UVC", "far-ultraviolet light"),
    ("inactivates airborne microbes", "stops airborne germs from infecting people"),
    ("inactivates airborne pathogens", "stops airborne germs from infecting people"),
    ("cold-chain storage", "refrigerated storage and transport"),
    ("cold-chain refrigeration", "refrigerated storage"),
    ("cold-chain dependence", "dependence on refrigeration"),
    ("cold-chain", "refrigerated storage and transport"),
    ("Cold-chain", "Refrigerated storage and transport"),
    ("cold chain", "refrigerated storage and transport"),
    ("Cold chain", "Refrigerated storage and transport"),
    ("far-UVCs", "far-ultraviolet lamps"),
    ("four a type of ultraviolet light called far-UVCs", "four far-ultraviolet lamps"),
    ("Off-grid", "Stand-alone"),
    ("off-grid", "stand-alone"),
    ("pre-primary enrolment", "preschool enrolment"),
    ("pre-primary", "preschool"),
    ("pull incentives", "rewards paid when a useful product reaches patients"),
    ("pull incentive", "reward paid when a useful product reaches patients"),
    ("needle-free high-density microarray patches", "high-density microarray patches that deliver vaccine without a needle"),
    ("needle-free", "given without a needle"),
    ("mucosal vaccines", "vaccines given through the nose or mouth"),
    ("material recovery facilities", "recycling sorting plants"),
    ("material recovery facility", "recycling sorting plant"),
    ("recycled feedstock", "sorted recycled material used as factory input"),
    ("unexploded ordnance", "unexploded bombs and shells"),
    ("explosive remnants of war", "leftover bombs and shells"),
    ("bunker fuels", "heavy ship fuels"),
    ("dual-fuel", "able to burn two kinds of fuel"),
    ("wind-assisted propulsion", "sails or similar devices that help push a ship"),
    ("drop-in low-carbon jet fuel", "low-carbon jet fuel that planes can use without engine changes"),
    ("sustainable aviation fuel", "lower-carbon jet fuel"),
    ("alcohol-to-jet", "making jet fuel from alcohol"),
    ("e-fuels", "synthetic fuels made with clean electricity"),
    ("e-fuel", "synthetic fuel made with clean electricity"),
    ("storm surges", "storm-driven coastal floods"),
    ("marine heatwaves", "periods of unusually hot ocean water"),
    ("outplanting", "planting nursery coral onto reefs"),
    ("Illegal, unreported, and unregulated", "Illegal, unreported, and unregulated"),
    ("public transponders", "public tracking beacons"),
    ("Postpartum hemorrhage", "Severe bleeding after childbirth"),
    ("postpartum hemorrhage", "severe bleeding after childbirth"),
    ("calibrated drapes", "collection sheets marked to measure blood loss"),
    ("vector control", "mosquito control"),
    ("transmission interruption", "stopping the disease from spreading"),
    ("endemic regions", "regions where the disease is constantly present"),
    ("seawater desalination", "turning seawater into drinking water"),
    ("energy-intensive", "using a lot of energy"),
    ("refractive error", "focusing problems such as nearsightedness"),
    ("factory process heat", "factory heat"),
    ("process heat", "heat used in factories"),
    ("process steam", "steam used in factories"),
    ("thermal battery system", "system that stores electricity as heat"),
    ("thermal batteries", "systems that store electricity as heat"),
    ("thermal battery", "system that stores electricity as heat"),
    ("snakebite envenoming", "poisoning from a venomous snakebite"),
    ("recombinant", "made with engineered cells rather than collected from animals"),
    ("antivenoms", "medicines that counteract snake venom"),
    ("antivenom", "medicine that counteracts snake venom"),
    ("lead service line identification", "finding lead pipes that connect homes to water mains"),
    ("lead service lines", "lead pipes connecting homes to water mains"),
    ("lead service line", "lead pipe connecting a home to the water main"),
    ("neurotoxic lead", "lead that can damage the brain and nerves"),
    ("neurotoxic", "able to damage the brain and nerves"),
    ("drop-in bio-based", "plant-based replacements that work in existing products"),
    ("barrier chemistries", "coatings that block grease, water, or stains"),
    ("fishmeal", "dried ground fish used as animal feed"),
    ("forage fish", "small wild fish caught to feed farmed fish"),
    ("single-cell microbial", "microbe-based"),
    ("pediatric hydroxyurea", "the daily medicine hydroxyurea for children"),
    ("curative therapies", "treatments that can cure the disease"),
    (
        "have global warming potentials thousands of times higher than CO₂",
        "trap thousands of times more heat than carbon dioxide (CO₂)",
    ),
    ("global warming potentials", "heat-trapping strength compared with carbon dioxide"),
    ("low-GWP refrigerants", "refrigerants that trap much less heat"),
    ("high-GWP refrigerants", "refrigerants that trap a lot of heat"),
    ("ultra-low-GWP", "very low heat-trapping"),
    ("passive cooling", "cooling that uses shade, airflow, and building design instead of machines"),
    ("Under business as usual", "If current trends continue"),
    ("under business as usual", "if current trends continue"),
    ("business as usual", "current trends continue"),
    ("business-as-usual", "current-trend"),
    ("virgin fiber", "newly made fiber"),
    ("bankable commercial", "financeable commercial"),
    ("Protein language models", "AI models trained on protein sequences"),
    ("dual-use risks", "risks that a beneficial tool could also be misused"),
    ("protein homologs", "look-alike proteins"),
    ("viral fitness", "how well a virus spreads and copies itself"),
    ("biosecurity screening", "safety checks meant to stop dangerous biology"),
    ("harmful algal blooms", "outbreaks of toxic algae"),
    ("cyanobacterial", "blue-green algae"),
    ("nutrient runoff", "fertilizer and waste washing into water"),
    ("in situ treatments", "treatments applied in the lake itself"),
    ("kangaroo mother care", "holding a small newborn skin-to-skin on a caregiver's chest"),
    ("Kangaroo mother care", "Holding a small newborn skin-to-skin on a caregiver's chest"),
    ("ready-to-use therapeutic food", "ready-to-eat peanut paste medicine for severe malnutrition"),
    ("severe acute malnutrition", "life-threatening thinness from lack of food"),
    ("severe wasting", "life-threatening thinness from lack of food"),
    ("children with wasting", "children with life-threatening thinness"),
    ("Children with wasting", "Children with life-threatening thinness"),
    ("pre-primary education", "preschool"),
    ("Global Peatlands Initiative", "Global Peatlands Initiative, which works on wetlands with deep layers of partially decayed plants"),
    ("Peatlands", "Wetlands with deep layers of partially decayed plants"),
    ("peatlands", "wetlands with deep layers of partially decayed plants"),
    ("rewetting", "restoring water to"),
    ("Rewetting", "Restoring water to"),
    ("direct-acting antiviral", "medicines that attack the virus itself"),
    ("Direct-acting antiviral", "Medicines that attack the virus itself"),
    ("cirrhosis", "severe liver scarring"),
    ("agricultural conversion", "clearing forests for farms"),
    ("biodiversity", "the variety of living things"),
    ("capex", "up-front equipment cost"),
    ("LMICs", "low- and middle-income countries"),
    ("LMIC", "low- or middle-income country"),
    ("on-grid and off-grid connections", "main-grid and stand-alone connections"),
    ("on-grid", "connected to the main power grid"),
    ("off-grid", "stand-alone"),
    ("mini-grid", "small local power grid"),
    ("concessional loans", "loans offered on better-than-market terms"),
    ("lifeline tariffs", "lower prices on a basic amount of electricity"),
    ("cross-subsidies", "slightly higher charges for other customers so poorer households can afford service"),
    ("tariffs", "prices"),
    ("tariff", "price"),
    ("mortality", "deaths"),
    ("incidence rate ratio", "ratio of new-case rates"),
    ("mortality incidence", "death rate"),
    ("rising in incidence and magnitude", "happening more often and growing more severe"),
    ("incidence", "rate of new cases"),
    ("CyanoHABs", "outbreaks of toxic blue-green algae"),
    ("CyanoHAB", "toxic blue-green algae outbreak"),
    ("in situ treatments", "treatments applied in the lake itself"),
    ("in situ", "in the water itself"),
    (
        "observational study, so it shows a link, not proof of cause",
        "study of what happened in the real world, so it shows a link, not proof of cause",
    ),
    ("observational study", "study of what happened in the real world"),
    ("randomized trials", "trials that randomly assign people to groups"),
    ("randomized trial", "trial that randomly assigns people to groups"),
    ("randomized evaluations", "studies that randomly assign people to groups"),
    ("cost-effectiveness", "results per dollar spent"),
    ("learning poverty", "learning poverty, meaning the share of children who cannot read a simple text"),
    ("numeracy", "basic math"),
    ("service ladder", "ranking from no service to fully safe service"),
    ("non-revenue water reduction", "cutting treated water that is lost before it is billed"),
    ("non-revenue water", "treated water that is lost before it is billed"),
    ("nonrevenue water", "treated water that is lost before it is billed"),
    ("Gram-negative bacteria", "a hard-to-treat group of bacteria"),
    ("NGO pilots", "charity-run pilots"),
    ("NGOs", "nonprofit groups"),
    ("NGO", "nonprofit group"),
    ("costs per tonne", "costs per tonne, a metric unit of mass,"),
    ("per tonne", "per tonne, a metric unit of mass,"),
    ("kilowatt-hour", "kilowatt-hour"),
    ("per kWh", "per kilowatt-hour (kWh)"),
    ("kWh", "kilowatt-hours (kWh)"),
    ("ppm", "ppm (parts per million)"),
    ("222 nm", "222 nanometers"),
    ("USD ", "USD "),
    ("US$", "$"),
    (
        "loans offered on better-than-market terms, meaning loans offered on better-than-market terms",
        "loans offered on better-than-market terms",
    ),
    (
        "concessional loans, meaning loans offered on better-than-market terms",
        "loans offered on better-than-market terms",
    ),
    (
        "An array of four a type of ultraviolet light called far-UVCs",
        "An array of four far-ultraviolet lamps",
    ),
    (
        "How A type of ultraviolet light called far-UVC could be key",
        "How far-ultraviolet light could be key",
    ),
    (
        "Diagram of how machines that pull carbon dioxide out of outdoor air draws in air",
        "Diagram of how machines that pull carbon dioxide out of outdoor air draw in air",
    ),
    (
        "Can coral that can survive hotter water restoration survive the next marine heatwave?",
        "Can restored coral that can survive hotter water live through the next ocean heatwave?",
    ),
    (
        "Name grid, small local power grid, or stand-alone efforts connecting people who lack power, with sources.",
        "Name main-grid, small local-grid, or stand-alone efforts connecting people who lack power, with sources.",
    ),
    ("bleaching-level heat stress", "heat stress severe enough to bleach coral"),
    ("climate resilience", "ability to survive a hotter climate"),
    ("low-global warming potential (GWP)", "low heat-trapping strength compared with carbon dioxide (GWP)"),
    ("low-global warming potential", "low heat-trapping strength compared with carbon dioxide"),
    ("calibrated drapes", "collection sheets marked to measure blood loss"),
    ("fidelity of implementation", "whether schools follow the program as designed"),
    ("implementation fidelity", "whether schools follow the program as designed"),
    ("off-grid", "stand-alone"),
    ("direct air capture plant", "plant that pulls carbon dioxide out of outdoor air"),
    (
        "Current direct air capture costs",
        "Current costs for machines that pull carbon dioxide out of outdoor air are",
    ),
    (
        "Current machines that pull carbon dioxide out of outdoor air costs",
        "Current costs for machines that pull carbon dioxide out of outdoor air are",
    ),
    ("Gardasil", "the vaccine Gardasil"),
    ("An array of four a type of ultraviolet light called far-UVCs",
     "An array of four far-ultraviolet lamps"),
    ("four a type of ultraviolet light called far-ultraviolet lamps",
     "four far-ultraviolet lamps"),
    ("four a type of ultraviolet light called far-UVCs",
     "four far-ultraviolet lamps"),
    ("How A type of ultraviolet light called far-ultraviolet C (UVC) could be key",
     "How far-ultraviolet light could be key"),
    ("How A type of ultraviolet light called far-UVC could be key",
     "How far-ultraviolet light could be key"),
)

# Shorter title rewrites so catalog cards stay readable.
TITLE_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    ("heat-resilient coral reefs", "coral reefs that can survive hotter water"),
    ("heat-resilient", "able to survive hotter water"),
    ("ultra-low-GWP", "very low heat-trapping"),
    ("low-GWP", "low heat-trapping"),
    ("far-UVC light", "far-ultraviolet light"),
    ("pathogen-agnostic tests", "tests that look for any infection"),
    ("net-energy fusion power", "fusion power that produces more energy than it consumes"),
    ("Making clean, firm power widely available", "Making clean around-the-clock power widely available"),
    ("clean, firm electricity", "clean electricity available whenever needed"),
    ("clean, firm power", "clean power available whenever needed"),
    ("enhanced geothermal systems", "engineered geothermal systems"),
    ("perovskite-silicon tandem cells", "stacked perovskite-silicon solar cells"),
    ("engineered enzymes", "lab-designed enzymes"),
    ("wearable robotic exoskeletons", "wearable walking-assist robots"),
    ("postpartum hemorrhage", "severe bleeding after childbirth"),
    ("snakebite envenoming", "venomous snakebite"),
    ("recombinant and AI-designed antivenoms", "lab-made and AI-designed antivenoms"),
    ("decarbonizing", "cutting carbon emissions from"),
    ("Decarbonizing", "Cutting carbon emissions from"),
    ("decarbonize", "cut carbon emissions from"),
    ("green hydrogen", "hydrogen made with clean electricity"),
    ("low-carbon ammonia", "ammonia made with lower emissions"),
    ("sustainable aviation fuel", "lower-carbon jet fuel"),
    ("e-fuels", "synthetic clean fuels"),
    ("alcohol-to-jet pathways", "jet fuel made from alcohol"),
    ("alcohol-to-jet", "jet fuel made from alcohol"),
    ("fishmeal", "fish meal"),
    ("pediatric hydroxyurea", "hydroxyurea medicine for children"),
    ("curative therapies", "curative treatments"),
    ("kangaroo mother care", "skin-to-skin newborn care"),
    ("toxic freshwater harmful algal blooms", "toxic freshwater algae outbreaks"),
    ("harmful algal blooms", "toxic algae outbreaks"),
    ("nutrient runoff", "fertilizer runoff"),
    ("direct-acting antivirals", "virus-blocking medicines"),
    ("direct-acting antiviral medicines", "virus-blocking medicines"),
    ("process heat", "factory heat"),
    ("thermal batteries", "heat-storage systems"),
    ("community microgrids", "community local-power systems"),
    ("microgrids", "local power systems"),
    ("district heating", "neighborhood piped heat"),
    ("heat-stable, needle-free, and mucosal vaccines", "heat-stable vaccines, vaccines given without a needle, and vaccines given through the nose or mouth"),
    ("needle-free", "needle-free"),
    ("precision fermentation", "microbe-based fermentation"),
    ("genome editing", "targeted DNA edits"),
    ("smallholder farmers", "small-scale farmers"),
    ("smallholder", "small-scale"),
    ("rain-fed", "rainfall-dependent"),
    ("post-harvest", "after-harvest"),
    ("PET plastics", "PET plastic bottles and packaging"),
    ("forever chemicals", "forever chemicals"),
    ("biosecurity evaluations", "safety evaluations"),
    ("rewetting drained peatlands", "restoring water to drained peatlands"),
    ("Rewetting drained peatlands", "Restoring water to drained peatlands"),
    ("pre-primary education", "preschool"),
    ("seawater desalination", "turning seawater into drinking water"),
    ("reducing agricultural conversion", "reducing forest clearing for farms"),
    ("agricultural conversion", "clearing forests for farms"),
    ("ready-to-use therapeutic food", "ready-to-eat peanut paste for severe malnutrition"),
    ("severe wasting", "life-threatening thinness"),
    ("sodium-ion batteries", "batteries that use sodium instead of lithium"),
    ("super-emitters", "sites releasing very large amounts"),
    ("super-emitter", "site releasing a very large amount"),
    ("virgin fiber", "newly made fiber"),
    ("laser-weeding", "laser weeding"),
    ("material recovery facilities", "recycling sorting plants"),
    ("unexploded ordnance", "unexploded bombs and shells"),
    ("low-resource languages", "languages with little digital text or speech data"),
    ("broad-spectrum antivirals", "antiviral drugs that work against many viruses"),
    ("feed additives", "ingredients mixed into feed"),
    ("needle-free, and mucosal vaccines", "vaccines given without a needle, and vaccines given through the nose or mouth"),
    ("mucosal vaccines", "vaccines given through the nose or mouth"),
    ("calibrated drapes", "marked sheets that measure blood loss"),
    ("enhanced geothermal systems", "engineered geothermal systems"),
    ("clean-firm electricity", "clean electricity available whenever needed"),
    ("clean firm electricity", "clean electricity available whenever needed"),
)

# Acronym -> spelled-out form used on first appearance on a page.
ACRONYM_EXPANSIONS: dict[str, str] = {
    "WHO": "World Health Organization (WHO)",
    "AI": "artificial intelligence (AI)",
    "FDA": "U.S. Food and Drug Administration (FDA)",
    "IEA": "International Energy Agency (IEA)",
    "UNEP": "United Nations Environment Programme (UNEP)",
    "UNICEF": "United Nations Children's Fund (UNICEF)",
    "UNESCO": "United Nations Educational, Scientific and Cultural Organization (UNESCO)",
    "EPA": "Environmental Protection Agency (EPA)",
    "CDC": "Centers for Disease Control and Prevention (CDC)",
    "NIH": "National Institutes of Health (NIH)",
    "DOE": "Department of Energy (DOE)",
    "NRC": "Nuclear Regulatory Commission (NRC)",
    "NIST": "National Institute of Standards and Technology (NIST)",
    "NASA": "National Aeronautics and Space Administration (NASA)",
    "NOAA": "National Oceanic and Atmospheric Administration (NOAA)",
    "FAO": "Food and Agriculture Organization (FAO)",
    "OECD": "Organisation for Economic Co-operation and Development (OECD)",
    "ITU": "International Telecommunication Union (ITU)",
    "IMO": "International Maritime Organization (IMO)",
    "IATA": "International Air Transport Association (IATA)",
    "UN": "United Nations (UN)",
    "EU": "European Union (EU)",
    "UK": "United Kingdom (UK)",
    "US": "United States (US)",
    "USAID": "United States Agency for International Development (USAID)",
    "HIV": "human immunodeficiency virus (HIV)",
    "TB": "tuberculosis (TB)",
    "HPV": "human papillomavirus (HPV)",
    "PFAS": "per- and polyfluoroalkyl substances (PFAS)",
    "PET": "polyethylene terephthalate (PET)",
    "HFC": "hydrofluorocarbon (HFC)",
    "HFCs": "hydrofluorocarbons (HFCs)",
    "GWP": "global warming potential (GWP)",
    "COVID-19": "coronavirus disease 2019 (COVID-19)",
    "SARS-CoV-2": "severe acute respiratory syndrome coronavirus 2 (SARS-CoV-2)",
    "SARS": "severe acute respiratory syndrome (SARS)",
    "DNA": "deoxyribonucleic acid (DNA)",
    "RNA": "ribonucleic acid (RNA)",
    "mRNA": "messenger RNA (mRNA)",
    "PCR": "polymerase chain reaction (PCR)",
    "ELISA": "enzyme-linked immunosorbent assay (ELISA)",
    "CRISPR": "clustered regularly interspaced short palindromic repeats (CRISPR)",
    "EHR": "electronic health record (EHR)",
    "RCT": "randomized controlled trial (RCT)",
    "MCED": "multi-cancer early detection (MCED)",
    "NHS": "National Health Service (NHS)",
    "PPH": "postpartum hemorrhage (PPH)",
    "SCD": "sickle cell disease (SCD)",
    "RUTF": "ready-to-use therapeutic food (RUTF)",
    "KMC": "kangaroo mother care (KMC)",
    "IUU": "illegal, unreported, and unregulated (IUU)",
    "SAF": "sustainable aviation fuel (SAF)",
    "DAC": "direct air capture (DAC)",
    "CDR": "carbon dioxide removal (CDR)",
    "MRV": "measurement, reporting, and verification (MRV)",
    "LDES": "long-duration energy storage (LDES)",
    "LFP": "lithium iron phosphate (LFP)",
    "PV": "photovoltaic (PV)",
    "UAV": "uncrewed aerial vehicle (UAV)",
    "UAS": "uncrewed aircraft system (UAS)",
    "FAA": "Federal Aviation Administration (FAA)",
    "CEPI": "Coalition for Epidemic Preparedness Innovations (CEPI)",
    "Gavi": "Gavi, the Vaccine Alliance",
    "JMP": "Joint Monitoring Programme (JMP)",
    "WASH": "water, sanitation, and hygiene (WASH)",
    "SDG7": "Sustainable Development Goal 7 (SDG7)",
    "SDG": "Sustainable Development Goal (SDG)",
    "COP30": "the 30th United Nations climate conference (COP30)",
    "CO2e": "carbon dioxide equivalent (CO2e)",
    "CO₂e": "carbon dioxide equivalent (CO₂e)",
    "AMR": "antimicrobial resistance (AMR)",
    "CARB-X": "Combating Antibiotic-Resistant Bacteria Biopharmaceutical Accelerator (CARB-X)",
    "GARDP": "Global Antibiotic Research and Development Partnership (GARDP)",
    "TaRL": "Teaching at the Right Level (TaRL)",
    "J-PAL": "Abdul Latif Jameel Poverty Action Lab (J-PAL)",
    "GEEAP": "Global Education Evidence Advisory Panel (GEEAP)",
    "LLIN": "long-lasting insecticidal net (LLIN)",
    "LLINs": "long-lasting insecticidal nets (LLINs)",
    "IRS": "indoor residual spraying (IRS)",
    "ACT": "artemisinin-based combination therapy (ACT)",
    "RTS,S": "RTS,S malaria vaccine",
    "R21": "R21, a malaria vaccine",
    "CAD": "computer-aided detection (CAD)",
    "CRP": "C-reactive protein (CRP)",
    "FQHC": "federally qualified health center (FQHC)",
    "FQHCs": "federally qualified health centers (FQHCs)",
    "GRAS": "generally recognized as safe (GRAS)",
    "ICAR": "Indian Council of Agricultural Research (ICAR)",
    "3-NOP": "3-nitrooxypropanol (3-NOP)",
    "IBBIS": "International Biosecurity and Biosafety Initiative for Science (IBBIS)",
    "INTREPID": "INTREPID Alliance, a nonprofit antiviral group",
    "UVC": "ultraviolet C (UVC)",
    "UV": "ultraviolet (UV)",
    "LPG": "liquefied petroleum gas (LPG)",
    "VSAT": "very small aperture terminal satellite dish (VSAT)",
    "LEO": "low Earth orbit (LEO)",
    "AIS": "Automatic Identification System (AIS)",
    "REDD": "Reducing Emissions from Deforestation and Forest Degradation (REDD)",
    "UN-REDD": "United Nations programme on Reducing Emissions from Deforestation and Forest Degradation (UN-REDD)",
    "UNDP": "United Nations Development Programme (UNDP)",
    "UNFCCC": "United Nations Framework Convention on Climate Change (UNFCCC)",
    "UNIDO": "United Nations Industrial Development Organization (UNIDO)",
    "UNITAR": "United Nations Institute for Training and Research (UNITAR)",
    "WMO": "World Meteorological Organization (WMO)",
    "NREL": "National Renewable Energy Laboratory (NREL)",
    "NRDC": "Natural Resources Defense Council (NRDC)",
    "LCRI": "Lead and Copper Rule Improvements (LCRI)",
    "NBIS": "National Bridge Inspection Standards (NBIS)",
    "NCHRP": "National Cooperative Highway Research Program (NCHRP)",
    "MRF": "recycling sorting plant (MRF)",
    "MRFs": "recycling sorting plants (MRFs)",
    "RFNBO": "renewable fuels of non-biological origin (RFNBO)",
    "ZLD": "zero liquid discharge (ZLD)",
    "HEFA": "hydroprocessed esters and fatty acids (HEFA)",
    "ATJ": "alcohol-to-jet (ATJ)",
    "SAF": "sustainable aviation fuel (SAF)",
    "MCED": "multi-cancer early detection (MCED)",
    "LLM": "large language model (LLM)",
    "LLMs": "large language models (LLMs)",
    "ASR": "automatic speech recognition (ASR)",
    "ACL": "Association for Computational Linguistics (ACL)",
    "LREC": "Language Resources and Evaluation Conference (LREC)",
    "NEJM": "New England Journal of Medicine (NEJM)",
    "PLOS": "Public Library of Science (PLOS)",
    "PNAS": "Proceedings of the National Academy of Sciences (PNAS)",
    "BMC": "BioMed Central (BMC)",
    "PMC": "PubMed Central (PMC)",
    "PMID": "PubMed ID (PMID)",
    "RAND": "RAND Corporation (RAND)",
    "NBER": "National Bureau of Economic Research (NBER)",
    "ACEEE": "American Council for an Energy-Efficient Economy (ACEEE)",
    "AWWA": "American Water Works Association (AWWA)",
    "OSTP": "Office of Science and Technology Policy (OSTP)",
    "DTU": "Technical University of Denmark (DTU)",
    "ICBL-CMC": "International Campaign to Ban Landmines – Cluster Munition Coalition (ICBL-CMC)",
    "CINEA": "European Climate, Infrastructure and Environment Executive Agency (CINEA)",
    "CORDIS": "Community Research and Development Information Service (CORDIS)",
    "UNU-INWEH": "United Nations University Institute for Water, Environment and Health (UNU-INWEH)",
    "iRAP": "International Road Assessment Programme (iRAP)",
    "AIMS": "Australian Institute of Marine Science (AIMS)",
    "PASTEUR": "Pioneering Antimicrobial Subscriptions to End Upsurging Resistance (PASTEUR)",
    "SHERLOCK": "specific high-sensitivity enzymatic reporter unlocking (SHERLOCK)",
    "DETECTR": "DNA endonuclease-targeted CRISPR trans reporter (DETECTR)",
    "FIND": "Foundation for Innovative New Diagnostics (FIND)",
    "CATL": "Contemporary Amperex Technology Co. Limited (CATL)",
    "SSAB": "SSAB steel company",
    "ITER": "International Thermonuclear Experimental Reactor (ITER)",
    "SPARC": "Soonest/Smallest Possible Affordable Robust Compact fusion experiment (SPARC)",
    "STRATOS": "STRATOS (a plant that pulls carbon dioxide out of outdoor air)",
    "GW": "gigawatts (GW)",
    "MW": "megawatts (MW)",
    "MWh": "megawatt-hours (MWh)",
    "K-12": "kindergarten through 12th grade (K-12)",
    "K–12": "kindergarten through 12th grade (K–12)",
    "K–3": "kindergarten through 3rd grade (K–3)",
    "Phase III": "Phase III, the large final stage of human trials",
    "Phase II": "Phase II, the mid-stage of human trials",
    "Series A": "Series A funding round",
    "Series G": "Series G funding round",
    "R&D": "research and development (R&D)",
    "ASTM": "ASTM International (ASTM)",
    "ACGIH": "American Conference of Governmental Industrial Hygienists (ACGIH)",
    "ASL": "American Sign Language (ASL)",
    "BARDA": "Biomedical Advanced Research and Development Authority (BARDA)",
    "CPAP": "continuous positive airway pressure (CPAP)",
    "CSIRO": "Commonwealth Scientific and Industrial Research Organisation (CSIRO)",
    "DOT": "Department of Transportation (DOT)",
    "DOTs": "Departments of Transportation (DOTs)",
    "DWT": "deadweight tons (DWT)",
    "ECMWF": "European Centre for Medium-Range Weather Forecasts (ECMWF)",
    "AIFS": "Artificial Intelligence Forecasting System (AIFS)",
    "EEA": "European Economic Area (EEA)",
    "EFSA": "European Food Safety Authority (EFSA)",
    "EGS": "engineered geothermal systems (EGS)",
    "FCDO": "Foreign, Commonwealth and Development Office (FCDO)",
    "GHG": "greenhouse gas (GHG)",
    "GMP": "good manufacturing practice (GMP)",
    "HALEU": "high-assay low-enriched uranium (HALEU)",
    "HVAC": "heating, ventilation, and air conditioning (HVAC)",
    "HYBRIT": "Hydrogen Breakthrough Ironmaking Technology (HYBRIT)",
    "H2-DRI": "hydrogen direct reduction of iron (H2-DRI)",
    "ICCT": "International Council on Clean Transportation (ICCT)",
    "ICT": "information and communications technology (ICT)",
    "LSL": "lead service line (LSL)",
    "NIAID": "National Institute of Allergy and Infectious Diseases (NIAID)",
    "HCV": "hepatitis C virus (HCV)",
    "EV": "electric vehicle (EV)",
    "EVs": "electric vehicles (EVs)",
    "ML": "machine learning (ML)",
    "COP31": "the 31st United Nations climate conference (COP31)",
    "COP22": "the 22nd United Nations climate conference (COP22)",
    "SMR": "small modular reactor (SMR)",
    "SMRs": "small modular reactors (SMRs)",
    "AViDD": "Antiviral Drug Discovery (AViDD)",
    "ACS": "American Chemical Society (ACS)",
    "HHS": "Department of Health and Human Services (HHS)",
    "TVA": "Tennessee Valley Authority (TVA)",
    "UCSF": "University of California, San Francisco (UCSF)",
    "UNC": "University of North Carolina (UNC)",
    "NFER": "National Foundation for Educational Research (NFER)",
    "EURATEX": "European Apparel and Textile Confederation (EURATEX)",
    "VTT": "VTT Technical Research Centre of Finland (VTT)",
    "AWS": "Amazon Web Services (AWS)",
    "ASME": "American Society of Mechanical Engineers (ASME)",
    "UW": "University of Washington (UW)",
    "DRC": "Democratic Republic of the Congo (DRC)",
    "UAE": "United Arab Emirates (UAE)",
    "ERP": "enterprise resource planning (ERP)",
    "MARS": "Methane Alert and Response System (MARS)",
    "RMI": "RMI, a nonprofit energy research group",
}

SKIP_ACRONYMS = {
    "CC", "BY", "SA", "BY-SA", "II", "III", "IV", "Q1", "Q2", "Q3", "Q4",
    "ID", "OK", "PDF", "HTML", "HTTP", "HTTPS", "WWW", "DOI",
}

LICENSE_RE = re.compile(
    r"(Wikimedia Commons[^.]*|CC BY(?:-SA)?(?:\s+\d\.\d)?|public domain)",
    re.I,
)
URL_RE = re.compile(r"https?://[^\s\"'<>]+")


def _protect(text: str) -> tuple[str, list[str]]:
    held: list[str] = []

    def stash(match: re.Match) -> str:
        held.append(match.group(0))
        return f"\x00{len(held) - 1}\x00"

    protected = URL_RE.sub(stash, text)
    protected = LICENSE_RE.sub(stash, protected)
    return protected, held


def _restore(text: str, held: list[str]) -> str:
    for i, value in enumerate(held):
        text = text.replace(f"\x00{i}\x00", value)
    return text


def _replace_phrase(text: str, old: str, new: str) -> str:
    """Replace old with new, even if new already appears elsewhere in the text.

    Existing copies of new are held aside so a second pass cannot nest the
    replacement inside itself when old is a substring of new.
    """
    if not text or old not in text or old == new:
        return text
    held: list[str] = []

    def stash(match: re.Match) -> str:
        held.append(match.group(0))
        return f"\x01{len(held) - 1}\x01"

    if new and new in text:
        text = re.sub(re.escape(new), stash, text)
    text = text.replace(old, new)
    for i, value in enumerate(held):
        text = text.replace(f"\x01{i}\x01", value)
    return text


def apply_phrases(text: str) -> str:
    if not text:
        return text
    protected, held = _protect(text)
    for old, new in sorted(PHRASE_REPLACEMENTS, key=lambda item: len(item[0]), reverse=True):
        protected = _replace_phrase(protected, old, new)
    return _restore(protected, held)


def _product_name_ai(text: str, at: int) -> bool:
    prefix = text[max(0, at - 8) : at]
    return prefix.endswith("Seeing ") or prefix.endswith("Be My ")


def _already_expanded(page_text: str, acronym: str, expansion: str, at: int) -> bool:
    prior = page_text[:at]
    if expansion in prior or expansion in page_text[max(0, at - len(expansion) - 5) : at + len(acronym) + 5]:
        return True
    # "World Health Organization (WHO)" already covers WHO.
    if f"({acronym})" in prior:
        return True
    return False


def expand_first_acronym(text: str, acronym: str, expansion: str, page_so_far: str) -> str:
    if not text or acronym in SKIP_ACRONYMS:
        return text
    if acronym == expansion:
        return text
    pattern = re.compile(rf"(?<![A-Za-z0-9]){re.escape(acronym)}(?![A-Za-z0-9])")
    protected, held = _protect(text)
    match = pattern.search(protected)
    while match and acronym == "US" and protected[match.end() : match.end() + 1] == "$":
        match = pattern.search(protected, match.end())
    while match and acronym == "AI" and _product_name_ai(protected, match.start()):
        match = pattern.search(protected, match.end())
    while match and acronym == "SARS" and protected[match.end() : match.end() + 4] == "-CoV":
        match = pattern.search(protected, match.end())
    if not match:
        return text
    combined_prior = page_so_far + protected[: match.start()]
    if expansion in page_so_far or f"({acronym})" in page_so_far:
        return text
    if expansion in protected[: match.start()]:
        return text
    # Do not expand if this occurrence is already inside its expansion.
    window = protected[max(0, match.start() - len(expansion)) : match.end() + 2]
    if expansion in window or f"({acronym})" in protected[max(0, match.start() - 2) : match.end() + 1]:
        return text
    replaced = protected[: match.start()] + expansion + protected[match.end() :]
    return _restore(replaced, held)


def expand_page_fields(fields: list[str]) -> list[str]:
    """Spell out each acronym the first time it appears across ordered fields."""
    out = list(fields)
    # Longer acronyms first so SARS-CoV-2 is handled before SARS, HFCs before HFC.
    acronyms = sorted(ACRONYM_EXPANSIONS, key=len, reverse=True)
    for acronym in acronyms:
        expansion = ACRONYM_EXPANSIONS[acronym]
        page_so_far = ""
        for i, value in enumerate(out):
            if not value:
                page_so_far += " "
                continue
            new_value = expand_first_acronym(value, acronym, expansion, page_so_far)
            out[i] = new_value
            page_so_far += " " + new_value
    return out


def apply_title_phrases(text: str) -> str:
    if not text:
        return text
    protected, held = _protect(text)
    for old, new in sorted(TITLE_REPLACEMENTS, key=lambda item: len(item[0]), reverse=True):
        protected = _replace_phrase(protected, old, new)
    return _restore(protected, held)


def tidy_plain_text(text: str) -> str:
    """Fix mechanical collisions left by phrase and acronym rewrites."""
    if not text:
        return text
    replacements = (
        ("human trials trial", "human trials"),
        ("Alliance Alliance", "Alliance"),
        ("malaria vaccine vaccines", "malaria vaccines"),
        ("standards standard", "standards"),
        (
            "An array of four a type of ultraviolet light called far-UVCs",
            "An array of four far-ultraviolet lamps",
        ),
        (
            "How A type of ultraviolet light called far-ultraviolet C (UVC) could be key",
            "How far-ultraviolet light could be key",
        ),
        ("an study of what happened", "a study of what happened"),
        ("of an multi-cancer", "of a multi-cancer"),
        ("an messenger ", "a messenger "),
        ("groupss", "groups"),
        (
            "Phase III, the large final stage of human trials trial",
            "Phase III trial, the large final stage of human trials",
        ),
        (
            "Phase III, the large final stage of human trials of",
            "Phase III trial, the large final stage of human trials, of",
        ),
        (
            "Phase II, the mid-stage of human trials and III trials",
            "Phase II, the mid-stage of human trials, and Phase III, the large final stage of human trials",
        ),
        (
            "Phase II, the mid-stage of human trials/III trials",
            "Phase II, the mid-stage of human trials, and Phase III, the large final stage of human trials",
        ),
        (
            "Phase II and Phase III trials, the mid-stage and large final stage of human trials",
            "Phase II, the mid-stage of human trials, and Phase III, the large final stage of human trials",
        ),
        (
            "long-duration energy storage (LDES) Council",
            "Long-duration energy storage (LDES) Council",
        ),
        (
            "human papillomavirus (HPV) vaccination in England",
            "Human papillomavirus (HPV) vaccination in England",
        ),
        (
            "heat-stable, vaccines given without a needle, and vaccines given through the nose or mouth",
            "heat-stable vaccines, vaccines given without a needle, and vaccines given through the nose or mouth",
        ),
        (
            "Estimating The Appropriate Size Of Global rewards paid when a useful product reaches patients For Antibacterial Medicines",
            "Estimating The Appropriate Size Of Global Pull Incentives For Antibacterial Medicines",
        ),
        (
            "models the global rewards paid when a useful product reaches patients needed",
            "models the global rewards paid when a useful antibiotic reaches patients, which are needed",
        ),
        (
            "governments also need rewards paid when a useful product reaches patients worth",
            "governments also need rewards paid when a useful antibiotic reaches patients, worth",
        ),
        (
            "STRATOS direct air capture plant Phase 2 direct air capture (DAC) construction",
            "STRATOS Phase 2 construction of a plant that pulls carbon dioxide out of outdoor air",
        ),
        (
            "Soonest/Smallest Possible Affordable Robust Compact fusion experiment (SPARC) doughnut-shaped fusion machine",
            "Soonest/Smallest Possible Affordable Robust Compact fusion experiment (SPARC), a doughnut-shaped fusion machine,",
        ),
        ("Oxford photovoltaic (PV), shipping", "Oxford PV, shipping"),
        (
            "splitting water with electricity capacity",
            "capacity for splitting water with electricity",
        ),
        (
            "factory-built factory-built housing",
            "factory-built housing",
        ),
        ("upgradeting", "upgrading"),
        (
            "recycling sorting plant (MRF)",
            "recycling sorting plant",
        ),
        (
            "high recycling sorting plant upgrade up-front equipment cost",
            "high up-front cost of upgrading recycling sorting plants",
        ),
        (
            "able to detect unknown infections, not only suspected ones sequencing",
            "sequencing that can detect unknown infections, not only suspected ones",
        ),
        (
            "before human trials candidates",
            "candidates tested before human trials",
        ),
        (
            "before human trials tests",
            "tests done before human trials",
        ),
        (
            "system that stores electricity as heat system",
            "system that stores electricity as heat",
        ),
        (
            "factory heat used in factories",
            "factory heat",
        ),
        (
            "High upfront up-front equipment cost",
            "High up-front equipment cost",
        ),
        (
            "rural medicine that counteracts snake venom access",
            "rural access to medicine that counteracts snake venom",
        ),
        (
            "United States (US)$",
            "$",
        ),
        (
            "missed the main result the trial was designed to measure of fewer",
            "missed its main goal of fewer",
        ),
        (
            "above conventional the same price",
            "above the conventional price",
        ),
        (
            "which works on wetlands with deep layers of partially decayed plants, which works on wetlands with deep layers of partially decayed plants",
            "which works on wetlands with deep layers of partially decayed plants",
        ),
        (
            "STRATOS (a plant that pulls carbon dioxide out of outdoor air) Phase 2 direct air capture (DAC) construction",
            "Phase 2 construction at STRATOS (a plant that pulls carbon dioxide out of outdoor air)",
        ),
        (
            "STRATOS (a plant that pulls carbon dioxide out of outdoor air) plant that pulls carbon dioxide out of outdoor air",
            "STRATOS (a plant that pulls carbon dioxide out of outdoor air)",
        ),
        (
            "Satellite cameras that read chemical fingerprints of gases",
            "Satellite cameras that read chemical fingerprints of gases",
        ),
        (
            "given without a needle high-density microarray patches",
            "high-density microarray patches that deliver vaccine without a needle",
        ),
        (
            "Severe bleeding after childbirth (PPH)—severe bleeding within 24 hours of childbirth—",
            "Severe bleeding after childbirth (postpartum hemorrhage, or PPH), meaning severe bleeding within 24 hours of childbirth, ",
        ),
        (
            "INTREPID Alliance, a nonprofit antiviral group Alliance",
            "INTREPID Alliance, a nonprofit antiviral group",
        ),
        (
            "INTREPID Alliance, a nonprofit antiviral group's",
            "a report from INTREPID Alliance, a nonprofit antiviral group,",
        ),
        (
            "The a report from INTREPID Alliance, a nonprofit antiviral group,",
            "A report from INTREPID Alliance, a nonprofit antiviral group,",
        ),
        (
            "A report from INTREPID Alliance, a nonprofit antiviral group, January 2026 landscape found",
            "The January 2026 landscape from INTREPID Alliance, a nonprofit antiviral group, found",
        ),
        (
            "A report from INTREPID Alliance, a nonprofit antiviral group, 5th edition antiviral landscape",
            "The 5th edition antiviral landscape from INTREPID Alliance, a nonprofit antiviral group,",
        ),
        (
            "a report from INTREPID Alliance, a nonprofit antiviral group, July 2026 assessment",
            "the July 2026 assessment from INTREPID Alliance, a nonprofit antiviral group,",
        ),
        (
            "a report from INTREPID Alliance, a nonprofit antiviral group, 2026 landscape found",
            "the 2026 landscape from INTREPID Alliance, a nonprofit antiviral group, found",
        ),
        (
            "a nonprofit antiviral group, (data as of January 2026)",
            "a nonprofit antiviral group (data as of January 2026)",
        ),
        (
            "Concern. the July 2026 assessment",
            "Concern. The July 2026 assessment",
        ),
        (
            "a nonprofit antiviral group,, based",
            "a nonprofit antiviral group, based",
        ),
        (
            "The United States (US) National Oceanic and Atmospheric Administration (NOAA)",
            "The U.S. National Oceanic and Atmospheric Administration (NOAA)",
        ),
        (
            "United States (US) National Oceanic and Atmospheric Administration (NOAA)",
            "U.S. National Oceanic and Atmospheric Administration (NOAA)",
        ),
        (
            "high-density microarray patches that deliver vaccine without a needle that carry dried vaccine into the skin",
            "high-density microarray patches that deliver dried vaccine into the skin without a needle",
        ),
        (
            "Microsoft Seeing artificial intelligence (AI)",
            "Microsoft Seeing AI",
        ),
        (
            "Be My artificial intelligence (AI)",
            "Be My AI",
        ),
        (
            "clinic disruption to clinic routines",
            "disruption to clinic routines",
        ),
        (
            "at the clinic clinics",
            "clinics",
        ),
        (
            "pathogen tracking outbreak germs by reading their genetic material",
            "tracking outbreak germs by reading their genetic material",
        ),
        (
            "at the STRATOS (a plant that pulls carbon dioxide out of outdoor air) is complete",
            "at the STRATOS plant (which pulls carbon dioxide out of outdoor air) is complete",
        ),
        (
            "a nonprofit antiviral group antiviral landscape",
            "a nonprofit antiviral group landscape report",
        ),
        (
            "Developing antiviral drugs that work against many viruses ready for the next viral outbreak",
            "Developing antiviral drugs that work against many viruses and are ready for the next viral outbreak",
        ),
        (
            "without life-threatening thinness billions",
            "without wasting billions",
        ),
        (
            "life-threatening thinness money",
            "wasting money",
        ),
        (
            "damaging to the brain and nerves lead",
            "lead that can damage the brain and nerves",
        ),
        (
            "Series G funding round financing",
            "Series G financing",
        ),
        (
            "no clinical or candidates tested before human trials",
            "no candidates in human trials or still being tested before human trials",
        ),
        ("an human papillomavirus", "a human papillomavirus"),
        ("an Department of Health", "a Department of Health"),
        (
            "blue-green algae outbreaks of toxic algae (CyanoHABs)",
            "outbreaks of toxic blue-green algae",
        ),
        (
            "Uncorrected focusing problems such as nearsightedness is",
            "Uncorrected focusing problems such as nearsightedness are",
        ),
        ("in situ CyanoHAB control methods", "methods for controlling toxic algae in the lake itself"),
        ("while in the water itself toxic blue-green algae outbreak control", "while methods for controlling toxic blue-green algae in the water itself"),
        (
            "across in the water itself blue-green algae bloom controls",
            "across controls for blue-green algae blooms in the water itself",
        ),
        (
            "across in the lake itself blue-green algae bloom controls",
            "across controls for blue-green algae blooms in the lake itself",
        ),
        ("rising in rate of new cases and magnitude", "happening more often and growing more severe"),
        ("adjusted rate of new cases rate ratio", "adjusted ratio of new-case rates"),
        ("drowning deaths rate of new cases", "how often drowning deaths occurred"),
        (
            "Toxic freshwater blue-green algae outbreaks of toxic algae (outbreaks of toxic blue-green algae)",
            "Toxic freshwater outbreaks of toxic blue-green algae",
        ),
        (
            "selecting in the water itself toxic blue-green algae outbreak control methods",
            "selecting methods that control toxic blue-green algae in the water itself",
        ),
        (
            "In situ blue-green algae bloom controls",
            "Controls for blue-green algae blooms in the water itself",
        ),
        (
            "while methods for controlling toxic blue-green algae in the water itself techniques",
            "while methods for controlling toxic blue-green algae in the water itself",
        ),
    )
    for old, new in replacements:
        if old in text:
            text = text.replace(old, new)
    def _cap_after_sentence(match: re.Match) -> str:
        prefix = text[max(0, match.start() - 4) : match.start()]
        if re.search(r"(?:^|[^A-Za-z])(?:U\.S|U\.K|e\.g|i\.e|Dr|Mr|Ms|vs|No)$", prefix + match.group(1)[:1]):
            return match.group(0)
        # The regex consumes the punctuation, so inspect the characters before it.
        before = text[max(0, match.start() - 3) : match.start()]
        if before.endswith(("U.S", "U.K", "e.g", "i.e", "Dr", "Mr", "Ms", "vs")):
            return match.group(0)
        return match.group(1) + match.group(2).upper()

    text = re.sub(r"([.!?]\s+)([a-z])", _cap_after_sentence, text)
    if text.startswith("human papillomavirus (HPV)"):
        text = "Human papillomavirus (HPV)" + text[len("human papillomavirus (HPV)") :]
    if text[:1].islower() and text.startswith(
        (
            "artificial intelligence",
            "deoxyribonucleic acid",
            "messenger ribonucleic acid",
        )
    ):
        text = text[:1].upper() + text[1:]
    return text


def rewrite_plain_text(text: str) -> str:
    return apply_phrases(text or "")


def rewrite_title(text: str) -> str:
    return apply_title_phrases(text or "")
