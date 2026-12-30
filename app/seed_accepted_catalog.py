"""Accepted unpublished catalog drafts from revised batches 001-003.

These payloads are applied once by ``db.seed_accepted_catalog_drafts``
(marker ``seed_accepted_catalog_drafts_v1``). Problems are matched by slug so
curator edits are never overwritten. Internal review fields from the draft
bundles are omitted.

Grants from the accepted drafts are not included: the current schema has no
grants table separate from problems and research notes.
"""
from __future__ import annotations

ACCEPTED_CATALOG_SEED_KEY = "seed_accepted_catalog_drafts_v1"

NEW_PROBLEMS = [{'slug': 'automating-recycling-sorting-at-material-recovery-facilities-with-ai-vision-robots',
  'title': 'Automating recycling sorting at material recovery facilities with AI vision robots',
  'description': 'Municipal recycling systems lose large volumes of recoverable plastics, '
                 'aluminum, and paper to contamination, manual sorting bottlenecks, and high '
                 'worker turnover; cities, sanitation workers, and manufacturers using recycled '
                 "feedstock benefit when sorting is faster, safer, and cleaner. The U.S. EPA's "
                 '2024 Recycling Infrastructure Assessment estimates $36.5 to $43.4 billion is '
                 'needed to modernize U.S. curbside and processing infrastructure, while AI vision '
                 'sorting robots from companies such as AMP Robotics and Glacier are now deployed '
                 'in commercial facilities recovering tens of thousands of items per day. Progress '
                 'means AI-guided robotic sorting and optical sensors achieving high purity at '
                 'lower cost per ton across mainstream municipal material recovery facilities, '
                 'lifting residential recovery rates without exposing workers to hazardous manual '
                 'sorting lines.',
  'existing_work': 'AMP Robotics (AI-guided sortation systems); Glacier (compact AI recycling '
                   'robots at Circular Services Sarasota and Penn Waste MRFs); U.S. EPA Recycling '
                   'Infrastructure Assessment (2024); The Recycling Partnership State of Recycling '
                   'reports',
  'domain': 'Robotics',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 45,
  'research_notes': [{'title': 'U.S. EPA estimates $36.5B–$43.4B needed to modernize recycling '
                               'infrastructure',
                      'note_type': 'Research Note',
                      'content': 'In its 2024 Recycling Infrastructure Assessment mandated by '
                                 'Congress, the U.S. EPA estimated that $36.5 billion to $43.4 '
                                 'billion in investment is required to modernize U.S. curbside '
                                 'collection, drop-off, and material recovery processing '
                                 'infrastructure. Processing bottlenecks and outdated material '
                                 'recovery facilities (MRFs) limit how much residential waste can '
                                 'be cleanly separated back into manufacturing feedstock.',
                      'source_url': 'https://www.epa.gov/smm/us-recycling-infrastructure-assessment-and-state-data-collection-reports',
                      'author': 'U.S. EPA'},
                     {'title': 'Glacier AI sorting robot recovers ~35,000 recyclables per day in '
                               'Sarasota MRF',
                      'note_type': 'Existing Work',
                      'content': 'In October 2026, Glacier and Circular Services launched an '
                                 'AI-powered sorting robot at the Sarasota, Florida material '
                                 'recovery facility with backing from Cox Enterprises, recovering '
                                 'roughly 35,000 recyclable items per day. Compact robotic units '
                                 'designed to retrofit onto existing conveyor lines aim to lower '
                                 'the capital barrier for smaller and mid-sized MRFs.',
                      'source_url': 'https://recyclinginside.com/news/35000-recyclables-a-day-glacier-celebrates-new-ai-powered-robot-at-circular-services-sarasota/',
                      'author': 'RecyclingInside / Glacier'},
                     {'title': 'AMP Robotics scales AI sortation across commercial waste '
                               'facilities',
                      'note_type': 'Organization',
                      'content': 'Denver-based AMP Robotics develops computer-vision and robotic '
                                 'sortation systems for waste and recycling facilities and was '
                                 "named to Cleantech Group's 2026 Global Cleantech 100 Hall of "
                                 'Fame in January 2026 for its seventh consecutive year. '
                                 'Commercial adoption shows technical viability on high-speed '
                                 'conveyor streams, though facility capex and volatile '
                                 'recycled-commodity prices still constrain rollout speed.',
                      'source_url': 'https://ampsortation.com/articles/global-cleantech-100-2026',
                      'author': 'AMP Robotics'},
                     {'title': 'Contamination, flexible plastic films, and high MRF retrofit capex '
                               'limit automated sorting purity and rollout.',
                      'note_type': 'Bottleneck',
                      'content': 'A peer-reviewed review of commercial automated sorting in '
                                 'Material Recovery Facilities (Lubongo & Alexandridis, Recycling '
                                 '2022) highlights that multi-layer packaging, film plastics, '
                                 'stream contamination, and high capital costs constrain '
                                 'throughput and purity across mainstream MRFs, often relegating '
                                 'robots to quality-control stations rather than full-stream '
                                 'sorting.',
                      'source_url': 'https://www.mdpi.com/2313-4321/7/2/11',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/b/be/Sunset_Park_Material_Recovery_Facility_-_SY1.jpg',
             'caption': 'Interior of the Sunset Park Material Recovery Facility showing large '
                        'volumes of mixed residential recyclables awaiting sorting (Wikimedia '
                        'Commons, CC BY-SA 4.0).'}]},
 {'slug': 'clearing-landmines-and-unexploded-ordnance-faster-with-autonomous-demining-robots',
  'title': 'Clearing landmines and unexploded ordnance faster with autonomous demining robots and '
           'drones',
  'description': 'Landmines and explosive remnants of war kill or maim thousands of civilians '
                 'every year and render vast tracts of farmland uninhabitable for decades; rural '
                 'communities, farmers, and humanitarian deminers benefit directly from faster, '
                 'safer clearance. Landmine Monitor 2026 recorded at least 6,929 casualties across '
                 '54 countries in 2025—the highest annual toll since 2020—while manual demining '
                 'remains slow and dangerous. Progress means AI-assisted drone surveying, '
                 'multi-sensor ground robots, and remote tripwire-clearing machines reliably '
                 'cutting clearance time and cost per square kilometer while keeping human '
                 'deminers out of blast zones.',
  'existing_work': 'The HALO Trust (AI drone mine detection, tripwire-clearing robots, Technology '
                   'Accelerator Fund); Landmine Monitor (ICBL-CMC); State Emergency Service of '
                   'Ukraine robotic demining; Mines Advisory Group (MAG)',
  'domain': 'Robotics',
  'status': 'In Progress',
  'priority': 'High',
  'stage': 'Piloting',
  'progress': 30,
  'research_notes': [{'title': 'Landmine Monitor 2026 records 6,929 casualties in 2025, highest '
                               'since 2020',
                      'note_type': 'Research Note',
                      'content': 'According to Landmine Monitor 2026, at least 6,929 casualties of '
                                 'landmines and explosive remnants of war were recorded across 54 '
                                 'countries in 2025 (1,955 killed, 4,930 injured, and 44 with '
                                 'unknown survival status), marking the highest annual casualty '
                                 'figure since 2020. Expanding contamination in active and recent '
                                 'conflict zones continues to outpace conventional manual '
                                 'clearance.',
                      'source_url': 'https://the-monitor.org/online-reader/landmine-monitor-2026',
                      'author': 'International Campaign to Ban Landmines (ICBL-CMC)'},
                     {'title': 'HALO Trust deploys AI-powered drones and ground robots in Ukraine',
                      'note_type': 'Existing Work',
                      'content': 'In March 2026, The HALO Trust reported deploying AI-powered '
                                 'drones that identify landmines from aerial imagery in a fraction '
                                 'of human review time alongside ground robots that clear '
                                 'tripwires, using its Ukraine program as an operational hub and '
                                 'launching a Technology Accelerator Fund to scale field-tested '
                                 'tools.',
                      'source_url': 'https://www.halotrust.org/press-releases/pioneering-innovative-technology/',
                      'author': 'The HALO Trust'},
                     {'title': 'Dense vegetation, metal-fragment false alarms, and strict '
                               'clearance certification prevent fully autonomous sign-off.',
                      'note_type': 'Bottleneck',
                      'content': 'A 2024 review of UAV and remote-sensing humanitarian demining in '
                                 'Ukraine (Hutsul et al., Heliyon) notes that no existing remote '
                                 'or robotic method guarantees 100% clearance: terrain, weather, '
                                 'vegetation cover, and soil metal splinters trigger high '
                                 'false-alarm rates, requiring slow human verification before land '
                                 'can be released.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC11015405/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/b/bf/Demining_in_Kharkiv_Oblast_%282022-10-03%29_01.jpg',
             'caption': "Tracked demining robot operated by Ukraine's State Emergency Service "
                        'clearing explosive ordnance in Kharkiv Oblast (Wikimedia Commons, CC BY '
                        '4.0).'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=JfEoLkIYQ84',
             'caption': "Autonomous Ground Vehicle for Landmine Clearance: CSIRO's Data61 & Molten "
                        'Labs — Phases 1–5 (CSIRORobotics).'}]},
 {'slug': 'decarbonizing-ocean-shipping-with-green-methanol-ammonia-and-wind-propulsion',
  'title': 'Decarbonizing ocean shipping with green methanol, ammonia, and wind-assisted '
           'propulsion',
  'description': 'International maritime shipping carries the vast majority of global trade while '
                 'burning heavy fossil bunker fuels that drive roughly 3% of global greenhouse gas '
                 'emissions and coastal air pollution; port communities, global supply chains, and '
                 'everyone affected by climate change benefit from zero-emission vessels. Carriers '
                 'have begun operating dual-fuel methanol container ships and wind-assisted bulk '
                 'tankers, and the IMO has drafted a Net-Zero Framework combining a global fuel '
                 'standard with emissions pricing, yet green e-fuels remain scarce and far '
                 'costlier than marine gas oil. Progress means scalable green methanol and ammonia '
                 'bunkering corridors, widespread wind-assisted propulsion retrofits, and '
                 'enforceable global fuel standards that close the price gap with fossil bunker '
                 'fuel.',
  'existing_work': 'International Maritime Organization (IMO) Net-Zero Framework; Maersk dual-fuel '
                   'methanol fleet; BAR Technologies WindWings (BRANDS HATCH Aframax tanker '
                   "classed by Lloyd's Register); Norsepower Rotor Sails",
  'domain': 'Climate',
  'status': 'In Progress',
  'priority': 'High',
  'stage': 'Piloting',
  'progress': 25,
  'research_notes': [{'title': 'IMO Net-Zero Framework pairs a global marine fuel standard with '
                               'emissions pricing',
                      'note_type': 'Research Note',
                      'content': "The International Maritime Organization's Net-Zero Framework "
                                 'translates its 2023 GHG Strategy into two linked regulatory '
                                 'instruments: a global fuel standard requiring ships to '
                                 'progressively lower fuel greenhouse gas intensity, and an '
                                 'economic pricing mechanism to incentivize zero- and '
                                 'near-zero-emission fuels.',
                      'source_url': 'https://www.imo.org/en/mediacentre/hottopics/pages/faqs-the-imo-net-zero-framework.aspx',
                      'author': 'International Maritime Organization (IMO)'},
                     {'title': 'Maersk adds dual-fuel methanol vessels while retrofitting existing '
                               'fleet',
                      'note_type': 'Existing Work',
                      'content': 'Maersk took delivery of 10 dual-fuel methanol container vessels '
                                 'during 2025 with six additional dual-fuel ships scheduled for '
                                 '2026, alongside fuel-saving retrofits across 230 owned vessels '
                                 'and 150 time-chartered ships. Securing affordable green methanol '
                                 'supply remains a primary operational challenge.',
                      'source_url': 'https://www.maersk.com/sustainability/climate/decarbonising-ocean-shipping',
                      'author': 'A.P. Moller - Maersk'},
                     {'title': "Lloyd's Register classes world-first newbuild WindWings Aframax "
                               'tanker',
                      'note_type': 'Existing Work',
                      'content': "In June 2025, Lloyd's Register delivered classification for "
                                 'BRANDS HATCH, a 114,000 DWT Union Maritime Aframax tanker built '
                                 'in Shanghai with BAR Technologies WindWings rigid '
                                 'sails—demonstrating that wind-assisted propulsion is moving from '
                                 'small retrofits into large newbuild ocean tankers.',
                      'source_url': 'https://www.lr.org/en/knowledge/press-room/press-listing/press-release/2025/lr-delivers-classification-for-world-first-windwings-aframax-tanker-brands-hatch/',
                      'author': "Lloyd's Register"},
                     {'title': 'Scarce green fuel supply, high fuel cost premiums, and lack of '
                               'global port bunkering infrastructure block fleetwide adoption.',
                      'note_type': 'Bottleneck',
                      'content': 'A 2026 review of maritime decarbonization fuels (Journal of '
                                 'Marine Science and Engineering) maps well-to-wake technological '
                                 'and supply-chain bottlenecks across green methanol, ammonia, and '
                                 'hydrogen, showing that renewable fuel production scale, port '
                                 'bunkering infrastructure, and safe handling standards lag behind '
                                 'dual-fuel vessel orders.',
                      'source_url': 'https://www.mdpi.com/2077-1312/14/6/570',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/6/61/Container_ship_in_Kronstadt.jpg',
             'caption': 'Ocean-going container ship at port (Wikimedia Commons, CC BY-SA 4.0).'}]},
 {'slug': 'scaling-sustainable-aviation-fuel-beyond-waste-oils-with-e-fuels-and-atj',
  'title': 'Scaling sustainable aviation fuel beyond waste oils with e-fuels and alcohol-to-jet '
           'pathways',
  'description': 'Long-haul aviation cannot rely on batteries in the foreseeable future and needs '
                 "drop-in low-carbon jet fuel, yet today's sustainable aviation fuel (SAF) comes "
                 'overwhelmingly from limited used cooking oil and waste fats; passengers, '
                 'airlines, and climate-vulnerable populations benefit if non-oil pathways scale '
                 'affordably. IATA estimated in December 2025 that global SAF output reached just '
                 '1.9 million tonnes in 2025—only 0.6% of total jet fuel consumption—with growth '
                 'slowing to a projected 2.4 million tonnes (0.8%) in 2026 while costing 2x to 5x '
                 'fossil jet fuel. Progress means commercial alcohol-to-jet and power-to-liquid '
                 'e-SAF plants reaching multi-million-tonne output at costs low enough to meet '
                 'rising blending mandates without exhausting waste lipid supplies.',
  'existing_work': 'IATA SAF production tracking; LanzaJet Freedom Pines Fuels (first commercial '
                   'ethanol-to-jet plant in Soperton, Georgia); Twelve (e-SAF); EU ReFuelEU '
                   'Aviation mandates',
  'domain': 'Climate',
  'status': 'In Progress',
  'priority': 'High',
  'stage': 'Piloting',
  'progress': 20,
  'research_notes': [{'title': 'IATA reports SAF reached only 0.6% of global jet fuel in 2025 as '
                               'growth slows',
                      'note_type': 'Research Note',
                      'content': "IATA's December 2025 assessment estimated 2025 global SAF "
                                 'production at 1.9 million tonnes (0.6% of jet fuel demand), '
                                 'projected to slow in growth rate to 2.4 million tonnes (0.8%) in '
                                 '2026. IATA noted that SAF costs two to five times fossil jet '
                                 'fuel—adding an estimated $3.6 billion in industry fuel costs in '
                                 '2025—and warned that policy and supply gaps threaten upcoming '
                                 'e-SAF mandates.',
                      'source_url': 'https://www.iata.org/en/pressroom/2025-releases/2025-12-09-04/',
                      'author': 'International Air Transport Association (IATA)'},
                     {'title': "LanzaJet Freedom Pines achieves world's first commercial "
                               'ethanol-to-jet SAF production',
                      'note_type': 'Existing Work',
                      'content': 'On November 13, 2025, LanzaJet announced that its Freedom Pines '
                                 'Fuels plant in Soperton, Georgia reached full operation and '
                                 'produced ASTM on-spec jet fuel from ethanol at commercial '
                                 'scale—demonstrating the first non-oil-based renewable jet fuel '
                                 'pathway compatible with existing aircraft.',
                      'source_url': 'https://www.lanzajet.com/news-insights/lanzajet-makes-history',
                      'author': 'LanzaJet'},
                     {'title': 'High green-hydrogen and feedstock costs, weak long-term offtake '
                               'bankability, and slow plant financing stall advanced SAF.',
                      'note_type': 'Bottleneck',
                      'content': "ICCT's July 2025 industry assessment of advanced SAF barriers "
                                 'finds that non-HEFA pathways (alcohol-to-jet and power-to-liquid '
                                 'e-SAF) face steep production cost premiums over fossil jet fuel, '
                                 'limited sustainable feedstocks, high clean-electricity demand, '
                                 'and financing gaps due to uncertain long-term policy and offtake '
                                 'guarantees.',
                      'source_url': 'https://theicct.org/wp-content/uploads/2025/07/ID-373-%E2%80%93-SAF-barriers_report_final.pdf',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/b/b2/IBE-refueling-gua.jpg',
             'caption': 'Commercial airliner refueling on the tarmac (Wikimedia Commons, CC BY-SA '
                        '3.0).'}]},
 {'slug': 'restoring-heat-resilient-coral-reefs-at-scale-to-protect-coastal-communities',
  'title': 'Restoring heat-resilient coral reefs at scale to protect coastal communities and '
           'marine life',
  'description': 'Coral reefs shelter roughly a quarter of marine species and buffer hundreds of '
                 'millions of coastal residents from storm surges while supporting fisheries and '
                 'tourism, yet ocean heatwaves are bleaching reefs worldwide faster than natural '
                 'recovery. The US National Oceanic and Atmospheric Administration (NOAA) '
                 'reported in June 2026 that the fourth global coral bleaching '
                 "event (early 2023 to mid-2025) exposed 84% of the world's coral reef area "
                 'to bleaching-level heat stress. Mass bleaching was documented in at least '
                 '83 countries and territories. That 84% figure measures exposure to heat '
                 'stress, not coral death. '
                 'Progress means growing new coral at scale on land and in the ocean, breeding '
                 'coral that can handle hotter water, and using machines to plant it on reefs, '
                 'so restoration can rebuild large reef areas at a workable cost alongside '
                 'emissions reductions.',
  'existing_work': 'US National Oceanic and Atmospheric Administration (NOAA) Coral Reef Watch; '
                   'Australian Institute of Marine Science (AIMS) Reef Restoration and '
                   'Adaptation Program and its pilot deployments; Coral Vita land-based farms '
                   'that grow small pieces of coral',
  'domain': 'Climate',
  'status': 'In Progress',
  'priority': 'High',
  'stage': 'Piloting',
  'progress': 25,
  'research_notes': [{'title': "Fourth global coral bleaching event exposed 84% of the world's "
                               'reef area to bleaching-level heat stress',
                      'note_type': 'Research Note',
                      'content': 'In a June 2, 2026 update, the US National Oceanic and '
                                 'Atmospheric Administration (NOAA) confirmed that the fourth '
                                 'global coral bleaching event likely ended in mid-2025 after '
                                 '84% of global coral reef area across the Pacific, Atlantic, '
                                 'and Indian Oceans faced bleaching-level heat stress. Mass '
                                 'bleaching was documented in at least 83 countries and '
                                 'territories. The 84% figure measures exposure to heat stress, '
                                 'not coral death.',
                      'source_url': 'https://www.nesdis.noaa.gov/news/worlds-fourth-mass-coral-bleaching-event-likely-ended-2025',
                      'author': 'US National Oceanic and Atmospheric Administration (NOAA)'},
                     {'title': "Australia's Reef Restoration and Adaptation Program moves from "
                               'research into pilot deployments in 2026',
                      'note_type': 'Organization',
                      'content': 'The Reef Restoration and Adaptation Program (RRAP), led with the '
                                 'Australian Institute of Marine Science (AIMS), concluded its '
                                 'foundational R&D phase in 2026—including assisted evolution work '
                                 'on selectively bred coral hosts and heat-tolerant algal '
                                 'symbionts—and moved into the Reef Trust-funded Pilot Deployments '
                                 'Program.',
                      'source_url': 'https://www.aims.gov.au/research/reef-recovery/RRAP',
                      'author': 'Australian Institute of Marine Science (AIMS)'},
                     {'title': 'Coral Vita raises $8M+ Series A to scale land-based resilient '
                               'coral farming',
                      'note_type': 'Existing Work',
                      'content': 'In July 2025, Coral Vita, based in Freeport, Bahamas, raised over $8 '
                                 'million in Series A funding led by Builders Vision to expand '
                                 'commercial land-based coral farms that grow small pieces of '
                                 'coral and breed coral that can better handle heat.',
                      'source_url': 'https://www.globenewswire.com/news-release/2025/07/24/3121012/0/en/coral-vita-raises-8-million-in-series-a-funding-to-scale-global-coral-reef-restoration.html',
                      'author': 'Coral Vita / GlobeNewswire'},
                     {'title': 'Recurring marine heatwaves kill newly planted corals faster than '
                               'manual nurseries can scale, and most projects omit heat '
                               'resilience.',
                      'note_type': 'Bottleneck',
                      'content': 'A Global Change Biology roadmap on coral restoration resilience '
                                 '(Shaver et al., 2022) warns that while restoration efforts are '
                                 'proliferating, most programs still do not integrate climate '
                                 'resilience into coral and site selection, leaving newly planted '
                                 'corals vulnerable to recurring mass bleaching events.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC9545251/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/7/7e/FKNMS_-_coral_nursery_%2827367671414%29.jpg',
             'caption': 'Underwater coral nursery trees in Florida Keys National Marine Sanctuary '
                        '(Wikimedia Commons, public domain / NOAA).'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=mBsTna_l6qA',
             'caption': 'Coral Vita: Rebuilding Reefs & Helping Bahamians Recover From Hurricane '
                        'Dorian.'}]},
 {'slug': 'stopping-illegal-unreported-and-unregulated-fishing-with-satellite-tracking-and-ai',
  'title': 'Stopping illegal, unreported, and unregulated fishing with satellite tracking and AI',
  'description': 'Illegal, unreported, and unregulated (IUU) fishing depletes fish stocks, '
                 'undermines coastal livelihoods, and is linked to forced labor at sea, largely '
                 'because vessels switch off public transponders in remote waters; coastal '
                 'nations, legal fishers, and marine ecosystems benefit from continuous ocean '
                 'transparency. A landmark 2024 Nature study by Global Fishing Watch revealed that '
                 "75% of the world's industrial fishing vessels are hidden from public tracking "
                 'systems, though radar/optical satellites and AI platforms like Skylight and '
                 'Global Fishing Watch are now exposing dark fleets and supporting maritime '
                 'interdictions. Progress means near-real-time dark-vessel detection integrated '
                 'directly into national coast-guard and port-state enforcement workflows '
                 'worldwide.',
  'existing_work': 'Global Fishing Watch (public satellite-AI fishing map); Ai2 Skylight maritime '
                   'intelligence platform; September 2026 Ai2–Global Fishing Watch AI agents '
                   'partnership',
  'domain': 'Food',
  'status': 'In Progress',
  'priority': 'High',
  'stage': 'Scaling',
  'progress': 50,
  'research_notes': [{'title': 'Satellite AI study finds 75% of industrial fishing vessels are '
                               'hidden from public tracking',
                      'note_type': 'Paper',
                      'content': 'A January 2024 Nature study led by Global Fishing Watch combined '
                                 'satellite radar, optical imagery, and machine learning to map '
                                 'global industrial activity at sea, revealing that 75% of the '
                                 "world's industrial fishing vessels were not publicly tracked via "
                                 'AIS transponders.',
                      'source_url': 'https://globalfishingwatch.org/press-release/new-research-harnesses-ai-and-satellite-imagery-to-reveal-the-expanding-footprint-of-human-activity-at-sea/',
                      'author': 'Global Fishing Watch / Nature'},
                     {'title': 'Skylight 2025–2026 impact report logs 21+ interdictions and $915K+ '
                               'in fines',
                      'note_type': 'Existing Work',
                      'content': 'In its October 2026 Year in Review covering June 2025 through '
                                 "May 2026, Ai2's Skylight platform reported that government and "
                                 'conservation partners using its satellite-AI alerts interdicted '
                                 'over 21 vessels, collected more than $915,000 in fines, and '
                                 'seized over 6,000 kg of illegally caught fish.',
                      'source_url': 'https://www.skylight.global/news/impact-report-2025-2026',
                      'author': 'Skylight (Ai2)'},
                     {'title': 'Ai2 and Global Fishing Watch unite to deploy AI agents for ocean '
                               'monitoring',
                      'note_type': 'Organization',
                      'content': 'In September 2026, Ai2 (Skylight) and Global Fishing Watch '
                                 "announced a strategic partnership to integrate Skylight's vessel "
                                 'detection models and next-generation AI agents into open ocean '
                                 'monitoring tools with human oversight.',
                      'source_url': 'https://globalfishingwatch.org/press-release/ai2-and-global-fishing-watch-unite-to-bring-ai-agents-to-ocean-monitoring/',
                      'author': 'Global Fishing Watch / Ai2'},
                     {'title': 'Detection outpaces enforcement: distant-water fleets use high-seas '
                               'transshipment and weak flag-state rules to launder catches.',
                      'note_type': 'Bottleneck',
                      'content': 'A May 2026 systematic review in Frontiers in Ocean '
                                 'Sustainability highlights that at-sea transshipment beyond '
                                 'national jurisdictions lets fishing vessels remain at sea up to '
                                 '13.3 months (versus ~3 months otherwise), serving as the primary '
                                 'channel for IUU catch laundering ($10B–$23.5B/year in estimated '
                                 'losses) even when satellite monitoring flags suspicious '
                                 'behavior.',
                      'source_url': 'https://www.frontiersin.org/journals/ocean-sustainability/articles/10.3389/focsu.2026.1804530/full',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/4/44/Small_Fishing_Boat_In_North_Sea.jpg',
             'caption': 'Fishing vessel operating at sea in the North Sea (Wikimedia Commons, CC '
                        'BY 2.0).'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=DeNd7PplPk4',
             'caption': 'Global Fishing Watch: Introduction to Global Fishing Watch products.'}]},
 {'slug': 'preventing-maternal-deaths-from-postpartum-hemorrhage-with-heat-stable-drugs',
  'title': 'Preventing maternal deaths from postpartum hemorrhage with heat-stable drugs and '
           'calibrated drapes',
  'description': 'Postpartum hemorrhage (PPH)—severe bleeding within 24 hours of childbirth—is the '
                 'leading cause of maternal death globally, affecting an estimated 14 million '
                 'women and causing around 70,000 deaths each year, mostly in low- and '
                 'middle-income countries; mothers, newborns, and frontline midwives benefit '
                 'immediately from reliable early detection and treatment. Visual blood-loss '
                 'estimation misses severe bleeding, and standard oxytocin degrades without '
                 'cold-chain refrigeration, yet the WHO/University of Birmingham E-MOTIVE trial of '
                 'over 200,000 births proved that calibrated blood-collection drapes paired with a '
                 'rapid bundled treatment cut severe PPH, surgery, or death by 60%. Progress means '
                 'routine procurement and clinical adoption of calibrated drapes, the E-MOTIVE '
                 'treatment bundle, and heat-stable carbetocin across rural and low-resource '
                 'maternity wards.',
  'existing_work': 'WHO & University of Birmingham E-MOTIVE trial (NEJM 2023); WHO consolidated '
                   'PPH guidelines recommending heat-stable carbetocin where cold chain is '
                   'unreliable; WHO REACH Phase III trial',
  'domain': 'Health',
  'status': 'In Progress',
  'priority': 'High',
  'stage': 'Scaling',
  'progress': 45,
  'research_notes': [{'title': 'E-MOTIVE trial cuts severe postpartum bleeding, surgery, or '
                               'maternal death by 60%',
                      'note_type': 'Paper',
                      'content': 'Published in the New England Journal of Medicine in May 2023 and '
                                 'involving over 200,000 women across Kenya, Nigeria, South '
                                 'Africa, and Tanzania, the WHO/University of Birmingham E-MOTIVE '
                                 'trial found that early detection via a calibrated '
                                 'blood-collection drape combined with a simultaneous '
                                 'first-response treatment bundle reduced severe PPH, laparotomy, '
                                 'or maternal death from bleeding by 60%.',
                      'source_url': 'https://www.who.int/news/item/09-05-2023-lifesaving-solution-dramatically-reduces-severe-bleeding-after-childbirth',
                      'author': 'World Health Organization / University of Birmingham'},
                     {'title': 'WHO guidelines recommend heat-stable carbetocin where cold chain '
                               'cannot be guaranteed',
                      'note_type': 'Existing Work',
                      'content': 'Standard oxytocin requires 2–8°C refrigeration and frequently '
                                 "loses potency in warm, low-resource clinics. WHO's consolidated "
                                 'PPH guidelines recommend heat-stable carbetocin for preventing '
                                 'PPH in settings without reliable cold chains, while the '
                                 'international Phase III REACH trial is evaluating heat-stable '
                                 'carbetocin for PPH treatment across seven countries.',
                      'source_url': 'https://iris.who.int/server/api/core/bitstreams/88bf11a5-93b6-4d6b-bdaa-856b46c8ed3c/content',
                      'author': 'World Health Organization'},
                     {'title': 'Cold-chain failures degrade oxytocin in rural clinics while staff '
                               'shortages and supply gaps slow adoption of care bundles.',
                      'note_type': 'Bottleneck',
                      'content': 'A multi-country qualitative study across 51 health facilities in '
                                 'Ethiopia, India, and Myanmar (PMC6156023) found that unreliable '
                                 'cold-chain storage and limited provider awareness of oxytocin '
                                 'heat sensitivity compromise drug potency in low-resource birth '
                                 'settings, underscoring why heat-stable carbetocin supply and '
                                 'standardized clinical workflows remain hard to scale.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC6156023/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/0/01/US_Navy_midwife_checks_on_a_mom.jpg',
             'caption': 'Nurse midwife checking on a mother in a maternity care ward (Wikimedia '
                        'Commons, public domain).'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=bRKMk666yTM',
             'caption': 'PPH Community of Practice: New consolidated guidelines to prevent, '
                        'diagnose, and treat postpartum hemorrhage.'}]},
 {'slug': 'eliminating-malaria-with-next-generation-vaccines-and-vector-control',
  'title': 'Eliminating malaria with next-generation vaccines and vector control',
  'description': 'Malaria remains one of the deadliest preventable infectious diseases, '
                 'disproportionately killing young children in sub-Saharan Africa; children under '
                 'five, families in endemic regions, and strained health systems benefit massively '
                 "from durable transmission interruption. WHO's World Malaria Report 2026 "
                 'estimated 287 million cases and 634,000 deaths globally in 2025—73% of them '
                 'children under five—even as over 39 million doses of RTS,S and R21 vaccines have '
                 'reached 25 African countries with Gavi support. Progress means high multi-dose '
                 'coverage of affordable malaria vaccines paired with next-generation insecticide '
                 'nets, antimalarials overcoming artemisinin resistance, and rigorously governed '
                 'vector-control innovations such as gene drives.',
  'existing_work': 'WHO Global Malaria Programme; Gavi malaria vaccine rollout (RTS,S and '
                   'R21/Matrix-M across 25 African countries); Target Malaria gene-drive mosquito '
                   'research',
  'domain': 'Health',
  'status': 'In Progress',
  'priority': 'High',
  'stage': 'Scaling',
  'progress': 40,
  'research_notes': [{'title': 'WHO World Malaria Report 2026 estimates 287M cases and 634,000 '
                               'deaths in 2025',
                      'note_type': 'Research Note',
                      'content': "Released December 9, 2026, WHO's World Malaria Report 2026 "
                                 'estimated 287 million malaria cases and 634,000 deaths globally '
                                 'in 2025, with children under age five accounting for 464,000 '
                                 'deaths (73%). WHO warned that conflicts, extreme weather, '
                                 'biological threats including drug and insecticide resistance, '
                                 'and persistent financing gaps are slowing or reversing gains.',
                      'source_url': 'https://www.who.int/news/item/09-12-2026-malaria-gains-under-pressure-as-disease-changes-and-progress-slows',
                      'author': 'World Health Organization'},
                     {'title': '25 African countries introduce routine malaria vaccination with '
                               'Gavi support',
                      'note_type': 'Existing Work',
                      'content': 'As of January 28, 2026, 25 malaria-endemic countries in Africa '
                                 'had introduced malaria vaccines (RTS,S and R21) into routine '
                                 'childhood immunization programs with Gavi support, with over 39 '
                                 'million doses delivered. WHO estimates the vaccines save '
                                 'approximately one life for every 200 children vaccinated, though '
                                 'sustained financing is needed to maintain four-dose completion.',
                      'source_url': 'https://www.gavi.org/our-work/vaccine-portfolio/malaria',
                      'author': 'Gavi, the Vaccine Alliance'},
                     {'title': 'Target Malaria develops gene-drive mosquitoes to suppress malaria '
                               'transmission',
                      'note_type': 'Organization',
                      'content': 'The non-profit research consortium Target Malaria is developing '
                                 'genetic gene-drive approaches aimed at reducing populations of '
                                 'Anopheles mosquitoes that transmit malaria. The work remains in '
                                 'research and regulatory-engagement stages, requiring biosafety '
                                 'evaluation and community consent before any field deployment.',
                      'source_url': 'https://targetmalaria.org/what-we-do/faq/',
                      'author': 'Target Malaria'},
                     {'title': 'Widespread insecticide resistance in African malaria vectors and '
                               'persistent funding gaps erode gains from bed nets and vaccines.',
                      'note_type': 'Bottleneck',
                      'content': 'A 2026 global review marking World Malaria Day (PMC13110362) '
                                 'notes that insecticide resistance is now widespread across '
                                 'Anopheles gambiae s.l. and An. funestus in Africa—blunting '
                                 'pyrethroid bed nets and indoor spraying—while partial vaccine '
                                 'efficacy, multi-dose delivery demands, and constrained program '
                                 'financing stall elimination.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC13110362/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/4/46/Anopheles_gambiae_mosquito_feeding_1354.p_lores.jpg',
             'caption': 'Anopheles gambiae mosquito, primary vector of malaria in sub-Saharan '
                        'Africa (Wikimedia Commons, public domain / CDC).'}]},
 {'slug': 'lowering-the-energy-and-brine-footprint-of-seawater-desalination',
  'title': 'Lowering the energy and brine footprint of seawater desalination',
  'description': 'Arid coastal cities increasingly rely on seawater desalination for drinking '
                 'water, yet conventional plants are energy-intensive and discharge roughly 1.5 '
                 'liters of hypersaline brine for every liter of freshwater produced, threatening '
                 'marine ecosystems; water-stressed coastal populations and marine habitats '
                 'benefit from cleaner, lower-energy desalination. IEA noted in March 2026 that '
                 'desalination accounts for up to 15% of total final energy consumption in heavily '
                 'reliant nations while shifting rapidly from thermal plants toward electrified '
                 'reverse osmosis, and new approaches such as deep-sea subsea reverse osmosis and '
                 'zero-liquid-discharge brine valorization are entering pilots. Progress means '
                 'renewable-powered desalination with substantially lower specific energy '
                 'consumption and safe brine dispersion or mineral recovery at competitive water '
                 'costs.',
  'existing_work': 'IEA water-energy nexus tracking; UNU-INWEH global desalination brine '
                   'assessment; OceanWell deep-sea reverse osmosis pods (Las Virgenes Municipal '
                   'Water District pilot); Nature Reviews Clean Technology zero-liquid-discharge '
                   'research',
  'domain': 'Water & Sanitation',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Piloting',
  'progress': 35,
  'research_notes': [{'title': 'IEA tracks shift from thermal to electrified desalination as water '
                               'stress rises',
                      'note_type': 'Research Note',
                      'content': 'In a March 2026 commentary, the International Energy Agency '
                                 'reported that desalination consumes anywhere from under 0.1% to '
                                 'as much as 15% of total final energy consumption in heavily '
                                 'reliant countries. Electrified reverse osmosis is steadily '
                                 'replacing fossil-fueled thermal plants, opening a path to pair '
                                 'desalination with variable renewable electricity.',
                      'source_url': 'https://www.iea.org/commentaries/wired-for-water-how-electrification-is-transforming-desalination',
                      'author': 'International Energy Agency (IEA)'},
                     {'title': 'OceanWell pilots subsea reverse osmosis to cut pumping energy and '
                               'neutralize brine',
                      'note_type': 'Existing Work',
                      'content': 'OceanWell is developing modular subsea reverse osmosis pods '
                                 'placed at ocean depths of ~400 meters, using natural hydrostatic '
                                 'water pressure to reduce pumping energy and dispersing '
                                 'lower-salinity brine directly into deep ocean currents rather '
                                 'than concentrated coastal outfalls.',
                      'source_url': 'https://www.oceanwellwater.com/news/brine-management-innovations-how-oceanwell-neutralizes-desalination-waste',
                      'author': 'OceanWell'},
                     {'title': 'UNU-INWEH global assessment finds desalination produces ~142M '
                               'm³/day of brine vs. ~95M m³/day of freshwater (~1.5x)',
                      'note_type': 'Paper',
                      'content': 'Jones et al. (2019, UNU-INWEH, Science of the Total Environment, '
                                 'PMID 30677901) synthesized data across 15,906 operational '
                                 'desalination plants worldwide and estimated ~95 million m³/day '
                                 'of desalinated water alongside ~142 million m³/day of '
                                 'hypersaline brine—roughly 1.5 liters of brine per liter of '
                                 'freshwater, about 50% higher than earlier estimates, with Saudi '
                                 'Arabia, UAE, Kuwait, and Qatar generating 55% of global brine.',
                      'source_url': 'https://pubmed.ncbi.nlm.nih.gov/30677901/',
                      'author': 'Jones et al. / UNU-INWEH (PubMed 30677901)'},
                     {'title': 'Zero-liquid-discharge brine treatment sharply raises energy demand '
                               'and water cost, while ocean outfall harms marine ecosystems.',
                      'note_type': 'Bottleneck',
                      'content': 'Modeling of electrified solar zero-liquid-discharge (ZLD) '
                                 'systems (PMC11375782) highlights the core trade-off blocking '
                                 'clean desalination: conventional brine disposal damages local '
                                 'ecosystems and wastes recoverable minerals, yet full ZLD '
                                 'substantially increases plant energy consumption, carbon '
                                 'footprint, and levelized cost of water unless paired with cheap '
                                 'renewable power.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC11375782/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/d/d5/Reverse_osmosis_desalination_plant.JPG',
             'caption': 'Reverse osmosis membrane hall inside the El Prat seawater desalination '
                        'plant near Barcelona (Wikimedia Commons, CC BY-SA 3.0).'}]},
 {'slug': 'screening-young-children-early-for-dyslexia-and-reading-difficulties-at-scale',
  'title': 'Screening young children early for dyslexia and reading difficulties at school scale',
  'description': 'Dyslexia affects up to 10% of the population worldwide, yet most children are '
                 'only identified after years of falling behind in reading, when remediation is '
                 'slower and more emotionally costly; young students, families, and early-grade '
                 'teachers globally benefit hugely when risk is caught before reading failure sets '
                 'in. While most U.S. states mandate K–3 literacy screening, routine '
                 'primary-school screening is still not standard across the UK and much of Europe, '
                 'and a 2025 international review of school-based screeners found wide variation '
                 'in tools, definitions, and diagnostic accuracy—mirroring U.S. survey evidence of '
                 'uneven training and follow-up intervention. Progress means validated, low-burden '
                 'early screeners adapted across languages and school systems worldwide and '
                 'directly linked to evidence-based reading instruction.',
  'existing_work': 'International school-based screening evaluations (Imperial College London / '
                   'Frontiers in Public Health 2025 review); European Dyslexia Association '
                   'cross-country mapping (June 2025); British Dyslexia Association UK '
                   "primary-school screening advocacy; Boston Children's Hospital EarlyBird tablet "
                   'pre-reading screener; U.S. state universal K–3 literacy screening mandates '
                   '(including Massachusetts Student Literacy Act, June 2026)',
  'domain': 'Education',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Piloting',
  'progress': 40,
  'research_notes': [{'title': 'Survey across 39 U.S. states finds wide variability in universal '
                               'literacy screening',
                      'note_type': 'Paper',
                      'content': 'A peer-reviewed survey of 251 K–3 educators across 39 U.S. '
                                 "states ('(Not so) universal literacy screening') found that "
                                 'despite widespread state mandates, schools exhibit substantial '
                                 'variability in screener selection, administration fidelity, '
                                 'educator training, scoring accuracy, and whether screening '
                                 'results actually trigger targeted reading intervention.',
                      'source_url': 'https://pubmed.ncbi.nlm.nih.gov/41152665/',
                      'author': 'PubMed (PMID 41152665)'},
                     {'title': "Boston Children's EarlyBird uses tablet gameplay to flag dyslexia "
                               'risk pre-reading',
                      'note_type': 'Existing Work',
                      'content': "Developed at Boston Children's Hospital, the EarlyBird "
                                 'tablet-based assessment uses game play to identify children at '
                                 'risk for dyslexia and reading difficulties before formal reading '
                                 "instruction begins, aiming to close the 'dyslexia paradox' where "
                                 'diagnosis traditionally waits until third grade or later.',
                      'source_url': 'https://answers.childrenshospital.org/earlybird-dyslexia/',
                      'author': "Boston Children's Hospital"},
                     {'title': 'Massachusetts enacts Student Literacy Act in June 2026 to mandate '
                               'evidence-based K–3 curricula',
                      'note_type': 'Existing Work',
                      'content': 'In June 2026, Massachusetts enacted the Student Literacy Act '
                                 'requiring every school district to adopt high-quality K–3 '
                                 'literacy curricula grounded in evidence-based instruction, '
                                 'pairing screening mandates with curriculum alignment.',
                      'source_url': 'https://www.doe.mass.edu/instruction/student-literacy-act/default.html',
                      'author': 'Massachusetts Department of Elementary and Secondary Education'},
                     {'title': 'Routine primary-school dyslexia screening remains non-standard in '
                               'the UK and uneven across Europe',
                      'note_type': 'Research Note',
                      'content': 'The British Dyslexia Association reports that dyslexia screening '
                                 'is not routinely undertaken across mainstream UK primary '
                                 'schools, in contrast to U.S. state mandates; similarly, the '
                                 "European Dyslexia Association's June 2025 cross-country mapping "
                                 'documents wide disparities across European school systems in '
                                 'early identification policies and classroom support.',
                      'source_url': 'https://www.bdadyslexia.org.uk/news/asking-the-question-screening-in-primary-schools',
                      'author': 'British Dyslexia Association'},
                     {'title': 'European Dyslexia Association maps wide cross-country gaps in '
                               'early dyslexia identification across Europe (June 2025)',
                      'note_type': 'Organization',
                      'content': "In its June 2025 'Mapping Dyslexia Across Europe' report, the "
                                 'European Dyslexia Association surveys national policies, '
                                 'screening practices, and teacher training across European '
                                 'countries, highlighting major gaps between early-identification '
                                 'goals and consistent school-level implementation.',
                      'source_url': 'https://eda-info.eu/blog/wp-content/uploads/2025/06/EDA-Mapping-Dyslexia-Across-Europe-June-2025-P-Soderberg.pdf',
                      'author': 'European Dyslexia Association'},
                     {'title': 'Worldwide school screening uses inconsistent definitions and 17+ '
                               'disparate tools, with weak links to targeted reading intervention.',
                      'note_type': 'Bottleneck',
                      'content': 'An October 2025 international narrative review in Frontiers in '
                                 'Public Health (Bakhti et al., Imperial College London, '
                                 'PMC12591040) examined global school-based dyslexia screening '
                                 'studies for ages 4–16 and found 17 different screening tools '
                                 'with inconsistent definitions and variable '
                                 'sensitivity/specificity, concluding that stronger '
                                 'researcher-educator alignment and staged screening tied to '
                                 'intervention are still missing.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC12591040/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/9/98/A_child_reading_a_book_by_Pratham_Books_-_Flickr_-_Pratham_Books.jpg',
             'caption': 'Young child reading an early literacy book (Wikimedia Commons, CC BY 2.0 '
                        '/ Pratham Books).'}]},
 {'slug': 'electrifying-industrial-process-heat-with-thermal-batteries-and-high-temperature-heat-pumps',
  'title': 'Electrifying industrial process heat with thermal batteries and high-temperature heat '
           'pumps',
  'description': 'Manufacturing sectors such as food processing, chemicals, paper, and metals rely '
                 'on fossil-fuel boilers and furnaces for continuous process steam and '
                 'high-temperature heat, driving a large share of global industrial emissions. '
                 "Thermal energy storage ('thermal batteries') from companies like Rondo Energy "
                 'and Antora Energy charge on low-cost intermittent renewable electricity and '
                 'deliver 24/7 high-temperature heat and steam, with commercial-scale deployments '
                 'entering operation in 2025–2026. Progress means industrial facilities across '
                 'low-, medium-, and high-temperature processes replacing coal and gas boilers '
                 'with electrified heat systems at competitive operating cost without disrupting '
                 'plant uptime.',
  'existing_work': 'Rondo Energy (100 MWh commercial Heat Battery delivering 24-hour steam from '
                   'solar in California, Oct 2025); Antora Energy & POET (5 GWh thermal battery '
                   'commercial deployment, May 2026); IEA Renewables for Industry & '
                   'electrification analyses',
  'domain': 'Energy',
  'status': 'In Progress',
  'priority': 'High',
  'stage': 'Piloting',
  'progress': 30,
  'research_notes': [{'title': 'Rondo Energy starts commercial operation of 100 MWh industrial '
                               'heat battery in California',
                      'note_type': 'Existing Work',
                      'content': 'On October 16, 2025, Rondo Energy announced commercial operation '
                                 'of a 100 MWh Rondo Heat Battery powered exclusively by on-site '
                                 'solar PV, delivering continuous 24-hour high-pressure industrial '
                                 'steam to a fuel production facility in California.',
                      'source_url': 'https://www.rondo.com/news-press/rondo-powers-up-worlds-largest-industrial-heat-battery',
                      'author': 'Rondo Energy'},
                     {'title': 'Antora Energy and POET commission commercial thermal battery '
                               'system',
                      'note_type': 'Existing Work',
                      'content': 'In May 2026, Antora Energy and bioethanol producer POET '
                                 'commissioned a commercial thermal battery installation, '
                                 'demonstrating modular carbon-block thermal storage for '
                                 'continuous industrial process heat.',
                      'source_url': 'https://www.power-technology.com/news/antora-poet-commission-thermal-battery/',
                      'author': 'Power Technology / Antora Energy'},
                     {'title': 'IEA analyzes cost competitiveness of electrifying factory process '
                               'heat',
                      'note_type': 'Research Note',
                      'content': 'In a December 2025 analysis, the IEA examined low-temperature '
                                 'industrial heat electrification and highlighted that '
                                 'electricity-to-gas price ratios, capital costs, and factory '
                                 'integration constraints strongly determine whether heat pumps '
                                 'and thermal storage beat gas boilers.',
                      'source_url': 'https://www.iea.org/commentaries/can-low-temperature-heat-in-factories-be-electrified-competitively',
                      'author': 'International Energy Agency (IEA)'},
                     {'title': 'High upfront capex, unfavorable electricity-to-gas price ratios, '
                               'and plant integration downtime slow industrial heat '
                               'electrification.',
                      'note_type': 'Bottleneck',
                      'content': "According to the IEA's December 2025 industrial heat analysis, "
                                 'low-emissions electric heat options often cost more upfront than '
                                 'fossil boilers, face higher operating costs where electricity '
                                 'prices exceed natural gas, and require complex retrofits into '
                                 'continuous factory steam systems.',
                      'source_url': 'https://www.iea.org/commentaries/can-low-temperature-heat-in-factories-be-electrified-competitively',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://images.prismic.io/rondo/aPfs-rpReVYa3ivb_100MWhNowInService.jpeg?auto=format,compress&rect=0,371,3302,1734&w=2400&h=1260',
             'caption': "Rondo Energy's 100 MWh commercial industrial Heat Battery delivering "
                        'continuous steam from solar power (Rondo Energy press photo, Oct '
                        '2025).'}]},
 {'slug': 'preventing-deaths-and-disability-from-snakebite-envenoming-with-recombinant-and-ai-designed-antivenoms',
  'title': 'Preventing deaths and disability from snakebite envenoming with recombinant and '
           'AI-designed antivenoms',
  'description': 'Venomous snakebites kill over 100,000 people each year and leave roughly 300,000 '
                 'more with permanent disabilities such as amputations, disproportionately harming '
                 'rural agricultural workers and children in South Asia and sub-Saharan Africa. '
                 'Conventional antivenoms rely on century-old horse or sheep plasma immunization, '
                 'which is expensive, species-specific, prone to severe allergic reactions, and '
                 'dependent on cold-chain storage. Progress means heat-stable, broadly '
                 'neutralizing recombinant antibodies and AI-designed miniproteins manufactured '
                 'cheaply at scale via microbial fermentation so rural clinics can stock safe, '
                 'affordable treatments.',
  'existing_work': 'University of Washington Institute for Protein Design & DTU (de novo '
                   'AI-designed proteins neutralizing lethal cobra/elapid toxins, Nature Jan '
                   '2025); WHO Snakebite Envenoming Strategy & Target Product Profiles',
  'domain': 'Health',
  'status': 'In Progress',
  'priority': 'High',
  'stage': 'Researching',
  'progress': 20,
  'research_notes': [{'title': 'AI-designed de novo proteins neutralize lethal snake venom toxins '
                               'in Nature (Jan 2025)',
                      'note_type': 'Paper',
                      'content': 'In January 2025, researchers from the University of Washington '
                                 'Institute for Protein Design and the Technical University of '
                                 'Denmark published in Nature that computationally designed '
                                 'proteins neutralized lethal three-finger toxins from elapid '
                                 'venoms in mice, offering a path toward heat-stable, low-cost, '
                                 'fermentation-made antivenoms.',
                      'source_url': 'https://www.nature.com/articles/s41586-024-08393-x',
                      'author': 'Vázquez Torres et al., Nature'},
                     {'title': 'Institute for Protein Design summary on neutralizing deadly snake '
                               'toxins',
                      'note_type': 'Research Note',
                      'content': 'The UW Institute for Protein Design highlights WHO estimates of '
                                 'over 100,000 deaths and 300,000 severe injuries annually from '
                                 'snakebites, noting that AI-generated toxin binders avoid animal '
                                 'immunization, reduce side-effect risks, and can be produced in '
                                 'bacteria at lower cost.',
                      'source_url': 'https://www.ipd.uw.edu/2025/01/neutralizing-deadly-snake-toxins/',
                      'author': 'UW Institute for Protein Design'},
                     {'title': 'DTU reports on AI-designed proteins neutralizing snake toxins',
                      'note_type': 'Organization',
                      'content': 'The Technical University of Denmark (DTU) Tropical Pharmacology '
                                 'Lab is co-leading development of recombinant and AI-designed '
                                 'antivenoms aimed at replacing animal-derived plasma products '
                                 'with standardized, scalable therapeutics.',
                      'source_url': 'https://www.dtu.dk/english/newsarchive/2025/01/ai-designed-proteins-neutralise-snake-toxins',
                      'author': 'Technical University of Denmark (DTU)'},
                     {'title': 'Fragmented low-income markets, cold-chain dependence, and complex '
                               'multi-toxin venoms stall clinical translation and rural antivenom '
                               'access.',
                      'note_type': 'Bottleneck',
                      'content': 'A multidisciplinary analysis in PMC highlights that antivenom '
                                 'markets in developing countries suffer from low commercial '
                                 'profitability, weak regulatory oversight, cold-chain '
                                 'distribution barriers, and the need to neutralize diverse '
                                 'regional venom cocktails before reaching rural clinics.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC8578041/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://www.ipd.uw.edu/wp-content/uploads/2025/01/SVT-in-lab-3-e1737049836393.jpeg',
             'caption': 'Susana Vázquez Torres holding a molecular protein model at the University '
                        'of Washington Institute for Protein Design (Jan 2025).'}]},
 {'slug': 'replacing-lead-drinking-water-pipes-faster-with-predictive-mapping-and-lower-cost-removal',
  'title': 'Replacing lead drinking water pipes faster with predictive mapping and lower-cost '
           'removal',
  'description': 'Millions of older homes still receive drinking water through underground lead '
                 'service lines, exposing children and families to neurotoxic lead with no safe '
                 "blood level. Under the U.S. EPA's October 2024 Lead and Copper Rule Improvements "
                 '(LCRI), most water utilities must identify and replace lead lines within 10 '
                 'years, yet utilities often lack reliable historical records of which buried '
                 'pipes contain lead. Progress means combining machine-learning predictive mapping '
                 'with low-cost verification and trenchless full-line replacement so cities '
                 'eliminate lead pipes equitably without wasting billions on unnecessary '
                 'excavations.',
  'existing_work': 'U.S. EPA Final Lead and Copper Rule Improvements (Oct 2024) & EPA Predictive '
                   'Modeling for LSL Identification Research (Mar 2025); BlueConduit & municipal '
                   'ML lead-pipe inventories; NRDC cost-reduction analyses',
  'domain': 'Water & Sanitation',
  'status': 'In Progress',
  'priority': 'High',
  'stage': 'Scaling',
  'progress': 35,
  'research_notes': [{'title': 'U.S. EPA finalizes Lead and Copper Rule Improvements (LCRI) '
                               'requiring 10-year replacement',
                      'note_type': 'Research Note',
                      'content': 'Published in the Federal Register on October 30, 2024 (89 FR '
                                 "86418), the U.S. EPA's Final Lead and Copper Rule Improvements "
                                 'requires most U.S. public water systems to identify unknown '
                                 'service line materials and replace lead service lines within 10 '
                                 'years.',
                      'source_url': 'https://www.federalregister.gov/documents/2024/10/30/2024-23549/national-primary-drinking-water-regulations-for-lead-and-copper-improvements-lcri',
                      'author': 'U.S. EPA / Federal Register'},
                     {'title': 'EPA publishes research on predictive modeling for lead service '
                               'line identification (Mar 2025)',
                      'note_type': 'Research Note',
                      'content': 'In March 2025, the U.S. EPA Office of Research and Development '
                                 'published guidance on using statistical and machine-learning '
                                 'predictive models to prioritize inspections and focus '
                                 'replacement budgets on neighborhoods with the highest '
                                 'probability of buried lead lines.',
                      'source_url': 'https://www.epa.gov/system/files/documents/2025-03/lsl-predictive-modeling_two-pager_032025-508.pdf',
                      'author': 'U.S. EPA ORD'},
                     {'title': 'Peer-reviewed review of lead service line identification '
                               'strategies (AWWA Water Science)',
                      'note_type': 'Paper',
                      'content': 'EPA researchers reviewed physical, water-quality, '
                                 'historical-record, and predictive approaches to identifying '
                                 'buried lead service lines, showing that incomplete municipal '
                                 'records remain a primary driver of unnecessary excavation costs.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC11152035/',
                      'author': 'Hensley et al., AWWA Water Science'},
                     {'title': 'Incomplete buried-pipe records, high per-home excavation costs, '
                               'and split public-private ownership delay full lead line '
                               'replacement.',
                      'note_type': 'Bottleneck',
                      'content': "Safe Water Engineering's February 2024 cost analysis (funded by "
                                 "NRDC) and EPA's identification review show that incomplete "
                                 'municipal service-line records, substantial construction and '
                                 'restoration costs per replacement, and homeowner-side legal, '
                                 'consent, and payment hurdles slow full lead service line '
                                 'replacements.',
                      'source_url': 'https://www.nrdc.org/sites/default/files/2024-08/lslr-costs-strategies-reducing-them.pdf',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/a/ae/DC_WASA_lead_water_main_-_cropped.jpg',
             'caption': 'Excavation and replacement of a buried lead drinking water line in '
                        'Washington, D.C. (Wikimedia Commons, CC BY 2.0).'}]},
 {'slug': 'cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits',
  'title': 'Cutting road traffic deaths in low- and middle-income countries with artificial '
           'intelligence (AI) road-safety audits',
  'description': 'Road crashes killed 1.16 million people in 2025, the World Health Organization '
                 '(WHO) reported in July 2026. The global road death '
                 'rate fell 21% from 2011 to 2025. Road crashes remain the leading cause of death '
                 'for children and young adults aged 5–29, with over 90% of '
                 'fatalities occurring in low- and middle-income countries. Road-safety tools from '
                 'the International Road Assessment Programme (iRAP) use artificial intelligence, '
                 'cameras, and sensors to rate how safe roads are and to pinpoint fixes such as '
                 'pedestrian crossings, medians, and safe speeds. Progress means national and city '
                 'road agencies routinely checking road safety and fixing dangerous roads in every '
                 'road investment cycle.',
  'existing_work': 'The International Road Assessment Programme (iRAP) uses artificial intelligence, '
                   'cameras, and sensors to rate how safe roads are in more than 100 countries; '
                   'WHO road-safety reporting, including '
                   'that road crashes killed 1.16 million people in 2025 (WHO, July 2026) and '
                   'that the global road death rate fell 21% from 2011 to 2025, plus WHO\'s '
                   'Save LIVES package of proven road-safety measures',
  'domain': 'Infrastructure',
  'status': 'In Progress',
  'priority': 'High',
  'stage': 'Scaling',
  'progress': 35,
  'research_notes': [{'title': 'The International Road Assessment Programme uses cameras and '
                               'sensors to rate road safety across global networks',
                      'note_type': 'Organization',
                      'content': 'The International Road Assessment Programme (iRAP) uses '
                                 'artificial intelligence, cameras, and sensors to record road '
                                 'features and rate how safe roads are. Its tools have supported '
                                 'assessments across more than 1.3 million km of roads in over '
                                 '100 countries.',
                      'source_url': 'https://irap.org/airap/',
                      'author': 'International Road Assessment Programme (iRAP)'},
                     {'title': 'Road Assessment Programme analysis links safer road design and '
                               'speed management to fewer deaths',
                      'note_type': 'Research Note',
                      'content': 'The International Road Assessment Programme (iRAP) highlights '
                                 'that proven low-cost engineering '
                                 'interventions—such as sidewalks, safe crossings, traffic '
                                 'calming, and roadside barriers—consistently deliver high '
                                 'benefit-to-cost ratios when guided by road-safety ratings.',
                      'source_url': 'https://irap.org/global-status-report-underlines-need-for-investment-in-safe-roads-and-speeds/',
                      'author': 'International Road Assessment Programme (iRAP)'},
                     {'title': 'In low- and middle-income countries, road safety audit '
                               'recommendations are not always implemented, and audits rarely '
                               'cover domestically funded roads.',
                      'note_type': 'Bottleneck',
                      'content': 'The 2018 Practical Guide for Road Safety Auditors and '
                                 'Inspectors, prepared with PIARC support, says there is little '
                                 'systematic application or acceptance of road safety audits in '
                                 'low- and middle-income countries. Audits that are done are '
                                 'mostly required by international financial institutions and '
                                 'cover only about 5% of the road network. Even when those audits '
                                 'happen, road authorities do not always implement the '
                                 'recommendations, and audits are usually not done at all on the '
                                 'roughly 95% of the network funded domestically.',
                      'source_url': 'https://sarsa.net/wp-content/uploads/2020/03/Practical-Guide-for-Road-Safety-Auditors-and-Inspectors-EN.pdf',
                      'author': 'Human Progress Lab'},
                     {'title': 'Additional source for this problem',
                      'note_type': 'Research Note',
                      'content': 'https://www.globalroadsafetyfacility.org/sites/default/files/2026-10/Road_Safety_Mngt_Guidelines_092326-V7-Final-web.pdf',
                      'source_url': 'https://www.globalroadsafetyfacility.org/sites/default/files/2026-10/Road_Safety_Mngt_Guidelines_092326-V7-Final-web.pdf',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://irap.org/wp-content/uploads/2026/04/Status-Report-image.png',
             'caption': "Illustration of a city street accompanying the International Road "
                        "Assessment Programme's coverage of the World Health Organization "
                        'Global Status Report on Road Safety.'}]},
 {'slug': 'replacing-pfas-forever-chemicals-in-textiles-coatings-and-food-packaging-with-fluorine-free-materials',
  'title': 'Replacing PFAS forever chemicals in textiles, coatings, and food packaging with '
           'fluorine-free materials',
  'description': 'Per- and polyfluoroalkyl substances (PFAS) are prized for grease-, water-, and '
                 'stain-resistance in food packaging, outdoor textiles, and industrial coatings, '
                 'but persist indefinitely in ecosystems and human bloodstreams. While downstream '
                 'water treatment tackles existing contamination, eliminating new PFAS emissions '
                 'requires drop-in bio-based and fluorine-free barrier chemistries that match '
                 'durability and grease resistance at commercial scale. Progress means '
                 'manufacturers across packaging, apparel, and coatings switching to safe, '
                 'non-persistent, fluorine-free materials without sacrificing product performance '
                 'or affordability.',
  'existing_work': 'EU Horizon ZeroF Project (VTT-coordinated 12-partner consortium developing '
                   'safe PFAS-free coatings for food packaging and textiles); Kemira & Bluepha '
                   '(bio-based PHA barrier coatings); Impermea & INX International; OECD PFAS '
                   'alternatives reports',
  'domain': 'Materials',
  'status': 'In Progress',
  'priority': 'High',
  'stage': 'Piloting',
  'progress': 40,
  'research_notes': [{'title': 'EU Horizon ZeroF project develops safe fluorine-free coatings for '
                               'packaging and textiles',
                      'note_type': 'Existing Work',
                      'content': "Coordinated by Finland's VTT with 12 research and industry "
                                 'partners across nine countries, the EU-funded ZeroF project is '
                                 'developing safe-and-sustainable-by-design PFAS-free barrier '
                                 'coatings for food packaging and upholstery textiles ahead of '
                                 'tightening EU restrictions.',
                      'source_url': 'https://cordis.europa.eu/article/id/457676-beyond-pfas-safer-coatings-for-eu-consumer-products',
                      'author': 'European Commission / CORDIS'},
                     {'title': 'Industry response to PFAS regulations accelerates fiber-based '
                               'packaging transition (2025)',
                      'note_type': 'Paper',
                      'content': 'A 2025 review in Resources, Conservation and Recycling documents '
                                 'how regulatory bans in paper packaging, hygiene, and textiles '
                                 'are driving adoption of bio-based waxes, cellulose nanofibers, '
                                 'and silicon-free barriers, while highlighting supply-chain '
                                 'reformulation hurdles.',
                      'source_url': 'https://doi.org/10.1016/j.resconrec.2025.108428',
                      'author': 'Resources, Conservation and Recycling'},
                     {'title': 'Comprehensive overview of PFAS alternatives across multiple '
                               'industrial uses (ES&T 2025)',
                      'note_type': 'Paper',
                      'content': 'A 2025 Environmental Science & Technology review maps '
                                 'fluorine-free substitutes across food-contact paper, textiles, '
                                 'and coatings, evaluating both functional parity and the risk of '
                                 'regrettable substitutions.',
                      'source_url': 'https://pubs.acs.org/esthag/article/59/4/2031/3661483/An-Overview-of-Potential-Alternatives-for-the',
                      'author': 'Environmental Science & Technology'},
                     {'title': 'Matching PFAS oil/grease repellency, wash durability, and low '
                               'coating cost without regrettable substitutes remains difficult.',
                      'note_type': 'Bottleneck',
                      'content': 'OECD assessments of PFAS alternatives in coatings and paper '
                                 'packaging show that while water repellency is often achievable '
                                 'without fluorine, matching hot-oil resistance, chemical '
                                 'durability, and unit cost at industrial line speeds remains a '
                                 'core barrier.',
                      'source_url': 'https://www.oecd.org/content/dam/oecd/en/publications/reports/2022/10/per-and-polyfluoroalkyl-substances-and-alternatives-in-coatings-paints-and-varnishes-cpvs-report-on-the-commercial-availability-and-current-uses_64900e1b/6745457d-en.pdf',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://cordis.europa.eu/docs/article/images/2025-03/457676.jpg',
             'caption': "Letter blocks spelling 'PFAS' illustrating the European Commission CORDIS "
                        'ZeroF project on fluorine-free barrier coatings.'}]},
 {'slug': 'replacing-wild-caught-fishmeal-in-aquaculture-with-insect-algal-and-microbial-feed-proteins',
  'title': 'Replacing wild-caught fishmeal in aquaculture with insect, algal, and microbial feed '
           'proteins',
  'description': 'Aquaculture now supplies more than half of the seafood humans eat, yet farmed '
                 'fish and shrimp remain the largest global consumers of wild-caught forage fish '
                 'converted into fishmeal and fish oil, straining marine food webs and coastal '
                 'food security. Novel feed ingredients—including microalgae rich in omega-3 fatty '
                 'acids, black soldier fly larvae raised on organic byproducts, and single-cell '
                 'microbial proteins—can decouple seafood farming from wild-capture limits. '
                 'Progress means novel aquafeed ingredients scaling to millions of tons at price '
                 'parity with marine fishmeal and fish oil while maintaining fish health and '
                 'nutritional quality.',
  'existing_work': 'Global Seafood Alliance & feed industry trials (algal omega-3 oils and insect '
                   'meals in salmon/tilapia); FAO responsible fishmeal and insect-meal aquafeed '
                   'reviews; EU Algae Initiative (2026); academic circular aquafeed research',
  'domain': 'Food',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Piloting',
  'progress': 35,
  'research_notes': [{'title': 'Responsible Seafood Advocate: novel aquafeed alternatives work but '
                               'lack commercial scale (Aug 2025)',
                      'note_type': 'Research Note',
                      'content': 'An August 2025 Global Seafood Alliance report notes that while '
                                 'salmon producers have reduced fishmeal and fish oil inclusion, '
                                 'alternative ingredients such as microalgae and insect meals '
                                 'still lack the production volume and cost competitiveness needed '
                                 'to replace marine inputs industry-wide.',
                      'source_url': 'https://www.globalseafood.org/advocate/fishmeal-and-fish-oil-alternatives-are-here-but-a-greater-scale-is-needed-for-true-impact/',
                      'author': 'Global Seafood Alliance'},
                     {'title': "FAO documents aquaculture's role as primary consumer of global "
                               'fishmeal and fish oil',
                      'note_type': 'Research Note',
                      'content': "FAO's analysis of responsible fishmeal use reports that average "
                                 'fishmeal inclusion in aquafeeds fell from 19% in 2000 to 9% in '
                                 '2020, yet rapidly expanding global aquaculture remains the '
                                 'dominant consumer of wild-derived fishmeal and fish oil.',
                      'source_url': 'https://openknowledge.fao.org/server/api/core/bitstreams/119e1468-ac53-4661-ab99-b55f5222bb48/content',
                      'author': 'Food and Agriculture Organization (FAO)'},
                     {'title': 'Peer-reviewed review of alternative protein sources in aquafeed '
                               '(PMC 2024)',
                      'note_type': 'Paper',
                      'content': 'A 2024 review evaluates insect meals, microalgae, and '
                                 'single-cell proteins as aquafeed replacements, confirming strong '
                                 'nutritional potential when amino-acid and fatty-acid profiles '
                                 'are balanced.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC11399666/',
                      'author': 'PMC / Aquaculture Nutrition Review'},
                     {'title': 'High unit production costs, limited industrial volumes, and '
                               'inconsistent feedstock supply keep novel aquafeeds above fishmeal '
                               'parity.',
                      'note_type': 'Bottleneck',
                      'content': 'A comprehensive SWOT analysis of novel aquafeed proteins '
                                 '(Reviews in Fisheries Science & Aquaculture, 2024) and Global '
                                 'Seafood Alliance industry reporting identify capex-heavy '
                                 'scale-up, high price per ton versus fishmeal/soy, and fragmented '
                                 'supply chains as the primary barriers to mass adoption.',
                      'source_url': 'https://www.tandfonline.com/doi/full/10.1080/23308249.2024.2315049',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://www.globalseafood.org/wp-content/uploads/2025/07/Scoop_Salmon-Group_Vegard-Rosland_1500.jpg',
             'caption': 'A scoop of salmon aquaculture feed pellets (Global Seafood Alliance / '
                        'Salmon Group).'}]},
 {'slug': 'expanding-access-to-sickle-cell-screening-pediatric-hydroxyurea-and-curative-therapies',
  'title': 'Expanding access to newborn screening, pediatric hydroxyurea, and affordable curative '
           'therapies for sickle cell disease',
  'description': 'Sickle cell disease (SCD) is the most common inherited blood disorder worldwide, '
                 'contributing to an estimated 376,000 deaths across all age groups and 81,100 '
                 'deaths among children under five in 2021, with nearly 80% of cases occurring in '
                 'sub-Saharan Africa. Although newborn screening and first-line hydroxyurea '
                 'therapy prevent severe complications and save lives, access to early diagnosis, '
                 'child-friendly weight-based hydroxyurea formulations, and affordable curative '
                 'therapies remains severely limited in low- and middle-income countries.',
  'existing_work': 'WHO and the Global Accelerator for Paediatric Formulations (GAP-f) issued '
                   'updated pediatric SCD clinical guidance and invited manufacturer expressions '
                   'of interest for prequalification of child-friendly hydroxyurea formulations '
                   '(Sept 2026). Academic and clinical networks in Africa are piloting newborn '
                   'screening and evaluating regional infrastructure pathways for stem cell '
                   'transplant and gene therapy.',
  'domain': 'Health',
  'status': 'Open',
  'priority': 'High',
  'stage': 'Piloting',
  'progress': 30,
  'research_notes': [{'title': 'WHO launches new guidance and prequalification pathway to expand '
                               'pediatric sickle cell care (Sept 2026)',
                      'note_type': 'Existing Work',
                      'content': 'On September 1, 2026, WHO announced a package of updated '
                                 'clinical guidance and tools developed with the Global '
                                 'Accelerator for Paediatric Formulations (GAP-f) to expand access '
                                 'to quality-assured, child-friendly sickle cell disease '
                                 'medicines, starting with hydroxyurea. WHO notes that SCD '
                                 'contributed to an estimated 81,100 deaths in children under five '
                                 'in 2021 and that nearly 80% of cases occur in sub-Saharan '
                                 'Africa.',
                      'source_url': 'https://www.who.int/news/item/01-09-2026-who-moves-to-expand-access-to-lifesaving-sickle-cell-treatment-and-care-for-children',
                      'author': 'World Health Organization'},
                     {'title': 'Curative therapies in Africa require newborn screening, '
                               'hydroxyurea scale-up, and regional centers',
                      'note_type': 'Paper',
                      'content': 'A 2026 review in the American Journal of Hematology (Kassim, '
                                 'Thompson & Malik) examines pathways to affordable curative '
                                 'therapy (gene therapy and hematopoietic stem cell '
                                 'transplantation) for sickle cell disease in Africa. It '
                                 'highlights prohibitive treatment costs and argues for pairing '
                                 'newborn screening and expanded hydroxyurea access with regional '
                                 'treatment centers, local manufacturing, and international '
                                 'partnerships.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC12988580',
                      'author': 'Kassim, Thompson & Malik (American Journal of Hematology)'},
                     {'title': 'Standard 500 mg hydroxyurea capsules lack dose flexibility for '
                               'young children, while lower-strength pediatric formulations remain '
                               'inconsistently available in LMICs.',
                      'note_type': 'Bottleneck',
                      'content': "WHO's GAP-f sickle cell portfolio reports that although a major "
                                 'price reduction for a quality-assured 500 mg hydroxyurea capsule '
                                 'was announced in June 2025 for low- and middle-income countries, '
                                 'that formulation is unsuitable for young children due to limited '
                                 'dose flexibility and poor acceptability, while lower-strength '
                                 'capsules, dispersible tablets, and oral suspensions remain '
                                 'inconsistently available or suboptimal.',
                      'source_url': 'https://www.who.int/initiatives/gap-f/prioritized-portfolio/sickle-cell-disease',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://www.nhlbi.nih.gov/sites/default/files/inline-images/SCD%20%281%29_1.jpg',
             'caption': 'Illustration of normal and sickled red blood cells in sickle cell disease '
                        '(U.S. National Heart, Lung, and Blood Institute, NIH).'}]},
 {'slug': 'phasing-down-super-polluting-hfc-refrigerants-with-low-gwp-and-efficient-cooling',
  'title': 'Phasing down super-polluting HFC refrigerants in cooling with ultra-low-GWP natural '
           'refrigerants and high-efficiency systems',
  'description': 'Hydrofluorocarbons (HFCs) used in air conditioning and refrigeration have global '
                 'warming potentials thousands of times higher than CO₂ and have grown at over 10% '
                 'per year without controls. Under business as usual, surging heat and rising '
                 'incomes could more than triple global cooling demand by 2050, pushing '
                 'cooling-related greenhouse gas emissions to an estimated 7.2 billion tons of CO₂ '
                 'per year unless low-GWP refrigerants (such as propane and ammonia), passive '
                 'cooling, and high-efficiency equipment scale rapidly.',
  'existing_work': 'Over 170 countries have ratified the Kigali Amendment to the Montreal '
                   "Protocol, with Multilateral Fund financing supporting developing countries' "
                   "shift to low-GWP refrigerants and higher-efficiency cooling equipment. UNEP's "
                   'Cool Coalition and Global Cooling Pledge track national sustainable cooling '
                   'action plans.',
  'domain': 'Climate',
  'status': 'Open',
  'priority': 'High',
  'stage': 'Scaling',
  'progress': 38,
  'research_notes': [{'title': 'UNEP Global Cooling Watch 2025 charts Sustainable Cooling Pathway '
                               'to cut 2050 emissions by 64%–97%',
                      'note_type': 'Paper',
                      'content': "Launched at COP30 in Belém, Brazil, UNEP's Global Cooling Watch "
                                 '2025 projects that cooling demand could more than triple by 2050 '
                                 'under business as usual, pushing cooling emissions to an '
                                 'estimated 7.2 billion tons of CO₂. Adopting a Sustainable '
                                 'Cooling Pathway could cut emissions 64% below 2050 '
                                 'business-as-usual levels (down to 2.6 billion tons of CO2e), or '
                                 '97% when combined with rapid power-sector decarbonization.',
                      'source_url': 'https://www.unep.org/en/publications/report/global-cooling-watch-2025',
                      'author': 'United Nations Environment Programme (UNEP)'},
                     {'title': 'Kigali Amendment could avoid up to 0.5°C of warming by 2100, or '
                               '~1°C with cooling efficiency gains',
                      'note_type': 'Existing Work',
                      'content': 'The UNEP Ozone Secretariat (Feb 2026) notes that more than 170 '
                                 'countries have ratified the Kigali Amendment to cut global HFC '
                                 'use by 80–85% by 2047. Full implementation is projected to avoid '
                                 'up to 0.5°C of global warming by 2100, and combining the '
                                 'refrigerant shift with cooling equipment energy efficiency could '
                                 'nearly double the climate benefit to roughly 1°C avoided.',
                      'source_url': 'https://ozone.unep.org/kigali-amendment-overview',
                      'author': 'UNEP Ozone Secretariat'},
                     {'title': 'Surging heat and income growth could more than triple cooling '
                               'demand by 2050, locking in inefficient, high-emission equipment '
                               'and straining peak power grids.',
                      'note_type': 'Bottleneck',
                      'content': "UNEP's Global Cooling Watch 2025 warns that population and "
                                 'income growth, intensifying extreme heat, and expanding '
                                 'low-income access to cheaper, polluting, inefficient air '
                                 'conditioners are set to almost double cooling greenhouse gas '
                                 'emissions over 2022 levels and overwhelm power grids during peak '
                                 'load despite ongoing refrigerant phasedown efforts.',
                      'source_url': 'https://www.unep.org/en/publications/report/global-cooling-watch-2025',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://s3.eu-west-1.amazonaws.com/cdn.unenvironment.org/unepcorporaterevamp_prod/s3fs-public/styles/social_share/public/2025-11/Global%2520cooling%2520Watch%25202025-social.png.jpeg?itok=WTnpT7sE',
             'caption': 'UNEP Global Cooling Watch 2025 report cover graphic highlighting '
                        'sustainable cooling pathways (UNEP, Nov 2025).'}]},
 {'slug': 'scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste',
  'title': 'Scaling textile-to-textile recycling to end apparel landfill waste and virgin fiber '
           'dependence',
  'description': 'The world generates roughly 92 million metric tons of textile waste each '
                 'year—projected to reach 134 million metric tons by 2030—yet almost all discarded '
                 'garments are landfilled, incinerated, or downcycled rather than recycled into '
                 'new fibers. Closing the loop requires automated sorting, chemical and mechanical '
                 'separation of blended cotton-polyester fabrics, and bankable commercial offtake '
                 'from apparel brands.',
  'existing_work': 'Circulose (the Altor-backed reboot of Renewcell) plans to restart '
                   'commercial-scale chemical cotton recycling in Sundsvall, Sweden; Infinited '
                   'Fiber is starting with a 200 t/yr unit ahead of a planned 30,000 t/yr factory '
                   'with Inditex supply agreements; Nordic Bioproducts Group and the EU-funded '
                   'Pesco-Up project are developing cotton-polyester blend separation.',
  'domain': 'Materials',
  'status': 'Open',
  'priority': 'Medium',
  'stage': 'Piloting',
  'progress': 22,
  'research_notes': [{'title': 'Chemical textile recyclers regroup around brand offtake and EU '
                               'collection mandates (C&EN, April 2026)',
                      'note_type': 'Research Note',
                      'content': 'Chemical & Engineering News (April 1, 2026) reports that global '
                                 'textile waste stands at 92 million metric tons per year '
                                 '(projected to reach 134 million metric tons by 2030). After '
                                 "Renewcell's 2024 bankruptcy, its reboot as Circulose plans to "
                                 'restart its Sundsvall, Sweden plant with stronger brand purchase '
                                 'commitments, while Infinited Fiber is taking an incremental 200 '
                                 't/yr step before building its 30,000 t/yr factory and EU '
                                 'mandatory separate textile collection (effective 2025) expands '
                                 'feedstock.',
                      'source_url': 'https://cen.acs.org/business/start-ups/Textile-recycling-tries-gain-second/104/web/2026/04',
                      'author': 'Chemical & Engineering News'},
                     {'title': 'Textiles Recycling Expo Europe 2026 highlights gap between proven '
                               'fiber chemistry and industrial delivery',
                      'note_type': 'Existing Work',
                      'content': 'Field notes from Textiles Recycling Expo Europe in Brussels '
                                 '(June 24–25, 2026), convening 160+ exhibitors including On, H&M, '
                                 'EURATEX, the European Commission, and UNEP, conclude that while '
                                 'the chemistry of converting worn garments into new fiber has '
                                 'largely been demonstrated, the industrial collection, sorting, '
                                 'and supply-chain system required to deliver it at scale remains '
                                 'under construction.',
                      'source_url': 'https://www.everestgrp.com/blogs/textile-recycling-reaches-its-scale-up-moment-field-notes-from-brussels/',
                      'author': 'Everest Group'},
                     {'title': 'Chemical textile recyclers remain stuck between pilot and '
                               'commercial scale due to scarce binding brand offtake, blended '
                               'cotton-polyester waste, and immature sorting.',
                      'note_type': 'Bottleneck',
                      'content': 'Industry executives interviewed by C&EN (April 2026) report that '
                                 'despite millions of euros invested, chemical textile recyclers '
                                 'remain trapped between pilot and commercial production because '
                                 'apparel brands have been slow to sign binding purchase '
                                 'commitments, blended fabrics require separation, and reliable '
                                 'collection, sorting, and feedstock supply chains are still '
                                 'immature.',
                      'source_url': 'https://cen.acs.org/business/start-ups/Textile-recycling-tries-gain-second/104/web/2026/04',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://s7d1.scene7.com/is/image/CENODS/Feature--Is-textile-recycling-having-a-comeback----369349:Widescreen?$responsive$&qlt=90,0&resMode=sharp2&fmt=webp&op_sharpen=1',
             'caption': 'Editorial illustration contrasting landfilled apparel waste with chemical '
                        'textile-to-textile recycling (Mike Reddy / Chemical & Engineering News, '
                        'April 2026).'}]},
 {'slug': 'securing-biological-ai-design-tools-against-pathogen-misuse',
  'title': 'Securing biological AI design tools against pathogen misuse with biosecurity '
           'evaluations and safeguards',
  'description': 'Protein language models and AI-enabled biological design tools accelerate '
                 'vaccine and therapeutic discovery, but when paired with automated laboratory '
                 'workflows they also create dual-use risks—including generating synthetic protein '
                 'homologs that can evade biosecurity screening or optimizing viral fitness. '
                 'Preventing misuse without halting beneficial biology requires pre-deployment '
                 'capability evaluations, safe proxy testing, training- and inference-time '
                 'safeguards, and responsive risk-threshold governance.',
  'existing_work': 'NIST conducted experimental evaluations of AI-driven protein design risks '
                   "using safe biological proxies (June 2025). RAND published an 'if-then' biorisk "
                   'management framework mapping 21 hazardous biotool capabilities to policy '
                   'responses (Dec 2026). Academic groups in PLOS Computational Biology (2025) and '
                   'Frontiers in Microbiology (2026) are defining pre-deployment evaluation and '
                   'training/inference-time safeguard agendas.',
  'domain': 'Biosecurity',
  'status': 'Open',
  'priority': 'High',
  'stage': 'Researching',
  'progress': 20,
  'research_notes': [{'title': 'NIST experimentally evaluates AI-driven protein design '
                               'screening-evasion risks using safe proxies (June 2025)',
                      'note_type': 'Paper',
                      'content': 'NIST researchers and collaborators (June 20, 2025) evaluated '
                                 'generative AI pipelines capable of reformulating amino acid '
                                 'sequences encoding sequences of concern into synthetic homologs '
                                 'designed to evade nucleic acid synthesis biosecurity screening '
                                 'software, using safe biological proxies to experimentally assess '
                                 'real-world functional severity.',
                      'source_url': 'https://www.nist.gov/publications/experimental-evaluation-ai-driven-protein-design-risks-using-safe-biological-proxies',
                      'author': 'U.S. National Institute of Standards and Technology (NIST)'},
                     {'title': 'Closed-loop AI protein language models and lab automation require '
                               'training- and inference-time safeguards',
                      'note_type': 'Paper',
                      'content': 'Peer-reviewed analyses in PLOS Computational Biology (May 2025) '
                                 'and Frontiers in Microbiology (Jan 2026) map how protein '
                                 'language models integrated with active learning and lab '
                                 'automation accelerate closed-loop biological design, arguing for '
                                 'pre-deployment evaluations focused on high-consequence pandemic '
                                 'risks alongside training- and inference-time safeguards. PLOS '
                                 'Computational Biology: '
                                 'https://europepmc.org/article/PMC/PMC12061118. Frontiers in '
                                 'Microbiology: https://europepmc.org/article/PMC/PMC12872745.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC12872745',
                      'author': 'Frontiers in Microbiology'},
                     {'title': 'No responsive governance framework ties biosecurity guardrails to '
                               'AI biological tool advances, even as many of 21 identified '
                               'hazardous capabilities already reach moderate risk.',
                      'note_type': 'Bottleneck',
                      'content': "RAND's December 2026 report identifies 21 hazardous capabilities "
                                 'for AI-enabled biological tools—from modeling organism growth to '
                                 'pathogen design—assessing many as already at moderate risk, and '
                                 'concludes that existing governance lacks a responsive framework '
                                 'to regularly implement biosecurity and biosafety guardrails at '
                                 'the pace of AI progress.',
                      'source_url': 'https://www.rand.org/pubs/research_reports/RRA5277-1.html',
                      'author': 'Human Progress Lab'}],
  'media': []},
 {'slug': 'controlling-toxic-freshwater-harmful-algal-blooms-and-nutrient-runoff',
  'title': 'Controlling toxic freshwater harmful algal blooms and nutrient runoff to protect '
           'drinking water',
  'description': 'Toxic freshwater cyanobacterial harmful algal blooms (CyanoHABs) are rising in '
                 'incidence and magnitude worldwide, threatening drinking water supplies, public '
                 'health, and freshwater ecosystems. Durable control requires pairing early '
                 'monitoring and targeted in situ treatments with upstream external nutrient-load '
                 'reductions and internal sediment-phosphorus management.',
  'existing_work': 'Research consortia and U.S./international water agencies have developed '
                   'practitioner-informed decision trees for selecting in situ CyanoHAB control '
                   'methods (WIREs Water, 2025) and intervention audits distinguishing short-term '
                   'bloom suppression from recurrence-oriented nutrient management (Water, Oct '
                   '2026).',
  'domain': 'Water & Sanitation',
  'status': 'Open',
  'priority': 'Medium',
  'stage': 'Piloting',
  'progress': 28,
  'research_notes': [{'title': 'Practitioner-informed decision tree maps trade-offs across in situ '
                               'cyanobacterial bloom controls (WIREs Water, 2025)',
                      'note_type': 'Paper',
                      'content': 'Tullos et al. (WIREs Water, 2025) synthesize peer-reviewed '
                                 'literature and a national practitioner survey into a decision '
                                 'tree for selecting harmful cyanobacterial bloom control and '
                                 'mitigation methods, highlighting external vs. internal nutrient '
                                 'sources, treatment-area scale, and water-body regulations as key '
                                 'feasibility drivers.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC11887456',
                      'author': 'Tullos et al. (WIREs Water)'},
                     {'title': '2026 intervention audit contrasts reactive bloom suppression with '
                               'durable recurrence-oriented control',
                      'note_type': 'Paper',
                      'content': 'Moon et al. (Water, Oct 2026) audit recurrent freshwater '
                                 'CyanoHAB interventions, showing how monitoring serves as a '
                                 'cross-cutting safeguard while reactive bloom suppression '
                                 'provides only bounded rapid relief unless paired with '
                                 'recurrence-oriented interventions addressing internal nutrient '
                                 'loading and ecosystem resilience.',
                      'source_url': 'https://www.mdpi.com/2073-4441/18/20/2501',
                      'author': 'Moon et al. (Water)'},
                     {'title': 'In situ cyanobacterial bloom controls have poorly documented '
                               'effectiveness across water-body types, risk unintended ecological '
                               'harm, and fail without addressing nutrient loads.',
                      'note_type': 'Bottleneck',
                      'content': 'The WIREs Water (2025) practitioner synthesis finds that while '
                                 'in situ CyanoHAB control techniques range from experimental to '
                                 'established, managers lack clear selection guidance because '
                                 'methods carry complicated, poorly documented effectiveness '
                                 'records across different water-body types, unintended ecological '
                                 'consequences, and strong dependence on whether nutrient loads '
                                 'are external or internal.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC11887456',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://assets.science.nasa.gov/dynamicimage/assets/science/esd/eo/images/imagerecords/91000/91017/erie_tmo_2017267.jpg',
             'caption': 'Satellite image of a persistent freshwater algal bloom in western Lake '
                        'Erie (NASA Earth Observatory).'}]}]

EXISTING_BOTTLENECK_NOTES = [{'title': 'Electricity markets lack long-term revenue certainty (such as cap-and-floor contracts) '
           'needed to finance multi-day storage.',
  'note_type': 'Bottleneck',
  'content': 'Merchant power markets reward short-duration arbitrage rather than infrequent '
             'multi-day backup, leaving first-of-a-kind LDES projects unbankable without long-term '
             'procurement or cap-and-floor revenue mechanisms.',
  'source_url': 'https://ldescouncil.com/key-takeaways-from-the-ldes-council-webinar-accelerating-bankability-for-long-duration-energy-storage/',
  'author': 'Human Progress Lab',
  'slug': 'long-duration-energy-storage',
  'problem_title': 'Long-duration energy storage'},
 {'title': 'Wastewater and pathogen genomic surveillance remain sparse in low-resource regions '
           'with limited lab sequencing and data-sharing capacity.',
  'note_type': 'Bottleneck',
  'content': 'High-income countries built dense wastewater and genomic networks during COVID-19, '
             'but coverage, bioinformatics capacity, and sustained funding remain thin in many '
             'low- and middle-income regions where spillover risk is high.',
  'source_url': 'https://pandemichub.who.int/publications/978-92-4-011279-7',
  'author': 'Human Progress Lab',
  'slug': 'pandemic-early-detection-and-rapid-response',
  'problem_title': 'Pandemic early detection and rapid response'},
 {'title': 'Randomized trials have not yet proven that multi-cancer blood tests reduce combined '
           'late-stage diagnoses or overall cancer mortality.',
  'note_type': 'Bottleneck',
  'content': 'In September 2026, the landmark NHS-Galleri randomized trial missed its primary '
             'endpoint of reducing combined stage 3–4 cancer diagnoses, underscoring the need to '
             'prove clinical mortality benefit and manage false positives before mass screening.',
  'source_url': 'https://www.nhs-galleri.org/trial-updates/first-full-nhs-galleri-results-published-in-leading-journals',
  'author': 'Human Progress Lab',
  'slug': 'finding-many-cancers-early-with-a-single-blood-test',
  'problem_title': 'Finding many cancers early with a single blood test'},
 {'title': 'AI speeds up hit generation, but most drug failures still happen in human Phase II/III '
           'efficacy and toxicity trials that models cannot yet predict.',
  'note_type': 'Bottleneck',
  'content': 'While generative models compress preclinical molecule design, biological complexity '
             'in human patients still dominates clinical attrition, and almost no AI-designed '
             'drugs have yet completed Phase III approval.',
  'source_url': 'https://www.nature.com/articles/s41573-026-01496-2',
  'author': 'Human Progress Lab',
  'slug': 'discovering-new-medicines-faster-with-ai-driven-drug-design',
  'problem_title': 'Discovering new medicines faster with AI-driven drug design'},
 {'title': 'Deploying AI chest X-ray screening at scale requires local threshold calibration and '
           'confirmatory molecular testing in low-resource clinics.',
  'note_type': 'Bottleneck',
  'content': 'Computer-aided detection software performs variably across populations and HIV/TB '
             'prevalence levels, so programs need site-specific calibration and reliable '
             'downstream sputum confirmation to avoid over- or under-treatment.',
  'source_url': 'https://www.who.int/publications/i/item/9789240110373',
  'author': 'Human Progress Lab',
  'slug': 'finding-undiagnosed-tuberculosis-with-ai-reading-of-chest-x-rays',
  'problem_title': 'Finding undiagnosed tuberculosis with AI reading of chest X-rays'},
 {'title': 'Hospital sepsis alert algorithms suffer from high false-alarm rates and poor external '
           'generalization, causing clinician alert fatigue.',
  'note_type': 'Bottleneck',
  'content': 'External evaluations of widely deployed EHR sepsis models show inconsistent '
             'sensitivity and high false-positive burdens across hospitals, limiting trust and '
             'clinical actionability.',
  'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC12337131/',
  'author': 'Human Progress Lab',
  'slug': 'detecting-sepsis-early-enough-to-treat-it-in-hospitals',
  'problem_title': 'Detecting sepsis early enough to treat it in hospitals'},
 {'title': 'Scarcity of food-grade commercial bioreactor capacity and high fermentation capex keep '
           'animal-free dairy proteins above conventional price parity.',
  'note_type': 'Bottleneck',
  'content': 'Good Food Institute manufacturing analyses identify commercial-scale fermentation '
             'and downstream purification capacity as the central bottleneck preventing '
             'precision-fermented proteins from reaching mass-market food pricing.',
  'source_url': 'https://gfi.org/resource/fermentation-manufacturing-capacity-analysis/',
  'author': 'Human Progress Lab',
  'slug': 'making-animal-free-dairy-proteins-at-scale-through-precision-fermentation',
  'problem_title': 'Making animal-free dairy proteins at scale through precision fermentation'},
 {'title': 'Fragmented national regulations on gene-edited seeds slow cross-border trade, breeding '
           'investment, and smallholder access.',
  'note_type': 'Bottleneck',
  'content': 'Countries diverge sharply on whether transgene-free genome-edited crops are '
             'regulated like conventional varieties or GMOs, creating trade friction and '
             'compliance uncertainty for seed developers.',
  'source_url': 'https://www.agnavigator.com/Article/2026/02/18/isf-chief-pushes-for-global-alignment-on-geneedited-seeds/',
  'author': 'Human Progress Lab',
  'slug': 'breeding-climate-and-stress-tolerant-staple-crops-with-genome-editing',
  'problem_title': 'Breeding climate-and-stress-tolerant staple crops with genome editing'},
 {'title': 'High upfront capital costs and seasonal utilization make off-grid cold rooms hard to '
           'finance profitably for low-income smallholders.',
  'note_type': 'Bottleneck',
  'content': 'Even with pay-as-you-store Cooling-as-a-Service models, achieving commercial unit '
             'economics across seasonal harvest cycles requires blended finance, reliable local '
             'maintenance, and aggregation.',
  'source_url': 'https://shellfoundation.org/wp-content/uploads/2025/08/SF-Sustainable-Cooling-Report-Final.pdf',
  'author': 'Human Progress Lab',
  'slug': 'preventing-post-harvest-losses-with-affordable-cold-storage-for-smallholder-farm',
  'problem_title': 'Preventing post-harvest losses with affordable cold storage for smallholder '
                   'farmers'},
 {'title': 'Beyond plasma net energy, fusion power plants still lack qualified neutron-resistant '
           'first-wall materials and a closed tritium breeding fuel cycle.',
  'note_type': 'Bottleneck',
  'content': 'The U.S. DOE Fusion Science and Technology Roadmap highlights structural materials '
             'capable of surviving intense neutron bombardment and self-sustaining tritium '
             'breeding blankets as core engineering gaps for commercial plants.',
  'source_url': 'https://www.energy.gov/articles/energy-department-announces-fusion-science-and-technology-roadmap-accelerate-commercial',
  'author': 'Human Progress Lab',
  'slug': 'demonstrating-net-energy-fusion-power-for-clean-firm-electricity',
  'problem_title': 'Demonstrating net-energy fusion power for clean, firm electricity'},
 {'title': 'Proving 25-year outdoor durability and moisture/heat stability for the perovskite top '
           'cell remains the main hurdle to bankable utility-scale adoption.',
  'note_type': 'Bottleneck',
  'content': 'While tandem cell efficiencies now exceed 30% in labs and early modules are '
             'shipping, accelerated indoor tests still fail to reliably predict multi-decade '
             'outdoor degradation kinetics.',
  'source_url': 'https://pubs.rsc.org/el/article/2/3/784/1234488/Modelling-and-predicting-real-world-lifetime-of',
  'author': 'Human Progress Lab',
  'slug': 'raising-solar-panel-efficiency-with-perovskite-silicon-tandem-cells',
  'problem_title': 'Raising solar panel efficiency with perovskite-silicon tandem cells'},
 {'title': 'Deep hard-rock drilling accounts for 30%–57% of geothermal plant development cost, '
           'alongside subsurface reservoir risk and permitting delays.',
  'note_type': 'Bottleneck',
  'content': "NREL's 2025 Geothermal Drilling Cost Curves Update shows that slashing well-drilling "
             'costs and replicating rapid directional drilling across diverse geology are '
             'essential to scale EGS beyond initial Western U.S. sites.',
  'source_url': 'https://docs.nlr.gov/docs/fy25osti/92793.pdf',
  'author': 'Human Progress Lab',
  'slug': 'making-clean-firm-power-widely-available-with-enhanced-geothermal-systems',
  'problem_title': 'Making clean, firm power widely available with enhanced geothermal systems'},
 {'title': 'A wide cost gap versus fossil hydrogen and scarce binding industrial offtake contracts '
           'are stalling final investment decisions.',
  'note_type': 'Bottleneck',
  'content': 'IEA analyses show that sluggish policy implementation and uncertain buyer demand '
             'leave most announced low-emissions hydrogen projects unable to lock in long-term '
             'offtake agreements.',
  'source_url': 'https://www.iea.org/commentaries/from-promise-to-practice-how-policy-can-help-anchor-demand-for-hydrogen',
  'author': 'Human Progress Lab',
  'slug': 'producing-low-emissions-hydrogen-cheaply-enough-to-decarbonize-industry',
  'problem_title': 'Producing low-emissions hydrogen cheaply enough to decarbonize industry'},
 {'title': 'Destruction technologies like supercritical water oxidation face high energy, '
           'pressure, and corrosion costs and require pre-concentration for dilute water.',
  'note_type': 'Bottleneck',
  'content': "EPA's 2026 Interim Guidance on PFAS Destruction notes that while emerging "
             'destruction methods show promise on concentrated waste streams, scaling them '
             'economically and verifying complete mineralization without toxic byproducts remain '
             'active challenges.',
  'source_url': 'https://www.epa.gov/system/files/documents/2026-04/2026-interim-guidance-on-pfas-destruction-and-disposal.pdf/',
  'author': 'Human Progress Lab',
  'slug': 'destroying-pfas-forever-chemicals-in-water-and-waste',
  'problem_title': "Destroying PFAS 'forever chemicals' in water and waste"},
 {'title': 'Satellite detections rarely trigger repairs: globally, only about 12% of UN MARS '
           'methane leak alerts received an operator or government response in 2025.',
  'note_type': 'Bottleneck',
  'content': "An IEA May 2026 review of UNEP's Methane Alert and Response System found that while "
             'satellite coverage is growing rapidly, closing the governance and '
             'operator-accountability loop from alert to verified repair is the decisive gap.',
  'source_url': 'https://www.iea.org/reports/responding-to-satellite-notifications-from-the-methane-alert-and-response-system',
  'author': 'Human Progress Lab',
  'slug': 'detecting-methane-super-emitters-from-space-so-leaks-can-be-fixed',
  'problem_title': 'Detecting methane super-emitters from space so leaks can be fixed'},
 {'title': 'Prescriptive building codes, liability aversion, and fragmented project specifications '
           'block commercial adoption of novel low-carbon cements.',
  'note_type': 'Bottleneck',
  'content': "RMI's December 2026 concrete accelerator findings highlight that even where "
             'performance-based ASTM standards exist, engineers, DOTs, and contractors lack '
             'long-term field performance data and aligned procurement incentives to switch from '
             'Portland cement.',
  'source_url': 'https://rmi.org/resources/innovative-cement-and-concrete/',
  'author': 'Human Progress Lab',
  'slug': 'producing-low-carbon-cement-and-concrete-at-commercial-scale',
  'problem_title': 'Producing low-carbon cement and concrete at commercial scale'},
 {'title': 'High green hydrogen and clean electricity costs create a steep green premium over coal '
           'blast furnaces without durable offtake or carbon pricing.',
  'note_type': 'Bottleneck',
  'content': "IEA's Breakthrough Agenda Report 2025 on Steel notes that blast furnaces still "
             'produce ~70% of global steel and commercial H2-DRI plants face severe cost '
             'competitiveness and clean-power supply hurdles.',
  'source_url': 'https://www.iea.org/reports/breakthrough-agenda-report-2025/steel',
  'author': 'Human Progress Lab',
  'slug': 'making-steel-without-coal-using-green-hydrogen',
  'problem_title': 'Making steel without coal using green hydrogen'},
 {'title': 'Foliage occlusion, bruising risk, and short annual harvest windows make it hard for '
           'expensive picking robots to beat manual labor economics.',
  'note_type': 'Bottleneck',
  'content': 'Agricultural economics modeling (2025) shows that robotic fruit harvesters must '
             'overcome low seasonal utilization and high capital costs while matching human pick '
             'rates and gentleness in dense, variable canopies.',
  'source_url': 'https://onlinelibrary.wiley.com/doi/full/10.1002/jaa2.70000',
  'author': 'Human Progress Lab',
  'slug': 'automating-harvest-of-delicate-fruits-and-vegetables-amid-farm-labor-shortages',
  'problem_title': 'Automating harvest of delicate fruits and vegetables amid farm labor '
                   'shortages'},
 {'title': 'School trials show modest math gains resembling Khan Academy practice without AI, '
           'because most students rarely engage the AI tutor in dialogue.',
  'note_type': 'Bottleneck',
  'content': 'An August 2026 NBER two-year cluster randomized trial of Khanmigo across 18 '
             'Tennessee middle schools (Oreopoulos & Low, Working Paper 35620) found math gains of '
             '~0.06–0.08 SD per school year (0.14 SD for full-year active participation), which '
             "the authors explicitly report 'resemble those from Khan Academy practice without AI "
             "assistance.' Engagement was the binding constraint: the median student messaged "
             'Khanmigo on only one-third of practice days and in just 17% of exercise sessions '
             'where they made a mistake.',
  'source_url': 'https://www.nber.org/papers/w35620',
  'author': 'Human Progress Lab',
  'slug': 'giving-every-student-an-effective-personal-ai-tutor',
  'problem_title': 'Giving every student an effective personal AI tutor'},
 {'title': 'Over 2,060 GW of generation and storage sit backlogged in U.S. interconnection queues '
           'due to slow transmission studies, upgrade costs, and speculative filings.',
  'note_type': 'Bottleneck',
  'content': "Berkeley Lab's Queued Up 2026 Edition documents multi-year wait times and low "
             'completion rates as grid operators struggle to process massive queues and allocate '
             'high-voltage network upgrade costs.',
  'source_url': 'https://emp.lbl.gov/publications/queued-2026-edition-characteristics',
  'author': 'Human Progress Lab',
  'slug': 'connecting-new-clean-power-and-storage-to-the-grid-faster',
  'problem_title': 'Connecting new clean power and storage to the grid faster'},
 {'title': 'Fragmented local zoning, permitting delays, and inconsistent municipal building codes '
           'prevent factory-built modular housing from reaching scale.',
  'note_type': 'Bottleneck',
  'content': 'Modular and panelized construction accounted for only ~3% of U.S. multifamily '
             'completions in 2025, as factory overhead, transport limits, and bespoke local '
             'approvals wipe out theoretical manufacturing savings.',
  'source_url': 'https://www.housingwire.com/articles/modular-housing-was-supposed-to-be-cheaper/',
  'author': 'Human Progress Lab',
  'slug': 'building-affordable-housing-faster-and-at-lower-cost',
  'problem_title': 'Building affordable housing faster and at lower cost'},
 {'title': 'Only about 10% of custom nucleic acid providers globally are confirmed to screen '
           'orders, and no country yet enforces a standalone commercial screening law.',
  'note_type': 'Bottleneck',
  'content': "IBBIS's 2026 Global DNA Synthesis Map shows voluntary screening leaves major global "
             'blind spots, while list-based sequence checks also struggle with novel AI-designed '
             'biological sequences.',
  'source_url': 'https://globalsynthesismap.bio/report2026',
  'author': 'Human Progress Lab',
  'slug': 'screening-synthetic-dna-orders-to-prevent-the-misuse-of-dangerous-pathogens',
  'problem_title': 'Screening synthetic DNA orders to prevent the misuse of dangerous pathogens'},
 {'title': 'Most priority viral families lack clinical-stage candidates because there is no '
           'commercial market to fund Phase II/III trials before an outbreak occurs.',
  'note_type': 'Bottleneck',
  'content': "INTREPID Alliance's 2026 landscape found clinical antiviral evaluations in only 6 of "
             '14 priority viral families, with NIH AViDD centers producing 20 preclinical '
             'candidates but just 1 clinical-stage drug.',
  'source_url': 'https://www.intrepidalliance.org/wp-content/uploads/2026/05/Antiviral-Clinical-and-Preclinical-Development-Landscape-5th-Edition_5.12.26.pdf',
  'author': 'Human Progress Lab',
  'slug': 'developing-broad-spectrum-antivirals-ready-for-the-next-viral-outbreak',
  'problem_title': 'Developing broad-spectrum antivirals ready for the next viral outbreak'},
 {'title': 'Real-world randomized trials proving fewer human infections, consensus '
           'ozone/indoor-chemistry safety standards, and lower fixture costs are still missing.',
  'note_type': 'Bottleneck',
  'content': "Blueprint Biosecurity's roadmap notes that while room-chamber studies show strong "
             'pathogen inactivation, broad building adoption requires gold-standard clinical '
             'trials in occupied spaces and clear safety limits on secondary ozone chemistry.',
  'source_url': 'https://blueprintbiosecurity.org/wp-content/uploads/2026/03/Blueprint-for-Far-UVC-V1.0-9.22.25-1-4.pdf',
  'author': 'Human Progress Lab',
  'slug': 'making-indoor-air-safer-with-far-uvc-light-that-inactivates-airborne-pathogens',
  'problem_title': 'Making indoor air safer with far-UVC light that inactivates airborne '
                   'pathogens'},
 {'title': 'Metagenomic sequencing remains too slow, costly, and complex for point-of-care '
           'clinics, with unresolved regulatory and reimbursement pathways.',
  'note_type': 'Bottleneck',
  'content': 'FDA advisers in November 2026 backed pathogen-agnostic sequencing for emerging '
             'threats but flagged validation, cost, turnaround time, and clinical-interpretation '
             'hurdles before routine bedside use.',
  'source_url': 'https://www.healio.com/news/infectious-disease/20261120/fda-advisors-support-pathogenagnostic-sequencing-to-detect-emerging-infectious-diseases',
  'author': 'Human Progress Lab',
  'slug': 'diagnosing-unknown-infections-fast-with-pathogen-agnostic-tests-near-the-patient',
  'problem_title': 'Diagnosing unknown infections fast with pathogen-agnostic tests near the '
                   'patient'},
 {'title': 'Heat-stable microarray patches and mucosal vaccines still lack scaled GMP '
           'manufacturing, late-stage human efficacy data, and rapid regulatory pathways.',
  'note_type': 'Bottleneck',
  'content': 'Preclinical microarray patches show cold-chain independence and early intranasal '
             'vaccines have shown limited mucosal protection, leaving outbreak responses dependent '
             'on refrigerated injected vaccines.',
  'source_url': 'https://cepi.net/innovations-for-impact/making-vaccines-anyone-anywhere-heat-stable-needle-free-patch',
  'author': 'Human Progress Lab',
  'slug': 'getting-outbreak-vaccines-to-people-faster-with-heat-stable-needle-free-vaccines',
  'problem_title': 'Getting outbreak vaccines to people faster with heat-stable, needle-free, and '
                   'mucosal vaccines'},
 {'title': 'High real-world ungradable image rates (14–17% vs. 3.9% in trials), camera capex, and '
           'clinic workflow friction limit adoption.',
  'note_type': 'Bottleneck',
  'content': 'Real-world evaluations of autonomous diabetic retinopathy screening (PARJ, Aug 2025; '
             'Ophthalmology Science, Sep 2025) show ungradable fundus image rates jumping from '
             '3.9% in pivotal trials to 14.1%–16.7% in FQHCs and rural clinics, compounding EHR '
             'integration and reimbursement hurdles.',
  'source_url': 'https://parj.org/articles/PARJ000438/',
  'author': 'Human Progress Lab',
  'slug': 'screening-people-with-diabetes-for-eye-disease-in-primary-care-with-autonomous-a',
  'problem_title': 'Screening people with diabetes for eye disease in primary care with autonomous '
                   'AI'},
 {'title': 'Device maintenance, midwife workload, unreliable power, and weak referral pathways '
           'limit rural AI ultrasound impact.',
  'note_type': 'Bottleneck',
  'content': 'A 2025 BMC Pregnancy and Childbirth health-system study in LMICs found that even '
             'when AI simplifies scan acquisition, upfront probe costs, ongoing staff training, '
             'power/connectivity gaps, and lack of emergency obstetric referral capacity constrain '
             'clinical benefit.',
  'source_url': 'https://link.springer.com/article/10.1186/s12884-025-07796-6',
  'author': 'Human Progress Lab',
  'slug': 'giving-rural-pregnant-women-access-to-ultrasound-with-ai-assisted-portable-devic',
  'problem_title': 'Giving rural pregnant women access to ultrasound with AI-assisted portable '
                   'devices'},
 {'title': 'Cassava symptoms vary with variety, plant age, virus isolate, and growing conditions, '
           'complicating visual diagnosis.',
  'note_type': 'Bottleneck',
  'content': 'A Tanzania field evaluation of the PlantVillage Nuru smartphone AI model on cassava '
             '(Mrisho et al., Frontiers in Plant Science, 2020) found that foliar symptom '
             'expression—and congruence between visual diagnosis and molecular testing—varies with '
             'cassava variety, plant age, virus isolate, and local growing conditions '
             '(temperature, rainfall, and altitude).',
  'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC7775399/',
  'author': 'Human Progress Lab',
  'slug': 'diagnosing-crop-pests-and-diseases-for-smallholder-farmers-with-smartphone-ai',
  'problem_title': 'Diagnosing crop pests and diseases for smallholder farmers with smartphone AI'},
 {'title': 'Legacy grocery ERP systems, poor store-level fresh inventory data, and incentives '
           'favoring full shelves slow AI forecasting.',
  'note_type': 'Bottleneck',
  'content': "ReFED's 2026 AI Food System report notes that store managers are evaluated primarily "
             'on avoiding stockouts rather than cutting shrink, while legacy ERP platforms built '
             'for shelf-stable goods lack accurate real-time freshness and sell-through data.',
  'source_url': 'https://refed.org/uploads/2026-refed-ai-report-final.pdf',
  'author': 'Human Progress Lab',
  'slug': 'cutting-fresh-food-waste-in-grocery-supply-chains-with-ai-forecasting',
  'problem_title': 'Cutting fresh-food waste in grocery supply chains with AI forecasting'},
 {'title': 'Rapid soil spectroscopy depends on costly, large-scale regional spectral calibration '
           'libraries and wet-chemistry reference labs.',
  'note_type': 'Bottleneck',
  'content': 'A 2022 Soil Security paper on global soil spectral calibration libraries shows that '
             'while diffuse reflectance spectroscopy can accelerate soil testing, accurate '
             'predictions across heterogeneous soils require expensive, regionally calibrated '
             'spectral libraries backed by standardized wet-chemistry reference measurements.',
  'source_url': 'https://doi.org/10.1016/j.soisec.2022.100061',
  'author': 'Human Progress Lab',
  'slug': 'helping-smallholder-farmers-use-the-right-fertilizer-with-fast-low-cost-soil-tes',
  'problem_title': 'Helping smallholder farmers use the right fertilizer with fast, low-cost soil '
                   'testing'},
 {'title': "Low lithium carbonate prices and lower volumetric energy density narrow sodium-ion's "
           'cost advantage against incumbent LFP.',
  'note_type': 'Bottleneck',
  'content': "The IEA's February 2026 sodium-ion assessment notes that while manufacturing "
             'momentum is growing, depressed lithium prices and mature LFP gigafactories make it '
             'difficult for first-generation sodium-ion cells to win on cost per kWh outside niche '
             'cold-weather or stationary uses.',
  'source_url': 'https://www.iea.org/commentaries/sodium-ion-battery-momentum-grows-but-challenges-remain',
  'author': 'Human Progress Lab',
  'slug': 'reducing-dependence-on-lithium-with-sodium-ion-batteries',
  'problem_title': 'Reducing dependence on lithium with sodium-ion batteries'},
 {'title': 'First-of-a-kind capital costs, multi-year licensing timelines, and domestic HALEU fuel '
           'supply gaps delay commercial SMRs.',
  'note_type': 'Bottleneck',
  'content': 'An October 2026 Carnegie Endowment analysis finds that advanced non-light-water '
             'reactors face severe fuel-cycle bottlenecks—especially commercial HALEU enrichment '
             'capacity—alongside high first-of-a-kind engineering and regulatory costs.',
  'source_url': 'https://carnegieendowment.org/research/2026/10/can-nuclear-fuel-be-delivered-in-time-to-power-advanced-nuclear-reactors',
  'author': 'Human Progress Lab',
  'slug': 'building-advanced-nuclear-reactors-that-are-cheaper-and-safer-to-deploy',
  'problem_title': 'Building advanced nuclear reactors that are cheaper and safer to deploy'},
 {'title': 'In Vietnam, lack of financing and poor construction and repair quality stall '
           'non-revenue water reduction; U.S. utilities lose about 17% to leaks.',
  'note_type': 'Bottleneck',
  'content': 'U.S. water utilities lose roughly 17% of delivered water to leaks (Environmental '
             'Research Letters, 2022: '
             'https://iopscience.iop.org/article/10.1088/1748-9326/ac54cb). A World Bank guidance '
             'note on nonrevenue water in Vietnam says the main issue preventing utilities there '
             'from implementing reduction projects is lack of financial resources, and that '
             'utilities generally consider the quality of construction and repair work to be poor.',
  'source_url': 'https://documents1.worldbank.org/curated/en/539681593009432732/pdf/Guidance-Note.pdf',
  'author': 'Human Progress Lab',
  'slug': 'finding-and-fixing-hidden-leaks-in-urban-water-networks',
  'problem_title': 'Finding and fixing hidden leaks in urban water networks'},
 {'title': 'Filter clogging, media replacement costs, and lack of local maintenance cause high '
           'abandonment rates in rural arsenic systems.',
  'note_type': 'Bottleneck',
  'content': 'Field evaluations and scoping reviews of rural arsenic filters in Bangladesh and '
             'South Asia (Frontiers in Environmental Science; EarthArXiv 2026) show that lab '
             'removal capacity rarely translates into sustained use once filter media saturate or '
             'community maintenance lapses.',
  'source_url': 'https://www.frontiersin.org/journals/environmental-science/articles/10.3389/fenvs.2015.00030/full',
  'author': 'Human Progress Lab',
  'slug': 'removing-arsenic-from-drinking-water-with-low-cost-rural-treatment',
  'problem_title': 'Removing arsenic from drinking water with low-cost rural treatment'},
 {'title': 'Public skepticism, fragmented state permitting rules, and high advanced-treatment '
           'energy costs slow direct potable reuse.',
  'note_type': 'Bottleneck',
  'content': 'A 2024 Journal of Responsible Innovation study on direct potable reuse highlights '
             'that while multi-barrier membrane and UV treatment meets drinking-water standards, '
             'securing durable public trust and navigating bespoke state regulatory approvals '
             'remain decisive hurdles.',
  'source_url': 'https://www.tandfonline.com/doi/full/10.1080/23299460.2024.2304382',
  'author': 'Human Progress Lab',
  'slug': 'recycling-treated-wastewater-into-safe-drinking-water',
  'problem_title': 'Recycling treated wastewater into safe drinking water'},
 {'title': 'Upfront pump financing gaps and unregulated groundwater depletion constrain '
           'sustainable smallholder solar irrigation.',
  'note_type': 'Bottleneck',
  'content': 'A 2024 Energy Strategy Reviews synthesis and a Science policy analysis warn that '
             'high upfront credit costs lock out poorer farmers in sub-Saharan Africa, while '
             'zero-marginal-cost solar pumping risks over-extracting aquifers without groundwater '
             'governance.',
  'source_url': 'https://doi.org/10.1016/j.esr.2024.101294',
  'author': 'Human Progress Lab',
  'slug': 'giving-rain-fed-smallholder-farmers-affordable-irrigation',
  'problem_title': 'Giving rain-fed smallholder farmers affordable irrigation'},
 {'title': 'Last-mile alert delivery, local language gaps, and weak emergency response plans limit '
           'lives saved by better AI forecasts.',
  'note_type': 'Bottleneck',
  'content': 'A 2025 PMC review of AI early warning systems and a Nature Communications analysis '
             'show that improved meteorological skill fails to protect vulnerable residents unless '
             'alerts reach people via trusted channels linked to pre-funded local evacuation '
             'actions.',
  'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC12637242/',
  'author': 'Human Progress Lab',
  'slug': 'giving-communities-earlier-warnings-of-floods-and-extreme-weather-with-ai-foreca',
  'problem_title': 'Giving communities earlier warnings of floods and extreme weather with AI '
                   'forecasts'},
 {'title': 'False alarms from dust/fog, remote connectivity dead zones, and stretched firefighting '
           'crews blunt early wildfire detection.',
  'note_type': 'Bottleneck',
  'content': 'A 2025 ASME Open Journal of Engineering review of wildfire detection technologies '
             'notes that camera and satellite systems still face occlusion, latency, and '
             'false-positive tradeoffs—and early alerts cannot stop ignitions without rapid '
             'initial-attack suppression capacity.',
  'source_url': 'https://asmedigitalcollection.asme.org/openengineering/article/doi/10.1115/1.4067645/1212421/A-Review-of-Technologies-for-the-Early-Detection',
  'author': 'Human Progress Lab',
  'slug': 'detecting-wildfires-early-enough-to-stop-them-from-spreading',
  'problem_title': 'Detecting wildfires early enough to stop them from spreading'},
 {'title': 'Extreme heat remains siloed outside disaster agencies, and local physiological and '
           'climate differences hinder actionable warning thresholds.',
  'note_type': 'Bottleneck',
  'content': 'A July 2024 PLOS Climate analysis identifies two structural barriers to global heat '
             'early warning systems: extreme heat has historically been siloed within the health '
             'sector rather than disaster risk reduction or meteorological agencies, and regional '
             'climate, physiological, cultural, and acclimatisation differences make locally '
             'actionable warning thresholds difficult to define.',
  'source_url': 'https://journals.plos.org/climate/article?id=10.1371/journal.pclm.0000437',
  'author': 'Human Progress Lab',
  'slug': 'warning-vulnerable-people-about-dangerous-heat-before-it-strikes',
  'problem_title': 'Warning vulnerable people about dangerous heat before it strikes'},
 {'title': 'Pelleted seaweed cut grazing-cattle methane by 37.7% in trials, but scaling and '
           'economics still need study.',
  'note_type': 'Bottleneck',
  'content': 'A December 2024 PNAS study (Meo-Filho et al.) showed that pelleted Asparagopsis '
             'taxiformis reduced enteric methane in grazing beef cattle by an average of 37.7% '
             'without harming animal performance, while noting that most earlier studies relied on '
             'daily supplementation under controlled conditions and that broader scalability and '
             'economic implications still require further study.',
  'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC11648605/',
  'author': 'Human Progress Lab',
  'slug': 'cutting-methane-emissions-from-cattle-with-feed-additives',
  'problem_title': 'Cutting methane emissions from cattle with feed additives'},
 {'title': 'Pretreatment energy, enzyme and caustic costs, and cheap virgin PET make commercial '
           'enzymatic recycling hard to finance.',
  'note_type': 'Bottleneck',
  'content': 'A May 2025 Nature Chemical Engineering paper on enzymatic PET recycling highlights '
             'that feedstock sorting, thermal/mechanical pretreatment, pH neutralization, and '
             'competition with low-cost fossil virgin resin remain major barriers to plant '
             'economics.',
  'source_url': 'https://www.nature.com/articles/s44286-025-00212-y',
  'author': 'Human Progress Lab',
  'slug': 'recycling-hard-to-recycle-pet-plastics-with-engineered-enzymes',
  'problem_title': 'Recycling hard-to-recycle PET plastics with engineered enzymes'},
 {'title': 'Sparse end-of-life EV battery volumes, hazardous transport costs, and low-value LFP '
           'chemistries squeeze recycler margins.',
  'note_type': 'Bottleneck',
  'content': "The IEA's Recycling of Critical Minerals report notes that manufacturing scrap still "
             'provides two-thirds of recycling feedstock, while fragmented collection logistics, '
             'hazmat shipping rules, and the rise of lower-metal-value LFP batteries challenge '
             'recycling economics.',
  'source_url': 'https://www.iea.org/reports/recycling-of-critical-minerals/executive-summary',
  'author': 'Human Progress Lab',
  'slug': 'recovering-critical-battery-minerals-through-large-scale-battery-recycling',
  'problem_title': 'Recovering critical battery minerals through large-scale battery recycling'},
 {'title': 'AI predicts millions of candidate structures, but experimental synthesis, '
           'characterization accuracy, and scale-up lag far behind.',
  'note_type': 'Bottleneck',
  'content': 'A 2026 Nature Synthesis analysis on closing the synthesis gap—echoing follow-up '
             'scrutiny of autonomous-lab phase identification—shows that predicting '
             'thermodynamically stable crystals is far easier than finding reliable synthesis '
             'recipes and scaling them industrially.',
  'source_url': 'https://www.nature.com/articles/s44160-026-01027-2',
  'author': 'Human Progress Lab',
  'slug': 'discovering-useful-new-materials-faster-with-ai-and-autonomous-labs',
  'problem_title': 'Discovering useful new materials faster with AI and autonomous labs'},
 {'title': 'High renewable electricity and electrolyzer costs keep green ammonia far pricier than '
           'natural-gas fertilizer without mandates.',
  'note_type': 'Bottleneck',
  'content': "The IEA's Breakthrough Agenda Report 2025 on fertilisers finds that "
             'near-zero-emission ammonia remains uncompetitive against conventional Haber-Bosch '
             'plants at current electrolyzer capex and clean power prices, limiting firm long-term '
             'offtake.',
  'source_url': 'https://www.iea.org/reports/breakthrough-agenda-report-2025/fertilisers',
  'author': 'Human Progress Lab',
  'slug': 'producing-nitrogen-fertilizer-with-low-carbon-ammonia',
  'problem_title': 'Producing nitrogen fertilizer with low-carbon ammonia'},
 {'title': 'Upfront machine prices ($500,000+ per unit) and slow field coverage restrict laser '
           'weeders to high-value specialty farms.',
  'note_type': 'Bottleneck',
  'content': 'A June 2025 PMC field comparison of deep-learning laser weeding against herbicides '
             'notes that unit capital costs starting around $500,000, alongside power demands and '
             'throughput limits across dense weed canopies, prevent adoption on smaller or '
             'lower-margin row-crop farms.',
  'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC12268811/',
  'author': 'Human Progress Lab',
  'slug': 'removing-weeds-without-herbicides-or-hand-labor-using-ai-laser-weeding-robots',
  'problem_title': 'Removing weeds without herbicides or hand labor using AI laser-weeding robots'},
 {'title': 'High device prices, spotty insurance coverage, heavy hardware, and clinician training '
           'needs restrict daily exoskeleton use.',
  'note_type': 'Bottleneck',
  'content': 'An October 2025 PMC review of robotic rehabilitation for spinal cord injury '
             'identifies steep out-of-pocket costs, inconsistent payer reimbursement, device '
             'weight/donning effort, and clinical staffing demands as the main barriers beyond '
             'specialized rehab centers.',
  'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC12599415/',
  'author': 'Human Progress Lab',
  'slug': 'restoring-mobility-for-people-with-paralysis-using-wearable-robotic-exoskeletons',
  'problem_title': 'Restoring mobility for people with paralysis using wearable robotic '
                   'exoskeletons'},
 {'title': 'Severe radio-signal attenuation and spatial variability inside collapsed buildings '
           'disrupt emergency-responder communications, with implications for rescue robots.',
  'note_type': 'Bottleneck',
  'content': 'NIST Technical Note 1542, which studied radio communications for emergency '
             'responders, measured radio propagation before, during, and after a large building '
             'implosion. It documents severe radio-signal attenuation and high spatial '
             'field-strength variability with small position changes inside collapsed structures, '
             'complicating reliable wireless communications for emergency responders, with '
             'implications for wireless rescue robots.',
  'source_url': 'https://nvlpubs.nist.gov/nistpubs/Legacy/TN/nbstechnicalnote1542.pdf',
  'author': 'Human Progress Lab',
  'slug': 'searching-collapsed-buildings-for-disaster-survivors-with-robots',
  'problem_title': 'Searching collapsed buildings for disaster survivors with robots'},
 {'title': 'Setup and charging burden, rigid nursing-home workflows, high purchase costs, and '
           'safety rules slow elder-care robot adoption.',
  'note_type': 'Bottleneck',
  'content': 'A March 2025 International Journal of Social Robotics study and a 2024 PMC '
             'geriatric-care review found that care robots often add setup, charging, and '
             'supervision tasks to already stretched staff unless facilities redesign workflows '
             'and fund dedicated support.',
  'source_url': 'https://link.springer.com/article/10.1007/s12369-025-01226-5',
  'author': 'Human Progress Lab',
  'slug': 'supporting-overstretched-elder-care-workers-with-care-robots',
  'problem_title': 'Supporting overstretched elder-care workers with care robots'},
 {'title': 'Scarce continuous sign-language datasets and poor tracking of facial/non-manual '
           'grammar keep AI sign translation unreliable.',
  'note_type': 'Bottleneck',
  'content': 'Research presented at the LREC 2026 Sign Language Workshop (ACL Anthology) '
             'highlights that most vision models miss non-manual grammatical signals—facial '
             'expressions, head tilt, and torso movement—and lack large, diverse continuous '
             'signing corpora across regional sign languages.',
  'source_url': 'https://aclanthology.org/2026.signlang-1.6.pdf',
  'author': 'Human Progress Lab',
  'slug': 'making-phones-and-learning-tools-accessible-to-sign-language-users',
  'problem_title': 'Making phones and learning tools accessible to sign language users'},
 {'title': 'Teachers spend significant time fact-checking AI outputs and aligning generic plans to '
           'local curricula and student needs.',
  'note_type': 'Bottleneck',
  'content': "RAND's K-12 AI survey and a 2026 Frontiers in Education systematic review find that "
             'while LLMs draft materials quickly, quality-assurance review, hallucinations, local '
             'standards alignment, and lack of district training blunt net time savings.',
  'source_url': 'https://www.frontiersin.org/journals/education/articles/10.3389/feduc.2026.1733861/full',
  'author': 'Human Progress Lab',
  'slug': 'reducing-teacher-workload-with-ai-lesson-planning-assistants',
  'problem_title': 'Reducing teacher workload with AI lesson-planning assistants'},
 {'title': 'Severe shortages of transcribed audio, dialect diversity, and evaluation benchmarks '
           'keep error rates high for minoritized languages.',
  'note_type': 'Bottleneck',
  'content': 'Low-resource ASR studies (ACL RepL4NLP 2025; arXiv 2025) show that pre-trained '
             'multilingual speech models still degrade sharply on languages with scarce labeled '
             'transcripts, code-switching, and non-standardized orthographies.',
  'source_url': 'https://arxiv.org/html/2506.17459v1',
  'author': 'Human Progress Lab',
  'slug': 'making-speech-technology-work-for-low-resource-languages',
  'problem_title': 'Making speech technology work for low-resource languages'},
 {'title': 'Confident hallucinations, camera-aiming friction, and latency make blind users unable '
           'to trust AI for safety-critical tasks.',
  'note_type': 'Bottleneck',
  'content': 'A 2025 PMC study of visually impaired smartphone users interacting with multimodal '
             'LLMs found that models frequently misread user intent or hallucinate visual details '
             'with high confidence, limiting safe reliance for medication labels, navigation, or '
             'hazards.',
  'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC12338113/',
  'author': 'Human Progress Lab',
  'slug': 'helping-blind-and-low-vision-people-understand-the-visual-world-with-ai',
  'problem_title': 'Helping blind and low-vision people understand the visual world with AI'},
 {'title': 'Strict NBIS inspection rules, airspace waivers, and unintegrated DOT asset databases '
           'slow routine drone-and-AI inspections.',
  'note_type': 'Bottleneck',
  'content': 'National Academies (NCHRP) guidance on UAS bridge inspections notes that while '
             'drones capture high-resolution element data safely, agency compliance with National '
             'Bridge Inspection Standards, FAA waivers, pilot certification, and legacy data '
             'pipelines slow mainstream adoption.',
  'source_url': 'https://www.nationalacademies.org/read/27881/chapter/4',
  'author': 'Human Progress Lab',
  'slug': 'inspecting-aging-bridges-and-roads-faster-and-more-consistently',
  'problem_title': 'Inspecting aging bridges and roads faster and more consistently'},
 {'title': 'Missing utility microgrid tariffs, slow interconnection approvals, and unvalued '
           'resilience benefits block community projects.',
  'note_type': 'Bottleneck',
  'content': 'A Frontiers in Climate analysis of California community microgrids found that '
             'utilities lack standardized microgrid interconnection tariffs or compensation for '
             'outage-resilience value, making multi-customer community projects hard to finance '
             'and permit.',
  'source_url': 'https://www.frontiersin.org/journals/climate/articles/10.3389/fclim.2023.1145231/full',
  'author': 'Human Progress Lab',
  'slug': 'keeping-power-on-during-disasters-with-resilient-community-microgrids',
  'problem_title': 'Keeping power on during disasters with resilient community microgrids'},
 {'title': 'High upfront installation costs, unfavorable electricity-to-gas price ratios, and '
           'skilled installer shortages stall heat pumps.',
  'note_type': 'Bottleneck',
  'content': "The IEA's Heat Pump Monitor 2026 and Future of Heat Pumps barrier analysis show that "
             'higher retail equipment/retrofit costs, taxes that make electricity far pricier than '
             'gas, and shortages of trained HVAC installers curb residential and district '
             'rollouts.',
  'source_url': 'https://www.iea.org/reports/heat-pump-monitor-2026/key-findings',
  'author': 'Human Progress Lab',
  'slug': 'decarbonizing-heating-with-heat-pumps-and-cleaner-district-heating',
  'problem_title': 'Decarbonizing heating with heat pumps and cleaner district heating'},
 {'title': 'Unfunded recurring bandwidth costs, unreliable rural electricity, and low-capacity '
           'links undermine remote school connectivity.',
  'note_type': 'Bottleneck',
  'content': 'ITU and UNICEF Giga case studies (Kenya, Lesotho) show that capital grants alone '
             'fail when schools lack reliable grid/solar power and ministries cannot sustain '
             'recurring monthly bandwidth opex, leaving rural links intermittent or too slow for '
             'classrooms.',
  'source_url': 'https://www.itu.int/dms_pub/itu-d/opb/pref/D-PREF-EF.BB.CONN-2023-PDF-E.pdf',
  'author': 'Human Progress Lab',
  'slug': 'connecting-remote-schools-and-communities-to-reliable-internet',
  'problem_title': 'Connecting remote schools and communities to reliable internet'},
 {'title': 'Low-resource clinics lack simple point-of-care diagnostics, bacterial-vs-viral '
           'biomarker tests, and culture-free bloodstream platforms for priority drug-resistant '
           'pathogens.',
  'note_type': 'Bottleneck',
  'content': "WHO's October 2, 2025 landscape analysis of in vitro diagnostics for bacterial "
             'priority pathogens identifies persistent frontline gaps—especially in low- and '
             'middle-income countries—including no multiplex platforms for intermediate (level II) '
             'labs to identify bloodstream infections directly from whole blood without culture, '
             'insufficient access to bacterial-vs-viral biomarker tests (such as CRP and '
             'procalcitonin), and limited simple point-of-care tools for primary and secondary '
             'care.',
  'source_url': 'https://www.who.int/news/item/02-10-2025-who-releases-new-reports-on-new-tests-and-treatments-in-development-for-bacterial-infections',
  'author': 'Human Progress Lab',
  'slug': 'antimicrobial-resistance',
  'problem_title': 'Antimicrobial resistance'},
 {'title': 'Current direct air capture costs USD 500–1,900 per tonne of CO₂ because capturing '
           '420–430 ppm atmospheric CO₂ requires high energy to process massive air volumes.',
  'note_type': 'Bottleneck',
  'content': "IEA's October 27, 2025 carbon removal innovation analysis notes that cost remains "
             'one of the most important barriers to scaling industrial CDR: because atmospheric '
             'CO₂ concentration is only 420–430 ppm, direct air capture requires large amounts of '
             'energy to process huge volumes of air, leaving current DAC projects at an estimated '
             'USD 500–1,900 per tonne of CO₂.',
  'source_url': 'https://www.iea.org/commentaries/driving-down-the-cost-of-carbon-removal-why-innovation-matters',
  'author': 'Human Progress Lab',
  'slug': 'carbon-dioxide-removal-at-scale',
  'problem_title': 'Carbon dioxide removal at scale'}]

EXISTING_PROBLEM_UPDATES = [{'title': 'Form Energy raises $750M Series G (Aug 2026) to scale 100-hour iron-air battery '
           'manufacturing',
  'note_type': 'Existing Work',
  'content': 'On August 12, 2026, Form Energy announced $750 million in Series G financing to '
             'expand iron-air battery manufacturing at Form Factory 1 in Weirton, West Virginia '
             'and accelerate commercial deployments of its 100-hour multi-day storage systems.',
  'source_url': 'https://formenergy.com/form-energy-secures-750m-in-series-g-financing/',
  'author': 'Form Energy',
  'slug': 'long-duration-energy-storage',
  'problem_title': 'Long-duration energy storage'},
 {'title': 'CATL Naxtra sodium-ion battery reaches GWh-scale mass production with 60 GWh deal',
  'note_type': 'Existing Work',
  'content': "Reported in August 2026, CATL's Naxtra sodium-ion battery reached GWh-scale mass "
             'production alongside a 60 GWh supply agreement with HyperStrong—the largest '
             'commercial sodium-ion battery supply deal recorded to date.',
  'source_url': 'https://www.batterytechonline.com/design-manufacturing/how-catl-moved-sodium-ion-batteries-from-lab-chemistry-to-gwh-scale-reality',
  'author': 'Battery Technology / CATL',
  'slug': 'reducing-dependence-on-lithium-with-sodium-ion-batteries',
  'problem_title': 'Reducing dependence on lithium with sodium-ion batteries'},
 {'title': "U.S. NRC issues construction permit (CPAR-1) for TerraPower's Kemmerer Unit 1 Natrium "
           'reactor',
  'note_type': 'Existing Work',
  'content': 'On March 9, 2026, the U.S. Nuclear Regulatory Commission issued construction permit '
             "CPAR-1 to TerraPower's subsidiary (US SFR Owner, LLC) authorizing nuclear "
             'construction of Kemmerer Power Station Unit 1 in Wyoming, followed on March 31, 2026 '
             "by the University of Illinois's microreactor construction permit application.",
  'source_url': 'https://www.nrc.gov/reactors/new-reactors/advanced/highlights/index',
  'author': 'U.S. Nuclear Regulatory Commission (NRC)',
  'slug': 'building-advanced-nuclear-reactors-that-are-cheaper-and-safer-to-deploy',
  'problem_title': 'Building advanced nuclear reactors that are cheaper and safer to deploy'},
 {'title': 'Carbios advances Longlaville plant financing while ending Wankai partnership (Nov '
           '2026)',
  'note_type': 'Existing Work',
  'content': 'On November 26, 2026, Carbios announced new financing milestones for its flagship '
             'Longlaville, France enzymatic PET recycling plant while discontinuing its '
             "collaboration with China's Wankai amid a volatile economic environment—illustrating "
             'the capital challenges of first-of-a-kind bio-recycling plants.',
  'source_url': 'https://www.carbios.com/en/carbios-provides-an-update-on-its-projects/',
  'author': 'Carbios',
  'slug': 'recycling-hard-to-recycle-pet-plastics-with-engineered-enzymes',
  'problem_title': 'Recycling hard-to-recycle PET plastics with engineered enzymes'},
 {'title': 'FDA approves two new oral antibiotics (Nuzolvence/zoliflodacin and '
           'Blujepa/gepotidacin) for gonorrhea (Dec 2025)',
  'note_type': 'Existing Work',
  'content': 'On December 11–12, 2025, the U.S. FDA approved two new oral therapies for '
             'uncomplicated urogenital gonorrhea—Blujepa (gepotidacin) and Nuzolvence '
             '(zoliflodacin)—providing the first new oral antibiotic options in decades against a '
             'high-priority drug-resistant pathogen.',
  'source_url': 'https://www.fda.gov/news-events/press-announcements/fda-approves-two-oral-therapies-treat-gonorrhea',
  'author': 'U.S. FDA',
  'slug': 'antimicrobial-resistance',
  'problem_title': 'Antimicrobial resistance'},
 {'title': 'Occidental completes STRATOS Phase 2 DAC construction in West Texas while disclosing '
           'startup facility delay (May 2026)',
  'note_type': 'Research Note',
  'content': "During Occidental Petroleum's Q1 2026 earnings call (May 2026), management reported "
             'that Phase 2 construction (a second 250,000 tons/year train) at the STRATOS direct '
             'air capture plant is complete and DAC technology performed as expected in '
             'commissioning, while disclosing a facility issue that may delay full operations.',
  'source_url': 'https://www.geocdr.com/2026/05/occidental-says-stratos-dac-technology-performed-as-expected-but-facility-issue-may-delay-operations.html',
  'author': 'geoCDR News / Occidental',
  'slug': 'carbon-dioxide-removal-at-scale',
  'problem_title': 'Carbon dioxide removal at scale'},
 {'title': "FDA issues 'no questions' GRAS letter (GRN 1241) to Verley for precision-fermented "
           'dairy whey proteins (Oct 2025)',
  'note_type': 'Existing Work',
  'content': "In September–October 2025, French startup Verley received an FDA 'no questions' GRAS "
             'letter (GRN 1241) for its precision-fermented dairy whey proteins FermWhey Native '
             'and FermWhey MicroStab, expanding U.S. regulatory clearance beyond first-mover '
             'Perfect Day.',
  'source_url': 'https://www.foodnavigator.com/Article/2025/10/10/fda-sends-no-questions-letter-to-verley-for-precision-fermentation-dairy-proteins/',
  'author': 'FoodNavigator / U.S. FDA',
  'slug': 'making-animal-free-dairy-proteins-at-scale-through-precision-fermentation',
  'problem_title': 'Making animal-free dairy proteins at scale through precision fermentation'},
 {'title': 'Stegra closes €1.4 billion financing round led by Wallenberg Investments consortium '
           'for Boden green steel plant (June 2026)',
  'note_type': 'Existing Work',
  'content': 'On June 24, 2026, Stegra announced the closing of a €1.4 billion financing round led '
             'by a Wallenberg Investments consortium (including IMAS, Temasek, Bolero, and '
             'SEB-Stiftelsen) alongside existing lenders to fund completion of its green-hydrogen '
             'steel plant in Boden, Sweden.',
  'source_url': 'https://stegra.com/en/news-and-stories/stegra-announces-closing-of-14-billion-financing-round',
  'author': 'Stegra',
  'slug': 'making-steel-without-coal-using-green-hydrogen',
  'problem_title': 'Making steel without coal using green hydrogen'},
 {'title': 'LONGi sets certified 35.5% world record for crystalline silicon-perovskite tandem '
           'solar cell efficiency (July 2026)',
  'note_type': 'Existing Work',
  'content': 'On July 14, 2026, LONGi announced that its independently developed crystalline '
             'silicon-perovskite tandem solar cell achieved 35.5% conversion efficiency certified '
             'by the European Solar Test Installation (ESTI), advancing beyond its 33.9% (Nov '
             '2023) and 34.6% (June 2024) benchmarks.',
  'source_url': 'https://www.longi.com/en/news/crystalline-silicon-perovskite-tandem-solar-cell-new-world-efficiency-2026/',
  'author': 'LONGi',
  'slug': 'raising-solar-panel-efficiency-with-perovskite-silicon-tandem-cells',
  'problem_title': 'Raising solar panel efficiency with perovskite-silicon tandem cells'},
 {'title': "Helion's Polaris prototype becomes first private fusion machine to demonstrate "
           'measurable D-T fusion and 150M °C plasma (Feb 2026)',
  'note_type': 'Existing Work',
  'content': 'On February 13, 2026, Helion announced that its seventh-generation Polaris prototype '
             'became the first privately developed fusion machine to demonstrate measurable '
             'deuterium-tritium (D-T) fusion and reach plasma temperatures of 150 million degrees '
             'Celsius.',
  'source_url': 'https://www.helionenergy.com/newsroom/helion-achieves-new-fusion-energy-milestones',
  'author': 'Helion Energy',
  'slug': 'demonstrating-net-energy-fusion-power-for-clean-firm-electricity',
  'problem_title': 'Demonstrating net-energy fusion power for clean, firm electricity'},
 {'title': 'Tokamak Energy completes 14-month Demo4 HTS fusion magnet campaign at 13.7 Tesla (Sept '
           '2026)',
  'note_type': 'Existing Work',
  'content': 'On September 9, 2026, Tokamak Energy announced completion of a 14-month test '
             'campaign on its Demo4 high-temperature superconducting (HTS) fusion magnet system, '
             'reaching a peak magnetic field of 13.7 Tesla and operating toroidal field coils at '
             "5,600 Amps to support UK Fusion Energy's STEP Fusion programme.",
  'source_url': 'https://tokamakenergy.com/2026/09/09/tokamak-energy-completes-world-leading-fusion-magnet-campaign-validating-technology-for-commercial-hts-systems/',
  'author': 'Tokamak Energy',
  'slug': 'demonstrating-net-energy-fusion-power-for-clean-firm-electricity',
  'problem_title': 'Demonstrating net-energy fusion power for clean, firm electricity'},
 {'title': 'EU Innovation Fund IF25 Hydrogen Auction signs €271M in grants for 5 projects '
           'alongside >€1.7B in national hydrogen support (Dec 2026)',
  'note_type': 'Existing Work',
  'content': 'On December 2, 2026, CINEA reported that five renewable/low-carbon hydrogen projects '
             'across four EEA countries signed €271 million in grant agreements under the IF25 '
             'Hydrogen Auction—representing over 138 MWe of electrolyser capacity and more than '
             '189 kt of RFNBO hydrogen over 10 years, including two projects supplying maritime or '
             'aviation—while seven additional hydrogen projects will receive over €1.7 billion via '
             "national 'Auctions-as-a-Service' funding.",
  'source_url': 'https://cinea.ec.europa.eu/news-events/news/innovation-fund-awards-eur543-million-almost-50-heat-and-hydrogen-projects-2026-12-02_en',
  'author': 'European Climate, Infrastructure and Environment Executive Agency (CINEA)',
  'slug': 'producing-low-emissions-hydrogen-cheaply-enough-to-decarbonize-industry',
  'problem_title': 'Producing low-emissions hydrogen cheaply enough to decarbonize industry'}]

REJECTED_EXISTING_PROBLEM_UPDATES = [{'slug': 'demonstrating-net-energy-fusion-power-for-clean-firm-electricity',
  'title': 'U.S. DOE releases Fusion Science and Technology Roadmap for commercial power plants',
  'source_url': 'https://www.energy.gov/articles/energy-department-announces-fusion-science-and-technology-roadmap-accelerate-commercial',
  'problem_id': 19},
 {'slug': 'detecting-methane-super-emitters-from-space-so-leaks-can-be-fixed',
  'title': 'IEA May 2026 analysis finds only ~12% of UN MARS satellite alerts received a response '
           'in 2025',
  'source_url': 'https://www.iea.org/reports/responding-to-satellite-notifications-from-the-methane-alert-and-response-system',
  'problem_id': 30},
 {'slug': 'recovering-critical-battery-minerals-through-large-scale-battery-recycling',
  'title': 'Redwood Materials begins critical battery materials recovery in South Carolina',
  'source_url': 'https://www.redwoodmaterials.com/news/redwood-begins-critical-materials-recovery-in-south-carolina/',
  'problem_id': 37}]

REJECTED_GRANTS = [{'funder': 'Wellcome Trust', 'grant_name': 'Wellcome Discovery Awards'},
 {'funder': 'Innovation Fund Denmark (Danmarks Innovationsfond)',
  'grant_name': 'Grand Solutions 2027 (Phase 1): Green research, technology and innovation'}]

SKIPPED_DUPLICATE_CANDIDATES = [{'problem_id': 8,
  'candidate_url': 'https://insilico.com/news/isn1009261-insilico-medicine-doses-first-patient-genesis-ipf-3',
  'problem_title': 'Discovering new medicines faster with AI-driven drug design'},
 {'problem_id': 10,
  'candidate_url': 'https://www.who.int/publications/i/item/9789240110373',
  'problem_title': 'Finding undiagnosed tuberculosis with AI reading of chest X-rays'},
 {'problem_id': 22,
  'candidate_url': 'https://fervoenergy.com/fervo-energy-declares-commercial-operation-at-cape-station-ahead-of-schedule-leading-the-race-for-next-generation-geothermal-energy/',
  'problem_title': 'Making clean, firm power widely available with enhanced geothermal systems'},
 {'problem_id': 35,
  'candidate_url': 'https://www.morningstar.com/news/business-wire/20261220860017/brimstone-announces-that-doe-restored-189m-award',
  'problem_title': 'Producing low-carbon cement and concrete at commercial scale'},
 {'problem_id': 14,
  'candidate_url': 'https://www.nature.com/articles/d44151-025-00078-2',
  'problem_title': 'Breeding climate- and stress-tolerant staple crops with genome editing'},
 {'problem_id': 4,
  'candidate_url': 'https://journals.plos.org/water/article?id=10.1371/journal.pwat.0000486',
  'problem_title': 'Safe drinking water and sanitation access'}]

NEW_PROBLEM_SLUGS = tuple(p['slug'] for p in NEW_PROBLEMS)


def catalog_description(problem: dict) -> str:
    """Keep the catalog description crisp and append existing work once."""
    description = (problem.get("description") or "").strip()
    existing = (problem.get("existing_work") or "").strip()
    if not existing:
        return description
    paragraph = "Existing work: " + existing.rstrip(".") + "."
    if paragraph in description or existing in description:
        return description
    if description:
        return description + "\n\n" + paragraph
    return paragraph
