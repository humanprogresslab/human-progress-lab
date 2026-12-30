"""Accepted unpublished catalog drafts from batches 004, 005, and 006-r2.

These payloads are applied once by ``db.seed_accepted_catalog_drafts_v2``
(marker ``seed_accepted_catalog_drafts_v2``). Problems are matched by slug so
curator edits are never overwritten. Internal review fields from the draft
bundles are omitted.

VP / CPO decisions applied:
- Batch 004: seed the 16 Add items; exclude the rejected CooperVision grant.
- Batch 005: seed the Add items except ``watchlist_grants``.
- Batch 006-r2: seed the revised drowning problem, the other Add items, and
  both grants, including the CDC eligibility statement.

Grants are stored in the separate ``grants`` table, not on the problem tracker.
Skipped duplicate candidates are not seeded.
"""
from __future__ import annotations

ACCEPTED_CATALOG_SEED_V2_KEY = "seed_accepted_catalog_drafts_v2"

NEW_PROBLEMS = [{'slug': 'reducing-preterm-newborn-deaths-with-immediate-kangaroo-mother-care',
  'title': 'Reducing deaths among preterm and low-birth-weight newborns with immediate '
           'kangaroo mother care',
  'description': 'An estimated 13.4 million babies were born preterm in 2020. '
                 'Complications of preterm birth were responsible for approximately '
                 '900,000 deaths in 2019, making them the leading cause of death among '
                 'children under 5. In low-income settings, half of the babies born at '
                 'or below 32 weeks die because of a lack of feasible, cost-effective '
                 'care such as warmth, breastfeeding support, and basic care for '
                 'infections and breathing difficulties.',
  'existing_work': "WHO's 2022 recommendations include kangaroo mother care "
                   'immediately after birth. A multicountry implementation research '
                   'study is developing a model for integrating immediate kangaroo '
                   'mother care into level 2 special newborn care units in Bangladesh, '
                   'Ethiopia, India, and Nigeria.',
  'domain': 'Health',
  'status': 'Open',
  'priority': 'High',
  'stage': 'Scaling',
  'progress': 45,
  'source_links': ['https://www.who.int/news-room/fact-sheets/detail/preterm-birth',
                   'https://europepmc.org/article/PMC/PMC8108485',
                   'https://europepmc.org/article/PMC/PMC13332074',
                   'https://europepmc.org/article/PMC/PMC12833039'],
  'research_notes': [{'title': 'WHO recommends immediate kangaroo mother care and '
                               'other interventions for preterm and low-birth-weight '
                               'babies',
                      'note_type': 'Existing Work',
                      'content': "WHO's 2022 recommendations reflect evidence that "
                                 'kangaroo mother care immediately after birth, early '
                                 'initiation of breastfeeding, continuous positive '
                                 'airway pressure (CPAP), and medicines such as '
                                 'caffeine for breathing problems can substantially '
                                 'reduce mortality in preterm and low-birth-weight '
                                 'babies. WHO says mothers and newborns should remain '
                                 'together from birth unless the baby is critically '
                                 'ill.',
                      'source_url': 'https://www.who.int/news-room/fact-sheets/detail/preterm-birth',
                      'author': 'World Health Organization'},
                     {'title': 'Immediate kangaroo mother care lowered 28-day '
                               'mortality in a trial across five countries',
                      'note_type': 'Paper',
                      'content': 'A randomized trial published in the New England '
                                 'Journal of Medicine in 2021 enrolled 3,211 infants '
                                 'weighing 1.0 to 1.799 kg in Ghana, India, Malawi, '
                                 'Nigeria, and Tanzania. Death within 28 days occurred '
                                 'in 12.0% of infants given immediate kangaroo mother '
                                 'care and 15.7% of those given conventional care '
                                 'until stabilization. The difference in deaths within '
                                 'the first 72 hours was not statistically '
                                 'significant.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC8108485',
                      'author': 'WHO Immediate KMC Study Group (New England Journal of '
                                'Medicine)'},
                     {'title': 'A four-country study is testing how to integrate '
                               'immediate kangaroo mother care into newborn units',
                      'note_type': 'Research Note',
                      'content': 'A protocol published in July 2026 describes a study '
                                 'at six sites in Bangladesh, Ethiopia, India, and '
                                 'Nigeria. It will develop and evaluate a model for '
                                 'integrating immediate kangaroo mother care into '
                                 'routine care in level 2 special newborn care units, '
                                 'starting with formative research on barriers and '
                                 'facilitators. The publication is a protocol and does '
                                 'not report results.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC13332074',
                      'author': 'iKMC-IR Study Group et al. (Gates Open Research)'},
                     {'title': 'Studies in low- and middle-income countries report '
                               'staff shortages and limited parental knowledge as '
                               'barriers to kangaroo mother care in NICUs',
                      'note_type': 'Bottleneck',
                      'content': 'A January 2026 scoping review of 16 studies on '
                                 'kangaroo mother care in neonatal intensive care '
                                 'units grouped barriers into hospital, parental, '
                                 'sociocultural, and financial factors. Among the '
                                 'reviewed studies, shortages of medical staff, '
                                 "parents' lack of knowledge or practice, and the "
                                 'absence of a cost-sharing mechanism were reported '
                                 'only in low- and middle-income countries.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC12833039',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/2/25/La_m%C3%A9thode_kangourou_B%C3%A9b%C3%A9_Pr%C3%A9matur%C3%A9_Laquinitinie_Douala.jpg/1280px-La_m%C3%A9thode_kangourou_B%C3%A9b%C3%A9_Pr%C3%A9matur%C3%A9_Laquinitinie_Douala.jpg',
             'caption': 'A man holds a baby wrapped in a blue cloth against his chest '
                        'in a hospital room. Photo: Happi Raphael, CC BY-SA 4.0, via '
                        'Wikimedia Commons.'}]},
 {'slug': 'replacing-polluting-cooking-fuels-with-affordable-clean-cooking',
  'title': 'Replacing polluting cooking fuels with affordable clean cooking to cut '
           'household air pollution',
  'description': 'Around 2.1 billion people cook using open fires or inefficient '
                 'stoves fuelled by kerosene, biomass, and coal, according to WHO. '
                 'Household air pollution was responsible for an estimated 2.9 million '
                 'deaths in 2021, including over 309,000 deaths of children under 5. '
                 'Women and children bear the greatest health burden.',
  'existing_work': 'WHO provides technical support to countries on clean household '
                   'energy. The IEA tracks progress in sub-Saharan Africa and the '
                   'financial and policy commitments made at the 2024 International '
                   'Summit on Clean Cooking in Africa.',
  'domain': 'Energy',
  'status': 'Open',
  'priority': 'High',
  'stage': 'Scaling',
  'progress': 50,
  'source_links': ['https://www.who.int/news-room/fact-sheets/detail/household-air-pollution-and-health',
                   'https://www.iea.org/files/6c1a9c66-7f5b-4088-9a1b-047db029db23/CleanCookinginAfrica2026-Progressreport.pdf'],
  'research_notes': [{'title': 'WHO estimates 2.9 million deaths in 2021 from '
                               'household air pollution',
                      'note_type': 'Research Note',
                      'content': "WHO's fact sheet, updated December 16, 2025, "
                                 'attributes an estimated 2.9 million deaths in 2021 '
                                 'to household air pollution. It lists solar, '
                                 'electricity, biogas, LPG, natural gas, alcohol '
                                 'fuels, and biomass stoves meeting WHO emission '
                                 'targets among cleaner options. At current rates, '
                                 'nearly 1.8 billion people are expected to still lack '
                                 'clean cooking in 2030.',
                      'source_url': 'https://www.who.int/news-room/fact-sheets/detail/household-air-pollution-and-health',
                      'author': 'World Health Organization'},
                     {'title': 'IEA finds clean cooking access rising in sub-Saharan '
                               'Africa but not keeping pace with population growth',
                      'note_type': 'Research Note',
                      'content': "The IEA's July 2026 progress report says the share "
                                 'of people with clean cooking access in sub-Saharan '
                                 'Africa almost doubled since 2010, but this was '
                                 'insufficient to offset rapid population growth. '
                                 'Roughly three in every four households in the region '
                                 'lack access. In Asia, major government programmes '
                                 'subsidising stoves and fuels were the primary '
                                 'drivers of progress.',
                      'source_url': 'https://www.iea.org/files/6c1a9c66-7f5b-4088-9a1b-047db029db23/CleanCookinginAfrica2026-Progressreport.pdf',
                      'author': 'International Energy Agency (IEA)'},
                     {'title': 'Many sub-Saharan African households counted as having '
                               'clean cooking still use traditional biomass, partly '
                               'offsetting health benefits',
                      'note_type': 'Bottleneck',
                      'content': 'The IEA reports that fuel stacking, the concurrent '
                                 'use of multiple fuel types, is widespread across '
                                 'sub-Saharan Africa. Many households classified as '
                                 'having access to clean cooking continue to rely on '
                                 'traditional biomass for some cooking tasks, which '
                                 'partially offsets the intended health, '
                                 'environmental, and economic benefits.',
                      'source_url': 'https://www.iea.org/files/6c1a9c66-7f5b-4088-9a1b-047db029db23/CleanCookinginAfrica2026-Progressreport.pdf',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/7/7f/Cooking_Stoves%2C_Tigray_%2814425218394%29.jpg',
             'caption': 'Indoor clay cooking stoves with firewood and a pot over a '
                        'small fire. Photo: Rod Waddington, CC BY-SA 2.0, via '
                        'Wikimedia Commons.'}]},
 {'slug': 'recovering-rare-earth-elements-from-used-permanent-magnets',
  'title': 'Recovering rare earth elements from used permanent magnets in motors, wind '
           'turbines, and electronics',
  'description': 'Permanent magnets account for around 95% of total rare earth '
                 'consumption by value and are used in electric vehicles, wind '
                 'turbines, industrial motors, and medical equipment. In 2024, China '
                 'accounted for 91% of global refined output of magnet rare earths and '
                 '94% of sintered permanent magnet production. Recycling end-of-life '
                 'magnets could diversify supply and reduce the need for new mining.',
  'existing_work': 'The IEA reports that emerging industry players and new '
                   'technologies are improving the prospects for rare earth magnet '
                   'recycling, supported by stronger circularity policies and '
                   'expanding regional magnet manufacturing.',
  'domain': 'Materials',
  'status': 'Open',
  'priority': 'Medium',
  'stage': 'Piloting',
  'progress': 20,
  'source_links': ['https://www.iea.org/reports/rare-earth-elements/executive-summary',
                   'https://ewastemonitor.info/the-global-e-waste-monitor-2024/',
                   'https://www.iea.org/reports/recycling-of-critical-minerals/executive-summary'],
  'research_notes': [{'title': 'IEA estimates recycling could lower the need for '
                               'primary rare earth supply by up to 35% by 2050',
                      'note_type': 'Research Note',
                      'content': "The IEA's 2026 report on rare earth elements says "
                                 'recycling could lower the need for primary supply by '
                                 'up to 35% by 2050. Manufacturing scrap currently '
                                 'accounts for most secondary supply and is heavily '
                                 'concentrated in China. Growing end-of-life volumes '
                                 'from electric vehicle motors, wind turbines, and '
                                 'electronic waste offer an additional opportunity.',
                      'source_url': 'https://www.iea.org/reports/rare-earth-elements/executive-summary',
                      'author': 'International Energy Agency (IEA)'},
                     {'title': 'Only 1% of rare earth element demand was met by '
                               'e-waste recycling',
                      'note_type': 'Research Note',
                      'content': 'The Global E-waste Monitor 2024, from ITU and '
                                 'UNITAR, reported a record 62 million tonnes of '
                                 'e-waste in 2022, of which 22.3% was documented as '
                                 'properly collected and recycled. It stated that just '
                                 '1% of rare earth element demand is met by e-waste '
                                 'recycling.',
                      'source_url': 'https://ewastemonitor.info/the-global-e-waste-monitor-2024/',
                      'author': 'ITU and UNITAR'},
                     {'title': 'End-of-life permanent magnet recycling is constrained '
                               'by collection rates below 15% and challenging '
                               'economics',
                      'note_type': 'Bottleneck',
                      'content': "The IEA's 2024 report on recycling of critical "
                                 'minerals says most rare earth recycling feedstock '
                                 'comes from manufacturing losses, while recycling of '
                                 'end-of-life permanent magnets is constrained by low '
                                 'collection rates (below 15%) and challenging '
                                 'economics. It adds that high collection rates alone '
                                 'may not be enough, because recyclers often '
                                 'prioritise more accessible or higher-value materials '
                                 'such as copper or battery metals.',
                      'source_url': 'https://www.iea.org/reports/recycling-of-critical-minerals/executive-summary',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d3/4_Neodymium_magnets_from_hard_disks-6175.jpg/1280px-4_Neodymium_magnets_from_hard_disks-6175.jpg',
             'caption': 'Four neodymium magnets removed from hard disk drives. Photo: '
                        'Raimond Spekking, CC BY-SA 4.0, via Wikimedia Commons.'}]},
 {'slug': 'connecting-school-vision-screening-to-eyeglasses-for-children',
  'title': 'Getting eyeglasses to schoolchildren by connecting school vision screening '
           'to follow-up care',
  'description': 'Uncorrected refractive error is a leading cause of vision impairment '
                 'among both children and adults. WHO estimates that 2 out of 3 people '
                 'in low-income countries who need eyeglasses do not have access to '
                 'them. School-age children with vision impairment can experience '
                 'lower levels of educational achievement.',
  'existing_work': 'Schools run vision screening programmes, including programmes led '
                   'by teachers where eye care professionals are scarce. Some '
                   'programmes provide eyeglass prescriptions at school to improve '
                   'follow-up.',
  'domain': 'Education',
  'status': 'Open',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 40,
  'source_links': ['https://www.who.int/news-room/fact-sheets/detail/blindness-and-visual-impairment',
                   'https://europepmc.org/article/PMC/PMC13235086',
                   'https://europepmc.org/article/PMC/PMC13647025'],
  'research_notes': [{'title': 'WHO: two out of three people in low-income countries '
                               'who need eyeglasses lack access',
                      'note_type': 'Research Note',
                      'content': "WHO's February 2026 fact sheet estimates that at "
                                 'least 2.2 billion people have a near or distance '
                                 'vision impairment. It describes eyeglasses for '
                                 'refractive error and cataract surgery as among the '
                                 'most cost-effective health-care interventions, and '
                                 'notes that access to eye care varies with '
                                 'availability, affordability, and awareness.',
                      'source_url': 'https://www.who.int/news-room/fact-sheets/detail/blindness-and-visual-impairment',
                      'author': 'World Health Organization'},
                     {'title': 'Teacher-led school vision screening shows 0.70 '
                               'sensitivity and 0.96 specificity in a meta-analysis',
                      'note_type': 'Paper',
                      'content': 'An April 2026 systematic review in BMC Public Health '
                                 'compared vision screening by school teachers with '
                                 'screening by eye care professionals. Pooled results '
                                 'from seven studies gave a sensitivity of 0.70 and a '
                                 'specificity of 0.96. The authors concluded that '
                                 'teachers can be a potential workforce for early '
                                 'identification of visual impairment.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC13235086',
                      'author': 'Umesh et al. (BMC Public Health)'},
                     {'title': 'Median compliance with referrals after school vision '
                               'screening was 43.1% across studies in a 2026 review',
                      'note_type': 'Bottleneck',
                      'content': 'An October 2026 systematic review of 30 articles on '
                                 'school vision screening found real-world referral '
                                 'compliance rates with a median of 43.1% (range 12.0% '
                                 'to 79.7%). In the intervention studies reviewed, '
                                 'on-site care that provided eyeglass prescriptions at '
                                 'school achieved relatively higher compliance (51.8% '
                                 'to 96.0%).',
                      'source_url': 'https://europepmc.org/article/PMC/PMC13647025',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/a/aa/A_girl_looks_through_a_lens_to_determine_what_prescription_she_needs_for_eyeglasses_during_Operation_Pacific_Angel_2013_in_Dong_Hoi%2C_Quang_Binh_province%2C_Vietnam%2C_June_10%2C_2013_130610-F-NH180-553.jpg/1280px-thumbnail.jpg',
             'caption': 'A girl covers one eye while an examiner holds a lens in front '
                        'of her other eye. Photo: SSgt Sara Csurilla, Public domain, '
                        'via Wikimedia Commons.'}]},
 {'slug': 'restoring-degraded-mangrove-forests-for-coastal-protection',
  'title': 'Restoring degraded mangrove forests to protect coastlines, fisheries, and '
           'carbon stores',
  'description': "Mangrove forests make up less than 1% of the world's tropical "
                 'forests but shield shorelines from storms, erosion, and flooding, '
                 'store large amounts of carbon, and support fisheries. Coastal '
                 'development, overharvesting, aquaculture, agriculture, pollution, '
                 'and climate change have driven decades of losses.',
  'existing_work': 'UNEP and its partners support community-led mangrove restoration '
                   'and conservation in countries including Kenya, Costa Rica, and '
                   'Benin. The Global Mangrove Alliance promotes ecological '
                   'restoration approaches that address the causes of degradation.',
  'domain': 'Climate',
  'status': 'Open',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 40,
  'source_links': ['https://www.unep.org/en/news-and-stories/story/mangroves-are-making-comeback-heres-whats-working',
                   'https://www.mangrovealliance.org/news/ocean-day-restoration-best-practices'],
  'research_notes': [{'title': 'UNEP reports slowing global mangrove losses and '
                               'growing gains (July 2026)',
                      'note_type': 'Research Note',
                      'content': 'UNEP reported in July 2026 on a Science study that '
                                 'used satellite imagery from the 1980s to 2023. The '
                                 'study found that global mangrove losses have slowed '
                                 'dramatically while gains have increased. UNEP noted '
                                 'that satellite imagery does not reveal some threats, '
                                 'such as pollution and biodiversity loss.',
                      'source_url': 'https://www.unep.org/en/news-and-stories/story/mangroves-are-making-comeback-heres-whats-working',
                      'author': 'UN Environment Programme (UNEP)'},
                     {'title': 'Community projects in Benin and Costa Rica combine '
                               'restored water flows and planting',
                      'note_type': 'Existing Work',
                      'content': "In Benin's Mono Delta, a project supported through "
                                 "UNEP's Small Grants Programme built more than 3.6 "
                                 'kilometres of canals to restore natural water flows '
                                 'so mangroves could regenerate naturally. In Costa '
                                 "Rica's Golfo Dulce, community members planted more "
                                 'than 12,000 native seedlings, and early monitoring '
                                 'showed average seedling survival of over 80%.',
                      'source_url': 'https://www.unep.org/en/news-and-stories/story/mangroves-are-making-comeback-heres-whats-working',
                      'author': 'UN Environment Programme (UNEP)'},
                     {'title': 'Mangroves are often planted on mudflats, in seagrass '
                               'meadows, or in other sites that cannot support '
                               'long-term growth',
                      'note_type': 'Bottleneck',
                      'content': 'The Global Mangrove Alliance describes planting in '
                                 'unsuitable locations as one of the most frequent '
                                 'mistakes in mangrove restoration. In many cases, '
                                 'projects focus on ambitious planting targets rather '
                                 'than understanding why mangroves were lost. The '
                                 'Alliance recommends first identifying the causes of '
                                 'degradation and determining whether natural recovery '
                                 'is possible.',
                      'source_url': 'https://www.mangrovealliance.org/news/ocean-day-restoration-best-practices',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/1/13/Mangrove_Plantation_in_Sundarbans.jpg',
             'caption': 'People planting young mangroves along a muddy shoreline '
                        'beside rows of previously planted seedlings. Photo: '
                        'Samyuctha, CC BY-SA 4.0, via Wikimedia Commons.'}]},
 {'slug': 'eliminating-cervical-cancer-through-hpv-vaccination-and-screening',
  'title': 'Eliminating cervical cancer with HPV vaccination, screening, and early treatment',
  'description': 'England recorded zero cervical cancer deaths among women aged 20–24 '
                 'from 2020 to 2024, compared with 23.1 deaths expected without '
                 'vaccination, based on past death rates (The Lancet, 2026). '
                 'The World Health Organization (WHO) reported in November 2026 that '
                 'three in five women aged 30–49 have never been screened for cervical '
                 'cancer. There were around 604,000 new cases of cervical cancer and '
                 'around 280,000 deaths from the disease in 2024. Almost all cases are caused '
                 'by persistent infection with cancer-causing types of human '
                 'papillomavirus (HPV). The disease is largely preventable, but the '
                 'highest rates of new cases and deaths are in low- and middle-income '
                 'countries, where access to vaccination, screening, and treatment is '
                 'limited.',
  'existing_work': "The World Health Organization (WHO) global strategy targets "
                   'vaccinating 90% of girls by age 15, '
                   'screening 70% of women by ages 35 and 45, and treating 90% of '
                   'women with early cell changes that can become cancer, or with '
                   'cancer that has spread into nearby tissue. Countries including '
                   'Brazil, El Salvador, and Sierra Leone are expanding screening '
                   'based on human papillomavirus (HPV) tests.',
  'domain': 'Health',
  'status': 'Open',
  'priority': 'High',
  'stage': 'Scaling',
  'progress': 40,
  'source_links': ['https://www.who.int/news-room/fact-sheets/detail/cervical-cancer',
                   'https://doi.org/10.1016/S0140-6736(26)00918-9',
                   'https://www.who.int/news/item/17-11-2026-countries-expand-cervical-cancer-screening-and-treatment--bringing-elimination-closer',
                   'https://europepmc.org/article/PMC/PMC12911285'],
  'research_notes': [{'title': 'The World Health Organization (WHO) sets 90–70–90 targets '
                               'for eliminating cervical cancer',
                      'note_type': 'Existing Work',
                      'content': 'The World Health Organization (WHO) defines elimination '
                                 'of cervical cancer as a public health problem as '
                                 'reducing new cases to 4 or fewer per 100,000 women '
                                 'per year. Its 2030 targets are 90% of girls vaccinated '
                                 'against human papillomavirus (HPV) by '
                                 'age 15, 70% of women screened with a '
                                 'test that reliably finds the virus that can cause '
                                 'cervical cancer, and 90% of women with '
                                 'early cell changes that can become cancer, or with '
                                 'cancer that has spread into nearby tissue, treated. Self-collected '
                                 'samples for HPV testing are as reliable as samples '
                                 'collected by health-care providers.',
                      'source_url': 'https://www.who.int/news-room/fact-sheets/detail/cervical-cancer',
                      'author': 'World Health Organization'},
                     {'title': 'HPV vaccination in England was followed by a sharp '
                               'fall in cervical cancer deaths among young women',
                      'note_type': 'Paper',
                      'content': 'A 2026 Lancet analysis of population data from '
                                 'England found no cervical cancer deaths among women '
                                 'aged 20–24 between 2020 and 2024, compared with 23.1 '
                                 'deaths expected without vaccination, based on past '
                                 'death rates. Around '
                                 '88–90% of this group had been vaccinated at ages '
                                 '12–13. The authors describe this as an observational '
                                 'study, so it shows a link, not proof of cause.',
                      'source_url': 'https://doi.org/10.1016/S0140-6736(26)00918-9',
                      'author': 'Sasieni P, Falcaro M (The Lancet)'},
                     {'title': 'The World Health Organization (WHO) reports expanding '
                               'cervical cancer screening while three in five women '
                               'aged 30–49 remain unscreened',
                      'note_type': 'Research Note',
                      'content': 'In November 2026, the World Health Organization (WHO) '
                                 'reported that three in five '
                                 'women aged 30–49 have never been screened for '
                                 'cervical cancer. Only 2% of women in low- and '
                                 'middle-income countries had been screened with an '
                                 'HPV test in the preceding five years, compared with '
                                 '32% in high-income countries. The World Health '
                                 'Organization urged countries to '
                                 'reach unscreened women and ensure timely treatment '
                                 'after a positive result.',
                      'source_url': 'https://www.who.int/news/item/17-11-2026-countries-expand-cervical-cancer-screening-and-treatment--bringing-elimination-closer',
                      'author': 'World Health Organization'},
                     {'title': 'Too few trained staff, few screening services, and '
                               'long travel distances limit cervical screening in '
                               'sub-Saharan Africa',
                      'note_type': 'Bottleneck',
                      'content': 'A January 2026 review of seven studies of women\'s experiences '
                                 'in sub-Saharan Africa found that '
                                 'the most frequent health-system barriers to cervical '
                                 'cancer screening were a lack of appropriately '
                                 'trained personnel, a lack of screening services in '
                                 'health facilities, and long distances to screening '
                                 'centres. High consultation costs were also reported.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC12911285',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c8/HPV-vaccine-_Gardasil-2016JAPAN-04.jpg/1280px-HPV-vaccine-_Gardasil-2016JAPAN-04.jpg',
             'caption': "Hands hold a syringe beside a person's upper arm. The Commons "
                        'description identifies the scene as HPV vaccination with '
                        'Gardasil in Japan in 2016. Photo: melvil, CC BY-SA 4.0, via '
                        'Wikimedia Commons.'}]},
 {'slug': 'bringing-affordable-electricity-to-people-without-power',
  'title': 'Bringing affordable electricity to people living without power',
  'description': 'In 2024, 655 million people were still without electricity, 563 '
                 'million of them in Sub-Saharan Africa. The global access rate '
                 'stalled at 92%. Some people who are connected still receive '
                 'poor-quality, unreliable, or unaffordable service.',
  'existing_work': 'Mission 300, led by the World Bank Group and African Development '
                   'Bank Group, connected more than 50 million people in Africa to '
                   'electricity by June 2026, through both on-grid and off-grid '
                   'connections. That figure is progress for this initiative toward '
                   'its goal of connecting 300 million people by 2030. It is not a '
                   'measure of global electricity access.',
  'domain': 'Energy',
  'status': 'Open',
  'priority': 'High',
  'stage': 'Scaling',
  'progress': 50,
  'source_links': ['https://www.iea.org/files/5e20ffbb-fdb0-4bc4-98ea-41add3575f2f/TrackingSDG7TheEnergyProgressReport,2026.pdf',
                   'https://www.worldbank.org/en/news/press-release/2026/06/16/under-mission-300-a-new-way-of-doing-business-connects-over-50-million-people-to-electricity-across-africa'],
  'research_notes': [{'title': '2026 report on progress toward electricity for all: 655 million people lacked '
                               'electricity in 2024',
                      'note_type': 'Research Note',
                      'content': 'The 2026 report on progress toward electricity for all states '
                                 'that 655 million people lacked electricity in 2024. '
                                 'Nigeria, the Democratic Republic of Congo, and '
                                 'Ethiopia account for about one-third of the global '
                                 'deficit. The report says investment in electricity '
                                 'access remains far below what is needed for '
                                 'universal access by 2030.',
                      'source_url': 'https://www.iea.org/files/5e20ffbb-fdb0-4bc4-98ea-41add3575f2f/TrackingSDG7TheEnergyProgressReport,2026.pdf',
                      'author': 'International Energy Agency, International Renewable '
                                'Energy Agency, United Nations Statistics Division, '
                                'World Bank, and World Health Organization'},
                     {'title': 'Mission 300 connects over 50 million people to '
                               'electricity across 40 countries',
                      'note_type': 'Existing Work',
                      'content': 'On June 16, 2026, the World Bank Group and the '
                                 'African Development Bank Group announced that '
                                 'Mission 300 had connected over 50 million people to '
                                 'electricity across 40 countries in Africa. That '
                                 'figure is progress for this initiative toward its '
                                 'goal of connecting 300 million people by 2030. It '
                                 'is not a measure of global electricity access. The '
                                 'initiative combines government reforms with grants, '
                                 'guarantees, and concessional loans, meaning loans '
                                 'offered on better-than-market terms. In Ethiopia, 4.6 '
                                 'million people were connected, supported by reforms '
                                 'that made grid connections more affordable.',
                      'source_url': 'https://www.worldbank.org/en/news/press-release/2026/06/16/under-mission-300-a-new-way-of-doing-business-connects-over-50-million-people-to-electricity-across-africa',
                      'author': 'World Bank Group'},
                     {'title': 'Globally, only 22% of households without electricity '
                               'earn enough to pay for basic service',
                      'note_type': 'Bottleneck',
                      'content': 'The 2026 report on progress toward electricity for all '
                                 'identifies affordability as the primary barrier to '
                                 'electricity access: globally, only 22% of households '
                                 'without access earn enough to meet the monthly '
                                 'payment required for basic services. It calls for '
                                 'lower prices on a basic amount of electricity, help '
                                 'from other customers\' bills, and support aimed at '
                                 'households that cannot afford service.',
                      'source_url': 'https://www.iea.org/files/5e20ffbb-fdb0-4bc4-98ea-41add3575f2f/TrackingSDG7TheEnergyProgressReport,2026.pdf',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/5/5c/Nyanza.jpg/1280px-Nyanza.jpg',
             'caption': 'Two workers install solar panels on a green metal roof while '
                        'a crowd stands below. The Commons description identifies the '
                        'site as Nyanza Primary School in Uganda. Photo: Lior '
                        'Sperandeo, CC BY-SA 4.0, via Wikimedia Commons.'}]},
 {'slug': 'reaching-children-with-severe-wasting-with-therapeutic-food',
  'title': 'Treating every child with severe wasting using ready-to-use therapeutic '
           'food',
  'description': 'More than 12 million children under five suffer from severe acute '
                 'malnutrition, the deadliest form of malnutrition. Children with '
                 'wasting are too thin and have weak immune systems, leaving them '
                 'vulnerable to disease, developmental delays, and death. UNICEF '
                 'reports that only one in three children with severe wasting receives '
                 'the timely treatment and care they need.',
  'existing_work': "UNICEF supplies nearly 80% of the world's ready-to-use therapeutic "
                   'food (RUTF) and supports governments in integrating early '
                   'detection and treatment into health facilities and communities.',
  'domain': 'Food',
  'status': 'Open',
  'priority': 'High',
  'stage': 'Scaling',
  'progress': 35,
  'source_links': ['https://www.unicef.org/supply/ready-use-therapeutic-food-rutf',
                   'https://www.unicef.org/nutrition/child-wasting',
                   'https://europepmc.org/article/PMC/PMC13320365'],
  'research_notes': [{'title': 'Ready-to-use therapeutic food lets most children with '
                               'severe malnutrition recover at home',
                      'note_type': 'Existing Work',
                      'content': 'UNICEF reports that nine out of ten children who '
                                 'receive RUTF recover within a few weeks. The '
                                 'nutrient-dense paste needs no cooking or '
                                 'refrigeration and has a shelf life of two years. '
                                 'Children with medical complications and poor '
                                 'appetite still require hospital care. In 2023 and '
                                 '2024, UNICEF delivered an average of 955 million '
                                 'sachets a year, enough to treat more than 6 million '
                                 'children annually.',
                      'source_url': 'https://www.unicef.org/supply/ready-use-therapeutic-food-rutf',
                      'author': 'UNICEF'},
                     {'title': 'UNICEF is developing RUTF formulations that use '
                               'alternative ingredients',
                      'note_type': 'Research Note',
                      'content': 'Milk powder and peanuts account for about two-thirds '
                                 'of RUTF production costs, and the local availability '
                                 'of quality supplies fluctuates. UNICEF is working '
                                 'with researchers, manufacturers, and donors on '
                                 'formulations using alternative ingredients; soybeans '
                                 'and chickpeas are being tested as alternatives to '
                                 'peanuts.',
                      'source_url': 'https://www.unicef.org/supply/ready-use-therapeutic-food-rutf',
                      'author': 'UNICEF'},
                     {'title': 'Two thirds of children with wasting live outside '
                               'emergency settings',
                      'note_type': 'Research Note',
                      'content': 'UNICEF notes that although conflict, epidemics, and '
                                 'food insecurity can sharply increase wasting, two '
                                 'thirds of all children with wasting live in places '
                                 'that are not facing emergencies. It supports '
                                 'governments in training community health workers and '
                                 'enabling caregivers to use arm circumference '
                                 'measurements to identify children who need care.',
                      'source_url': 'https://www.unicef.org/nutrition/child-wasting',
                      'author': 'UNICEF'},
                     {'title': "In two districts of Ethiopia, caregivers' lack of "
                               'awareness, time and financial constraints, and missing '
                               'family permission were barriers to severe malnutrition '
                               'treatment',
                      'note_type': 'Bottleneck',
                      'content': 'A 2026 study based on door-to-door screening in two '
                                 'districts of Ethiopia in 2024 found treatment '
                                 'coverage of 12.8% for severe acute malnutrition '
                                 'among children aged 6–59 months. The most frequently '
                                 'reported barriers were lack of awareness of the '
                                 "child's nutritional status, time and financial "
                                 'constraints, and absence of family permission. '
                                 'Recent community screening and nearby treatment '
                                 'services were associated with higher coverage.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC13320365',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/2/26/Children_receive_PlumpyNut_nutritional_aid_in_Ethiopia_%285933857157%29.jpg',
             'caption': 'Two young children are held outdoors, and an adult hand holds '
                        "a Plumpy'Nut sachet in front of one child. Photo: Kimberly "
                        'Flowers/USAID, Public domain, via Wikimedia Commons.'}]},
 {'slug': 'giving-every-child-quality-pre-primary-education',
  'title': 'Giving every child at least one year of quality pre-primary education',
  'description': 'Only 59% of children entering primary school worldwide have received '
                 'at least one year of pre-primary education, a share that has barely '
                 'changed since 2015. In 2024, participation one year before primary '
                 'entry age exceeded 90% in Europe and Northern America and in Latin '
                 'America and the Caribbean, but remained close to 50% in Northern '
                 'Africa and Western Asia and in sub-Saharan Africa.',
  'existing_work': 'UNESCO, UNICEF, and OECD published the 2026 Global Report on Early '
                   'Childhood Care and Education, which recommends predictable '
                   'multi-year financing, investment in a qualified workforce, and '
                   'lower costs for families.',
  'domain': 'Education',
  'status': 'Open',
  'priority': 'High',
  'stage': 'Scaling',
  'progress': 40,
  'source_links': ['https://www.unesco.org/en/articles/unesco-report-calls-greater-investment-pre-primary-education-every-dollar-invested-yielding-nearly',
                   'https://www.unesco.org/en/articles/global-report-early-childhood-care-and-education-financing-equity-and-quality',
                   'https://europepmc.org/article/PMC/PMC9285987'],
  'research_notes': [{'title': 'UNESCO reports stalled pre-primary enrolment and a '
                               'shortage of trained educators',
                      'note_type': 'Research Note',
                      'content': "UNESCO's November 2026 report estimates that the "
                                 'world needs about 6 million additional pre-primary '
                                 'educators by 2030. Only 57% of pre-primary teachers '
                                 'in low-income countries meet minimum training '
                                 'requirements. Globally, 64% of children aged 24–59 '
                                 'months are developing as expected for their age, '
                                 'falling to 53% in sub-Saharan Africa.',
                      'source_url': 'https://www.unesco.org/en/articles/unesco-report-calls-greater-investment-pre-primary-education-every-dollar-invested-yielding-nearly',
                      'author': 'UNESCO'},
                     {'title': 'UNESCO, UNICEF, and OECD set financing priorities for '
                               'early childhood care and education',
                      'note_type': 'Existing Work',
                      'content': 'The 2026 Global Report on Early Childhood Care and '
                                 'Education, jointly developed by UNESCO, UNICEF, and '
                                 'OECD, identifies five priorities: securing '
                                 'predictable financing for the early years, '
                                 'addressing financing gaps for children under three, '
                                 'strengthening coordinated government-led systems, '
                                 'investing in a qualified and supported workforce, '
                                 'and financing inclusion while reducing costs for '
                                 'families.',
                      'source_url': 'https://www.unesco.org/en/articles/global-report-early-childhood-care-and-education-financing-equity-and-quality',
                      'author': 'UNESCO, UNICEF, and OECD'},
                     {'title': 'A preschool quality trial in Ghana found mixed effects '
                               'of teacher training and parental awareness meetings',
                      'note_type': 'Paper',
                      'content': 'A 2020 cluster-randomised trial in 240 schools in '
                                 'Ghana, covering 3,345 children, compared teacher '
                                 'training, teacher training plus parental-awareness '
                                 'meetings, and a control group. The study found some '
                                 "evidence that the interventions changed children's "
                                 'growth in academic and non-academic skills. Teacher '
                                 'training improved the trajectories of younger '
                                 'children, while the combined intervention had '
                                 'negative impacts on growth in numeracy, driven by '
                                 'boys.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC9285987',
                      'author': 'Wolf S, Peele M (Journal of the British Academy)'},
                     {'title': 'Low- and lower-middle-income countries face a US$35 '
                               'billion annual gap in pre-primary education funding',
                      'note_type': 'Bottleneck',
                      'content': 'UNESCO estimates that low- and lower-middle-income '
                                 'countries need to invest an average of US$69 billion '
                                 'each year between 2027 and 2030 to meet their '
                                 'targets for one year of pre-primary education while '
                                 'maintaining minimum quality standards. Public '
                                 'financing is projected to cover only half, leaving '
                                 'an average annual gap of US$35 billion. UNESCO links '
                                 'insufficient spending to overcrowded classrooms, '
                                 'underqualified staff, and limited inclusion '
                                 'services.',
                      'source_url': 'https://www.unesco.org/en/articles/unesco-report-calls-greater-investment-pre-primary-education-every-dollar-invested-yielding-nearly',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/0/04/%27Strong_Beginners%27_report_the_weather_130130-A-QY605-336.jpg/1280px-%27Strong_Beginners%27_report_the_weather_130130-A-QY605-336.jpg',
             'caption': 'Three young children sit at a classroom table with papers and '
                        'a large handwritten news sheet in front of them. The Commons '
                        'description identifies them as pre-kindergarten students. '
                        'Photo: Staff Sgt. Jes Smith, Public domain, via Wikimedia '
                        'Commons.'}]},
 {'slug': 'rewetting-drained-peatlands-to-cut-emissions-and-prevent-fires',
  'title': 'Rewetting drained peatlands to cut carbon emissions and prevent fires',
  'description': "Peatlands cover just 3% of Earth's surface but store one third of "
                 'global soil carbon. Draining them releases carbon and makes them '
                 'vulnerable to fire. In Indonesia, peatland fires produce haze that '
                 'can spread across villages, cities, and neighbouring countries.',
  'existing_work': 'The UNEP-led Global Peatlands Initiative brings together partners '
                   'to accelerate peatland conservation, restoration, and sustainable '
                   'management. Restoration commonly involves blocking drainage '
                   'channels to raise water levels.',
  'domain': 'Climate',
  'status': 'Open',
  'priority': 'Medium',
  'stage': 'Piloting',
  'progress': 35,
  'source_links': ['https://www.unep.org/en/what-we-do/peatlands',
                   'https://europepmc.org/article/PMC/PMC5851997',
                   'https://europepmc.org/article/PMC/PMC13233806',
                   'https://www.unep.org/en/news-and-stories/story/unep-supports-project-restore-peatlands-indonesia',
                   'https://europepmc.org/article/PMC/PMC12480272'],
  'research_notes': [{'title': 'UNEP-led Global Peatlands Initiative coordinates '
                               'peatland conservation and restoration',
                      'note_type': 'Existing Work',
                      'content': 'Formed at UNFCCC COP22 in 2016, the UNEP-led Global '
                                 'Peatlands Initiative is an international platform '
                                 'that works to translate science into policy and '
                                 'accelerate the conservation, restoration, and '
                                 'sustainable management of peatlands. UNEP notes that '
                                 'peatlands also support biodiversity, purify water, '
                                 'and provide ecosystem services for local '
                                 'livelihoods.',
                      'source_url': 'https://www.unep.org/en/what-we-do/peatlands',
                      'author': 'United Nations Environment Programme'},
                     {'title': 'Drained peatlands are a major source of avoidable '
                               'greenhouse gas emissions',
                      'note_type': 'Paper',
                      'content': 'A 2018 Nature Communications study estimated that '
                                 'drained peatlands emit 1.91 Gt CO2-equivalent per '
                                 'year (range 0.31–3.38) that could be saved through '
                                 'restoration. It found that restoring peatlands '
                                 'requires less additional nitrogen and a much smaller '
                                 'land area than storing a comparable amount of carbon '
                                 'in mineral agricultural soils.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC5851997',
                      'author': 'Leifeld J, Menichetti L (Nature Communications)'},
                     {'title': 'Canal blocking had heterogeneous effects on peatland '
                               'fires in Kalimantan',
                      'note_type': 'Paper',
                      'content': 'A 2026 iScience study evaluated peat rewetting with '
                                 'canal blocks in West and Central Kalimantan, '
                                 'Indonesia, from 2017 to 2022. The effects varied: '
                                 'canal blocks with overlapping rewetted areas were '
                                 'the most effective at avoiding fires. The authors '
                                 'estimated that if all canal blocks were effective, '
                                 'rewetting could avoid up to 6.4% of the burnt area.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC13233806',
                      'author': 'Castro M et al. (iScience)'},
                     {'title': 'Communities in Central Kalimantan restored peatlands '
                               'by damming canals',
                      'note_type': 'Existing Work',
                      'content': 'UNEP described a project started in 2015 that raised '
                                 'water levels in Central Kalimantan by damming canals '
                                 "with the district government and Indonesia's "
                                 'national peat restoration agency. The project also '
                                 'paid small grants to support horticulture, '
                                 'fisheries, and other livelihoods.',
                      'source_url': 'https://www.unep.org/en/news-and-stories/story/unep-supports-project-restore-peatlands-indonesia',
                      'author': 'United Nations Environment Programme'},
                     {'title': 'Rigid governance and funding mismatched to ecological '
                               'priorities hinder tropical peatland restoration',
                      'note_type': 'Bottleneck',
                      'content': 'A 2025 Ambio study of the Leyte Sab-a Basin Peatland '
                                 'in the Philippines found that challenges in tropical '
                                 'peatland restoration often stem from rigid systems, '
                                 'a mismatch between funding and ecological '
                                 'priorities, and insufficient understanding of '
                                 'interconnected social and ecological systems. It '
                                 'proposed combining restoration with livelihood '
                                 'initiatives and using both scientific and local '
                                 'knowledge.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC12480272',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/3/34/Peat_Compaction_Dam_South_Sumatra_Indonesia.jpg/1280px-Peat_Compaction_Dam_South_Sumatra_Indonesia.jpg',
             'caption': 'An aerial view shows two excavators working in a muddy '
                        'channel through green vegetation. The Commons description '
                        'identifies the work as canal blocking with compacted peat in '
                        'South Sumatra, Indonesia. Photo: Gambut Pratama, CC BY-SA '
                        '4.0, via Wikimedia Commons.'}]},
 {'slug': 'preventing-drowning-deaths-through-childcare-barriers-and-swimming-skills',
  'title': 'Preventing drowning deaths, especially among children, through safe '
           'childcare, barriers, and swimming skills',
  'description': 'There are around 300,000 drowning deaths worldwide each year. '
                 'Children under 5 account for nearly a quarter of these deaths, and '
                 '92% of drowning deaths occur in low- and middle-income countries. '
                 'The global drowning death rate has fallen by 38% since 2000, but WHO '
                 'says the decline falls short of what is needed.',
  'existing_work': 'WHO supports ministries of health in several low- and '
                   'middle-income countries to develop national drowning prevention '
                   'strategies and deliver evidence-based interventions. UN and World '
                   'Health Assembly resolutions provide a framework for international '
                   'action.',
  'domain': 'Health',
  'status': 'Open',
  'priority': 'High',
  'stage': 'Scaling',
  'progress': 40,
  'source_links': ['https://www.who.int/news-room/fact-sheets/detail/drowning',
                   'https://europepmc.org/article/MED/39773852',
                   'https://europepmc.org/article/PMC/PMC13875810',
                   'https://europepmc.org/article/PMC/PMC13642755',
                   'https://www.who.int/publications/i/item/9789240103962',
                   'https://iris.who.int/server/api/core/bitstreams/af997e91-f391-4d98-9119-041c03025b40/content'],
  'research_notes': [{'title': 'WHO investment case projects fewer child deaths from '
                               'expanding day-care and swimming lessons',
                      'note_type': 'Existing Work',
                      'content': 'A WHO investment case models the effects of '
                                 'expanding day-care for pre-school children and '
                                 'teaching children basic swimming skills. It projects '
                                 '774,000 fewer child drowning deaths between now and '
                                 '2050 and 178,000 children avoiding severe, '
                                 'life-limiting injuries from non-fatal drowning. '
                                 'These are modelled projections. WHO also recommends '
                                 'measures such as covering wells and fencing swimming '
                                 'pools.',
                      'source_url': 'https://www.who.int/news-room/fact-sheets/detail/drowning',
                      'author': 'World Health Organization'},
                     {'title': 'Drowning intervention research gaps persist, '
                               'especially for low- and middle-income countries',
                      'note_type': 'Paper',
                      'content': 'A 2026 evidence gap map identified 49 studies of '
                                 'drowning prevention interventions. Of these, 25 were '
                                 'conducted in high-income countries and 19 in low- '
                                 'and middle-income countries, with the remainder '
                                 'covering both or no specific country. Most '
                                 'interventions focused on process outcomes. The map '
                                 'counted 42 interventions (39%) focused on knowledge '
                                 'acquisition and 21 (19%) that measured drowning '
                                 'mortality incidence. No studies reported on '
                                 'interventions that manage flood risks.',
                      'source_url': 'https://europepmc.org/article/MED/39773852',
                      'author': 'Vearing R, Scarr J, Queiroga AC, Jagnoor J (Injury '
                                'Prevention)'},
                     {'title': 'Seasonal hazards disrupt community drowning-prevention '
                               'services in two southern Bangladesh sub-districts',
                      'note_type': 'Paper',
                      'content': 'A December 2026 participatory qualitative study '
                                 'gathered the views of 76 stakeholders in Taltoli and '
                                 'Bakerganj upazilas in southern Bangladesh. '
                                 'Participants described how heat, heavy rain, '
                                 'flooding, and other hazards interrupted childcare '
                                 'centres and survival-swimming programs. The study '
                                 'did not measure drowning outcomes.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC13875810',
                      'author': 'Borkat MA, Sindall R, Hossain MS, et al. (Injury '
                                'Epidemiology)'},
                     {'title': 'Many countries lack national programmes for supervised '
                               'childcare and swimming lessons to prevent drowning',
                      'note_type': 'Bottleneck',
                      'content': 'In its Global status report on drowning prevention '
                                 '2024, WHO says there is significant evidence on what '
                                 'works to prevent drowning and calls for increased '
                                 'investment in proven strategies. Among the countries '
                                 'participating in the report, 28% reported national '
                                 'programmes providing safe places for pre-school '
                                 'children with trained carers, and 22% reported '
                                 'incorporating swimming and water safety training '
                                 'into national school curricula. Only 14% reported '
                                 'national laws for fencing around private and/or '
                                 'public swimming pools to prevent unsupervised access '
                                 'by children. These implementation figures cover '
                                 'participating countries worldwide; the report '
                                 'separately states that 92% of drowning deaths occur '
                                 'in low- and middle-income countries.',
                      'source_url': 'https://www.who.int/publications/i/item/9789240103962',
                      'author': 'Human Progress Lab'},
                     {'title': 'In two northern Bangladesh areas, low-income '
                               'communities often lack money to fence or fill '
                               'hazardous water bodies',
                      'note_type': 'Paper',
                      'content': 'A September 2026 study in two unions in northern '
                                 'Bangladesh examined 117 drowning incidents, 85 of '
                                 'them fatal, over six years. Participants preferred '
                                 'fencing along pond walkways and other reservoirs. '
                                 'The authors reported that low-income communities '
                                 'often lack the financial capacity to fence or fill '
                                 'unnecessary water reservoirs, and that limited '
                                 'knowledge of water safety and a lack of swimming and '
                                 'rescue skills were major factors in child drowning '
                                 'deaths.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC13642755',
                      'author': 'Alam E, Anika IT, Alam J, Akter H (Frontiers in '
                                'Public Health)'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/8/86/Teaching_children_to_float.jpg',
             'caption': 'An adult supports a child floating on their back in open '
                        'water, with two other children nearby. The Commons '
                        'description identifies this as teaching children to float in '
                        'Vietnam, and the file is dated November 18, 2014. Photo: '
                        'BelAThompson, CC BY-SA 4.0, via Wikimedia Commons.'}]},
 {'slug': 'diagnosing-and-curing-hepatitis-c-with-direct-acting-antivirals',
  'title': 'Diagnosing and curing hepatitis C with direct-acting antiviral medicines',
  'description': 'An estimated 47 million people have chronic hepatitis C virus '
                 'infection, and about 0.9 million new infections occur each year. WHO '
                 'estimated that hepatitis C caused approximately 239,000 deaths in '
                 '2024, mostly from cirrhosis and primary liver cancer. Direct-acting '
                 'antiviral medicines can cure more than 95% of people with the '
                 'infection, but access to diagnosis and treatment is low.',
  'existing_work': 'WHO recommends testing and treatment in primary care, harm '
                   'reduction services, and prisons by trained non-specialist doctors '
                   'and nurses. Egypt has moved from nationwide screening campaigns to '
                   'a routine, health-system-integrated approach. There is currently '
                   'no effective vaccine against hepatitis C.',
  'domain': 'Health',
  'status': 'Open',
  'priority': 'High',
  'stage': 'Scaling',
  'progress': 30,
  'source_links': ['https://www.who.int/news-room/fact-sheets/detail/hepatitis-c',
                   'https://www.emro.who.int/media/news/egypt-is-the-first-country-globally-to-maintain-gold-tier-status-on-the-path-to-hepatitis-c-elimination.html',
                   'https://europepmc.org/article/PMC/PMC13432773'],
  'research_notes': [{'title': 'As of 2024, 11 million people diagnosed with hepatitis '
                               'C were not yet on treatment',
                      'note_type': 'Research Note',
                      'content': 'WHO reported on July 28, 2026 that, as of 2024, an '
                                 'estimated 11 million people had been diagnosed with '
                                 'hepatitis C but were not yet on treatment. Diagnosis '
                                 'usually requires an antibody test followed by a '
                                 'nucleic acid test to confirm chronic infection. WHO '
                                 'says point-of-care machines can perform the '
                                 'confirmatory test in a clinic.',
                      'source_url': 'https://www.who.int/news-room/fact-sheets/detail/hepatitis-c',
                      'author': 'World Health Organization'},
                     {'title': 'Egypt is the first country to maintain WHO Gold Tier '
                               'status on the path to hepatitis C elimination',
                      'note_type': 'Existing Work',
                      'content': 'On October 14, 2026, WHO announced that Egypt was '
                                 'the first country to maintain Gold Tier status on '
                                 "the path to hepatitis C elimination. Egypt's 100 "
                                 'million seha (healthy lives) campaign screened more '
                                 'than 60 million people and treated more than 4.5 '
                                 'million people with hepatitis C. Egypt has since '
                                 'expanded routine case finding and integrated '
                                 'hepatitis services into primary health care.',
                      'source_url': 'https://www.emro.who.int/media/news/egypt-is-the-first-country-globally-to-maintain-gold-tier-status-on-the-path-to-hepatitis-c-elimination.html',
                      'author': 'WHO Regional Office for the Eastern Mediterranean'},
                     {'title': 'Active outreach improves hepatitis C detection and '
                               'linkage to care in low- and middle-income countries',
                      'note_type': 'Paper',
                      'content': 'A May 2026 systematic review included 44 studies in '
                                 'low- and middle-income countries. Active approaches, '
                                 'such as mobile outreach, community screening, and '
                                 'integrating testing into HIV or tuberculosis '
                                 'services, achieved higher diagnostic yields and '
                                 'uptake than passive facility-based models. The '
                                 'review identified decentralization, service '
                                 'integration, and point-of-care diagnostics as '
                                 'facilitators.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC13432773',
                      'author': 'Motau KP, Chilufya MM, Chauke NP, et al. (Tropical '
                                'Medicine & International Health)'},
                     {'title': 'Stigma, limited infrastructure, and weak referral '
                               'systems hinder hepatitis C testing and care in low- '
                               'and middle-income countries',
                      'note_type': 'Bottleneck',
                      'content': 'A May 2026 systematic review and meta-analysis of '
                                 'hepatitis C testing and care in low- and '
                                 'middle-income countries identified stigma, limited '
                                 'infrastructure, and weak referral systems as key '
                                 'barriers. The authors concluded that sustainable '
                                 'systems combining active and passive approaches, '
                                 'stronger laboratories, and community engagement are '
                                 'needed.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC13432773',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/7a/Hepatitis_C_virus_ELISA_Test.jpg/1280px-Hepatitis_C_virus_ELISA_Test.jpg',
             'caption': 'A laboratory plate labelled HCV ELISA holds mostly clear '
                        'wells and two yellow wells. The Commons description '
                        'identifies it as a demonstration of hepatitis C virus ELISA '
                        'test results. Photo: Ajay Kumar Chaurasiya, CC BY-SA 4.0, via '
                        'Wikimedia Commons.'}]},
 {'slug': 'halting-deforestation-by-protecting-standing-forests',
  'title': 'Halting deforestation by protecting standing forests and reducing '
           'agricultural conversion',
  'description': 'FAO reported that deforestation slowed to 10.9 million hectares per '
                 'year in 2015–2025, down from 17.6 million hectares per year in '
                 '1990–2000, but remained too high. Forests cover about one-third of '
                 "the world's land and support food security, livelihoods, "
                 'biodiversity, and the regulation of carbon and water cycles.',
  'existing_work': 'FAO reported in 2025 that about 20% of forests are in legally '
                   'established protected areas. FAO, UNDP, and UNEP support more than '
                   '60 countries through UN-REDD to implement strategies that reduce '
                   'emissions from deforestation and forest degradation, according to '
                   'FAO in 2021.',
  'domain': 'Climate',
  'status': 'Open',
  'priority': 'High',
  'stage': 'Scaling',
  'progress': 35,
  'source_links': ['https://www.fao.org/newsroom/detail/global-deforestation-slows--but-forests-remain-under-pressure--fao-report-shows/en',
                   'https://europepmc.org/article/PMC/PMC13667790',
                   'https://www.fao.org/newsroom/detail/cop26-agricultural-expansion-drives-almost-90-percent-of-global-deforestation/en/',
                   'https://www.smithschool.ox.ac.uk/news/tropical-forest-forever-facility-after-cop31-and-remaining-gap-forest-conservation-finance'],
  'research_notes': [{'title': 'FAO finds global deforestation slowing, with net '
                               'forest loss at 4.12 million hectares per year',
                      'note_type': 'Research Note',
                      'content': "FAO's Global Forest Resources Assessment 2025 "
                                 'reported that annual net forest loss fell from 10.7 '
                                 'million hectares in the 1990s to 4.12 million '
                                 'hectares in 2015–2025. Net loss accounts for forest '
                                 'expansion as well as deforestation. The rate of '
                                 'forest expansion itself decreased from 9.88 million '
                                 'hectares per year in 2000–2015 to 6.78 million in '
                                 '2015–2025.',
                      'source_url': 'https://www.fao.org/newsroom/detail/global-deforestation-slows--but-forests-remain-under-pressure--fao-report-shows/en',
                      'author': 'Food and Agriculture Organization of the United '
                                'Nations'},
                     {'title': 'Protected areas reduced long-term deforestation in the '
                               'Peruvian Amazon, with mixed social findings',
                      'note_type': 'Paper',
                      'content': 'A 2026 PLOS One study covering 2001–2023 found that '
                                 'protected areas in the Peruvian Amazon reduced '
                                 'long-term deforestation by 1.3 to 2.8 hectares per '
                                 'square kilometre. No significant short-term effects '
                                 'on deforestation were observed. Households in buffer '
                                 'zones had lower per capita income and expenditure, '
                                 'particularly near indirect-use protected areas.',
                      'source_url': 'https://europepmc.org/article/PMC/PMC13667790',
                      'author': 'Paredes TL, Eckhardt KI (PLOS One)'},
                     {'title': 'FAO found agricultural expansion drove almost 90% of '
                               'global deforestation',
                      'note_type': 'Research Note',
                      'content': 'In November 2021, FAO reported from its Global '
                                 'Remote Sensing Survey that agricultural expansion '
                                 'drove almost 90% of global deforestation. Conversion '
                                 'to cropland dominated forest loss in Africa and '
                                 'Asia, while livestock grazing accounted for almost '
                                 'three quarters of deforestation in South America.',
                      'source_url': 'https://www.fao.org/newsroom/detail/cop26-agricultural-expansion-drives-almost-90-percent-of-global-deforestation/en/',
                      'author': 'Food and Agriculture Organization of the United '
                                'Nations'},
                     {'title': 'The Tropical Forest Forever Facility had far less '
                               'capital announced than its proposed sponsor tranche '
                               'after COP31',
                      'note_type': 'Bottleneck',
                      'content': 'An Oxford Smith School commentary after COP31 '
                                 'reported that the Tropical Forest Forever Facility '
                                 'had US$8.2 billion announced, including commitments, '
                                 'against a proposed US$25 billion of concessional '
                                 'capital from sponsor governments and philanthropies. '
                                 'The proposed facility would pay tropical forest '
                                 'countries to keep forests standing and also seeks to '
                                 'raise US$100 billion from institutional investors. '
                                 'The author identified insufficient capital as the '
                                 'central question for making the facility '
                                 'operational.',
                      'source_url': 'https://www.smithschool.ox.ac.uk/news/tropical-forest-forever-facility-after-cop31-and-remaining-gap-forest-conservation-finance',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/c/ce/SOBREVVO_EM_RONDONIA_DIA_07-08-2020_%28FOTO_BRUNO_KELLY%29_%2862%29_%2850224604772%29.jpg/1280px-SOBREVVO_EM_RONDONIA_DIA_07-08-2020_%28FOTO_BRUNO_KELLY%29_%2862%29_%2850224604772%29.jpg',
             'caption': 'Aerial view of brown cleared fields bordered by forest, with '
                        'a winding strip of trees through the cleared land. The '
                        'Commons description identifies the site as near Porto Velho, '
                        'Rondônia, Brazil, photographed on August 7, 2020. Photo: '
                        'Bruno Kelly/Amazônia Real, CC BY 2.0, via Wikimedia '
                        'Commons.'}]}]

EXISTING_BOTTLENECK_NOTES = [{'title': 'In dense, low-income urban areas, services for removing faecal sludge are '
           'unavailable or unaffordable',
  'note_type': 'Bottleneck',
  'content': "WHO's sanitation fact sheet, updated November 5, 2026, describes growing "
             'challenges in dense, low-income, and informal urban areas: sewers are '
             'precarious or nonexistent, poorly designed and managed pits and septic '
             'tanks contaminate open drains and groundwater, and services for faecal '
             'sludge removal are unavailable or unaffordable. WHO estimated that 3.4 '
             'billion people lacked safely managed sanitation in 2024.',
  'source_url': 'https://www.who.int/news-room/fact-sheets/detail/sanitation',
  'author': 'Human Progress Lab',
  'slug': 'safe-drinking-water-and-sanitation-access',
  'problem_title': 'Safe drinking water and sanitation access'},
 {'title': 'At an Angolan maternity hospital, 42% of children diagnosed with sickle '
           'cell disease through screening began regular follow-up',
  'note_type': 'Bottleneck',
  'content': 'A 2026 study describes screening at a large maternity hospital in Angola '
             'from June 2023 to December 2024. Among 13,256 samples, 183 showed HbSS. '
             'Of the infants diagnosed with sickle cell disease, the families of 106 '
             '(58%) were successfully contacted, and 76 children (42%) began regular '
             'medical follow-up and prophylactic treatment. The authors call for '
             'strengthened community health education.',
  'source_url': 'https://europepmc.org/article/MED/41719825',
  'author': 'Human Progress Lab',
  'slug': 'expanding-access-to-sickle-cell-screening-pediatric-hydroxyurea-and-curative-therapies',
  'problem_title': 'Expanding access to newborn screening, pediatric hydroxyurea, and '
                   'affordable curative therapies for sickle cell disease'}]

EXISTING_PROBLEM_UPDATES = [{'title': 'Project HOPE reports 3,923 women received heat-stable carbetocin through a '
           'Sierra Leone programme covering 184 health facilities (October 2026)',
  'note_type': 'Existing Work',
  'content': 'On October 30, 2026, Project HOPE reported on a year-long initiative '
             "with Sierra Leone's Ministry of Health that strengthened maternal health "
             'services in 184 public and faith-based health facilities. The '
             'organization reported that 3,923 women received heat-stable carbetocin '
             'to prevent postpartum hemorrhage and 182 received tranexamic acid to '
             'treat it. The project also worked to integrate postpartum hemorrhage '
             'prevention and treatment into pre-service curricula at midwifery schools '
             'in Bo, Makeni, and Kenema.',
  'source_url': 'https://www.projecthope.org/news-stories/press-release/expanding-access-to-lifesaving-postpartum-hemorrhage-care-in-sierra-leone/',
  'author': 'Project HOPE',
  'slug': 'preventing-maternal-deaths-from-postpartum-hemorrhage-with-heat-stable-drugs',
  'problem_title': 'Preventing maternal deaths from postpartum hemorrhage with '
                   'heat-stable drugs and calibrated drapes'},
 {'title': 'Independent review finds median malaria vaccine coverage of 80% for the '
           'first dose and 70% for three doses',
  'note_type': 'Research Note',
  'content': 'Gavi reported on December 8, 2026 on a rapid review by the Sabin Vaccine '
             'Institute covering all 25 African countries that have rolled out malaria '
             'vaccines. After one year of implementation, median coverage in 2025 was '
             '80% for the first dose and 70% for three doses. Data on completion of '
             'the full four-dose schedule remain limited. Gavi noted early declines in '
             'malaria cases in some countries but said it is too soon to credit the '
             'vaccine alone.',
  'source_url': 'https://www.gavi.org/vaccineswork/malaria-vaccine-roll-out-independent-review-finds-strong-uptake-africa',
  'author': 'Gavi, the Vaccine Alliance',
  'slug': 'eliminating-malaria-with-next-generation-vaccines-and-vector-control',
  'problem_title': 'Eliminating malaria with next-generation vaccines and vector '
                   'control'},
 {'title': 'WHO publishes target product profiles for small-molecule and '
           'engineered-antibody snakebite treatments',
  'note_type': 'Existing Work',
  'content': 'On December 31, 2025, WHO published its first target product profiles '
             'for novel snakebite therapeutics, covering small-molecule drugs and '
             'engineered antibody biologics. The profiles set out minimum and optimum '
             'characteristics for products in early-stage development or clinical '
             'trials, complementing earlier profiles for conventional antivenoms.',
  'source_url': 'https://www.who.int/publications/i/item/9789240119703',
  'author': 'World Health Organization',
  'slug': 'preventing-deaths-and-disability-from-snakebite-envenoming-with-recombinant-and-ai-designed-antivenoms',
  'problem_title': 'Preventing deaths and disability from snakebite envenoming with '
                   'recombinant and AI-designed antivenoms'},
 {'title': 'UNESCO reports 273 million children and young people out of school (March '
           '2026)',
  'note_type': 'Research Note',
  'content': "UNESCO's 2026 Global Education Monitoring Report, announced March 25, "
             '2026, found that 273 million children and young people were out of '
             'school, the seventh consecutive annual increase. UNESCO attributed the '
             'rise to population growth, crises, and shrinking budgets. The report '
             'also says that making education more affordable previously improved '
             'access but compromised quality, and that costs such as transportation '
             'and meals remain barriers for families.',
  'source_url': 'https://www.unesco.org/en/articles/more-children-out-school-7th-year-row-273-million',
  'author': 'UNESCO',
  'slug': 'foundational-learning-in-low-income-countries',
  'problem_title': 'Foundational learning in low-income countries'},
 {'title': 'WHO/UNICEF report finds schools off track for universal basic water, '
           'sanitation, and hygiene by 2030',
  'note_type': 'Research Note',
  'content': 'The WHO/UNICEF Joint Monitoring Programme reported on September 22, 2026 '
             'that, on current trajectories, around 84% of schools will have basic '
             'water services, 81% basic sanitation services, and 79% basic hygiene '
             'services in 2030. Reaching universal coverage would require a fourfold '
             'increase in the current rate of progress on basic drinking water and '
             'hygiene and a fivefold increase on basic sanitation.',
  'source_url': 'https://www.who.int/publications/i/item/9789240126589',
  'author': 'WHO/UNICEF Joint Monitoring Programme',
  'slug': 'safe-drinking-water-and-sanitation-access',
  'problem_title': 'Safe drinking water and sanitation access'},
 {'title': 'WHO recommends near-point-of-care molecular tests and tongue swabs for TB '
           'diagnosis (March 2026)',
  'note_type': 'Research Note',
  'content': 'On March 9, 2026, WHO issued its first recommendations on '
             'near-point-of-care molecular tests for TB, which can be used at '
             'peripheral laboratories, primary healthcare centres, and in communities '
             'at lower unit costs than other molecular tests. WHO also recommended '
             'tongue swabs for adults and adolescents who cannot produce sputum, and '
             'sputum pooling to improve efficiency when resources are constrained. '
             'These tests are relevant to confirming TB after screening.',
  'source_url': 'https://www.who.int/news/item/09-03-2026-who-recommends-near-point-of-care-tests--tongue-swabs--and-sputum-pooling-for-tb-diagnosis',
  'author': 'World Health Organization',
  'slug': 'finding-undiagnosed-tuberculosis-with-ai-reading-of-chest-x-rays',
  'problem_title': 'Finding undiagnosed tuberculosis with AI reading of chest X-rays'},
 {'title': 'Giga reports mapping 2.2 million schools and real-time connectivity data '
           'from more than 135,000 schools (2025 report)',
  'note_type': 'Existing Work',
  'content': 'The Giga 2025 Report by ITU and UNICEF lists 2.2 million schools mapped, '
             'engagement expanded across 47 countries and territories, and more than '
             '135,000 schools across 36 countries reporting real-time connectivity '
             'data through Giga Meter. Giga supports governments with school mapping, '
             'infrastructure modelling and cost analysis, financing, and contracting. '
             'The report notes that many schools were connected through pilots or '
             'short-term programmes outside core government systems, leaving financing '
             'uncertain.',
  'source_url': 'https://s48226.pcdn.co/wp-content/uploads/2026/07/ITU_UNICEF_The-Giga-2025-Report.pdf',
  'author': 'ITU and UNICEF',
  'slug': 'connecting-remote-schools-and-communities-to-reliable-internet',
  'problem_title': 'Connecting remote schools and communities to reliable internet'},
 {'title': 'Health workers in three countries found measles-rubella vaccine patches '
           'usable after hands-on training',
  'note_type': 'Paper',
  'content': 'A December 2026 study evaluated two measles-rubella microarray patch '
             'designs with 118 providers and community health workers in the '
             'Democratic Republic of the Congo, Kenya, and Nepal. In the main '
             'evaluation, most participants successfully delivered a mock vaccination '
             'to a manikin, and acceptability was high. Few participants completed all '
             'required actions in an earlier pretest with minimal training. The study '
             'assessed usability, not vaccine efficacy.',
  'source_url': 'https://europepmc.org/article/PMC/PMC13873078',
  'author': 'Foster J et al. (Human Vaccines & Immunotherapeutics)',
  'slug': 'getting-outbreak-vaccines-to-people-faster-with-heat-stable-needle-free-vaccines',
  'problem_title': 'Getting outbreak vaccines to people faster with heat-stable, '
                   'needle-free, and mucosal vaccines'},
 {'title': 'WHO reports a 21% decline in the global road traffic death rate between '
           '2011 and 2025',
  'note_type': 'Research Note',
  'content': 'On July 20, 2026, WHO reported that the global rate of road traffic '
             'deaths declined by 21% between 2011 and 2025, despite more than one '
             'billion additional motor vehicles. Road crashes still killed 1.16 '
             'million people in 2025. Progress was uneven: in the decade to 2021, '
             'deaths fell 36% in the WHO European Region and rose 17% in the WHO '
             'African Region. Deaths among motorcyclists now account for nearly a '
             'third of road fatalities.',
  'source_url': 'https://www.who.int/news/item/20-07-2026-road-deaths-fall-by-21--globally-but-stronger-action-is-needed-to-save-lives',
  'author': 'World Health Organization',
  'slug': 'cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits',
  'problem_title': 'Cutting road traffic deaths in low- and middle-income countries '
                   'with AI road-safety audits'},
 {'title': 'Wind propulsion fleet passes 100 large cargo ships, industry association '
           'reports (June 2026)',
  'note_type': 'Existing Work',
  'content': 'On June 1, 2026, the International Windship Association reported that '
             'more than 100 large cargo ships (over 400 gross tonnes) had wind '
             'propulsion systems installed, with more than 230 individual systems and '
             'more than 5 million tonnes of deadweight cargo capacity. It compared '
             'this with 21 large commercial vessels in May 2022. The count excludes '
             'smaller cargo ships and several other vessel categories. These figures '
             'come from the industry association representing wind propulsion '
             'developers and supporting institutions.',
  'source_url': 'https://www.wind-ship.org/wind-powered-cargo-ships-sail-past-the-100-vessel-milestone/',
  'author': 'International Windship Association',
  'slug': 'decarbonizing-ocean-shipping-with-green-methanol-ammonia-and-wind-propulsion',
  'problem_title': 'Decarbonizing ocean shipping with green methanol, ammonia, and '
                   'wind-assisted propulsion'},
 {'title': 'Satellite intelligence helped Gabonese authorities seize three unlicensed '
           'trawlers in July 2026',
  'note_type': 'Existing Work',
  'content': 'Global Fishing Watch reported that it provided satellite-derived vessel '
             'intelligence and training to Gabonese authorities ahead of a July 2026 '
             'patrol. Its training workshop reached 25 personnel from the fisheries '
             'directorate, the national parks agency, and the navy. Authorities and '
             'Sea Shepherd used its analysis to target trawlers operating about 10 '
             'kilometres inside Gabonese waters. On July 18, 2026, the patrol '
             'intercepted three trawlers, all found to be operating without valid '
             'fishing licenses or documentation.',
  'source_url': 'https://globalfishingwatch.org/success-story/in-gabon-satellite-intelligence-leads-to-the-seizure-of-illegal-trawlers/',
  'author': 'Global Fishing Watch',
  'slug': 'stopping-illegal-unreported-and-unregulated-fishing-with-satellite-tracking-and-ai',
  'problem_title': 'Stopping illegal, unreported, and unregulated fishing with '
                   'satellite tracking and AI'}]

MEDIA_UPDATES = [{'slug': 'securing-biological-ai-design-tools-against-pathogen-misuse',
  'problem_title': 'Securing biological AI design tools against pathogen misuse with '
                   'biosecurity evaluations and safeguards',
  'media': [{'media_type': 'image',
             'url': 'https://cdn.ncbi.nlm.nih.gov/pmc/blobs/70e0/12872745/93ca5a207c28/fmicb-16-1734561-g0004.jpg',
             'caption': 'Two-panel diagram illustrating likelihood suppression, with a '
                        'lower curve for pathogenic proteins than for benign proteins, '
                        'and an embedding rejection radius enclosing known viral '
                        'embeddings. Figure 4, Wang et al., Frontiers in Microbiology '
                        '(2026), CC BY.'}]}]

GRANTS = [{'funder': 'U.S. Environmental Protection Agency — Science to Achieve Results (STAR)',
  'grant_name': 'EPA-OA-OASES-26-12: Recovery and Recycling of Critical Minerals from '
                'Waste Materials',
  'amount': '$6,600,000 estimated total funding; up to $1,650,000 per award (4 awards '
            'expected)',
  'deadline': '2027-02-03',
  'who_can_apply': 'U.S. public and private nonprofit institutions and organizations, '
                   'U.S. institutions of higher education, state and local '
                   'governments, federally recognized Indian Tribal governments, and '
                   'U.S. territories or possessions.',
  'status': 'Open',
  'source_url': 'https://www.grants.gov/search-results-detail/364345',
  'scope_note': 'Covers recovery and recycling of critical minerals from waste in the '
                'United States. The notice names rare earth elements as an example of '
                'critical minerals; it is not limited to rare earth magnets.',
  'catalog_ref': 'batch-004',
  'slug': 'recovering-rare-earth-elements-from-used-permanent-magnets',
  'problem_title': 'Recovering rare earth elements from used permanent magnets in '
                   'motors, wind turbines, and electronics',
  'domain': 'Materials'},
 {'funder': 'World Bank Group, through the COMESA Secretariat; managed by Cygnum '
            'Capital',
  'grant_name': 'ASCENT Project Preparation Facility — Private Sector Support Window',
  'amount': 'Grants generally USD 50,000 to USD 200,000 per company',
  'deadline': '2027-04-30',
  'who_can_apply': 'Private-sector distributed renewable energy and clean cooking '
                   'companies operating in 16 eligible ASCENT countries, with at least '
                   'three years of operations. Clean cooking companies need minimum '
                   'annual revenue of USD 150,000 and must be engaged with investors '
                   'or lenders. NGOs, research institutions, and public-sector '
                   'entities cannot be lead applicants.',
  'status': 'Open',
  'source_url': 'https://ascent-ppf.cygnumcapital.com/announcements',
  'scope_note': 'Supports both distributed renewable energy and clean cooking. Funding '
                'is for project preparation and business development toward a '
                'financing milestone, not primary technology development or '
                'proof-of-concept work.',
  'catalog_ref': 'batch-004',
  'slug': 'replacing-polluting-cooking-fuels-with-affordable-clean-cooking',
  'problem_title': 'Replacing polluting cooking fuels with affordable clean cooking to '
                   'cut household air pollution',
  'domain': 'Energy'},
 {'funder': 'European Commission — Horizon Europe Cluster 2',
  'grant_name': 'HORIZON-CL2-2027-01-TRANSFO-05: The effective use of artificial '
                'intelligence in learning environments in pre-primary and primary '
                'education',
  'amount': '€12,000,000 total topic budget; expected €3,000,000–€4,000,000 per '
            'project',
  'deadline': '2027-09-23 (opens 2027-05-13)',
  'who_can_apply': 'Horizon Europe Research and Innovation Action applicants, subject '
                   'to the eligible-country rules in Annex B of the Horizon Europe '
                   'Work Programme General Annexes.',
  'status': 'Forthcoming',
  'source_url': 'https://www.horizon-europe.gouv.fr/effective-use-artificial-intelligence-learning-environments-pre-primary-and-primary-education-42828',
  'scope_note': 'Research on AI in pre-primary and primary education, including '
                'intelligent tutoring systems, personalized learning, and AI support '
                'for teachers. It is broader than AI tutoring alone.',
  'catalog_ref': 'live',
  'slug': 'giving-every-student-an-effective-personal-ai-tutor',
  'problem_title': 'Giving every student an effective personal AI tutor',
  'domain': 'Education'},
 {'funder': 'U.S. Centers for Disease Control and Prevention',
  'grant_name': 'RFA-DP-27-036: Pilot Testing, Implementation, and Evaluation of the '
                'Cervical, Breast and Colorectal Cancer Clinical Decision Support '
                'Tools',
  'amount': '$7,250,000 estimated total funding across both components (2 awards '
            'expected)',
  'deadline': '2027-03-23',
  'who_can_apply': 'The forecast lists state, county, city, and tribal governments, '
                   'universities, nonprofits, for-profit organizations, and small '
                   'businesses, among others; detailed eligibility is to be given in '
                   'the full notice.',
  'status': 'Forthcoming',
  'source_url': 'https://www.grants.gov/search-results-detail/363309',
  'scope_note': 'Component A funds implementation and evaluation of a cervical cancer '
                'clinical decision support tool in a large health system to improve '
                'screening and follow-up after abnormal results. Component B covers '
                'breast and colorectal cancer tools. The work integrates tools into '
                'electronic health records; it does not fund HPV vaccination. Dates '
                'are estimates; the full notice is expected on January 21, 2027.',
  'catalog_ref': 'batch-005',
  'slug': 'eliminating-cervical-cancer-through-hpv-vaccination-and-screening',
  'problem_title': 'Eliminating cervical cancer with HPV vaccination, screening, and early treatment',
  'domain': 'Health'},
 {'funder': "Africa Enterprise Challenge Fund (AECF), for Liberia's Rural and "
            'Renewable Energy Agency',
  'grant_name': 'LESSAP II Solar Hybrid Mini-Grid Performance-Based Grant Programme',
  'amount': 'US$3.95 million total public funding; US$612 per verified connection, '
            'capped at 80% of verified eligible capital expenditure',
  'deadline': '2027-01-07',
  'who_can_apply': 'International and Liberian privately owned legal entities, '
                   'partnerships, joint ventures, and consortiums that meet technical, '
                   'financial, environmental and social, and integrity requirements.',
  'status': 'Open',
  'source_url': 'https://www.aecfafrica.org/approach/our-programmes/renewable-energy/lessap-ii-mini-grid-development-programme/',
  'scope_note': 'Limited to solar-plus-storage mini-grids in rural and off-grid '
                'Liberia, with at least 100 customer connections per site. Developers '
                'must finance construction first; grants are paid after verified '
                'connections. The deadline is 11:59 p.m. GMT on January 7, 2027.',
  'catalog_ref': 'batch-005',
  'slug': 'bringing-affordable-electricity-to-people-without-power',
  'problem_title': 'Bringing affordable electricity to people living without power',
  'domain': 'Energy'},
 {'funder': 'NSW Department of Education',
  'grant_name': '2027 Universal Preschool Funding program',
  'amount': None,
  'deadline': '2027-12-31',
  'who_can_apply': 'Not-for-profit providers of approved community or mobile preschool '
                   'services in New South Wales, Australia, that deliver programs with '
                   'qualified early childhood teachers.',
  'status': 'Open',
  'source_url': 'https://www.nsw.gov.au/grants-and-funding/2027-universal-preschool-funding-program',
  'scope_note': 'Funds delivery of preschool for children aged 3 and above in New '
                'South Wales, Australia, including staff salaries and operating costs. '
                'It does not fund preschool in low-income countries. The funding page '
                'does not state an award amount.',
  'catalog_ref': 'batch-005',
  'slug': 'giving-every-child-quality-pre-primary-education',
  'problem_title': 'Giving every child at least one year of quality pre-primary '
                   'education',
  'domain': 'Education'},
 {'funder': 'U.S. Centers for Disease Control and Prevention',
  'grant_name': 'CDC-RFA-PS-27-0009: Integrated Viral Hepatitis Surveillance, Testing, '
                'Treatment, and Prevention Programs for Health Departments (IVH-STTP)',
  'amount': '$450,000,000 estimated total program funding across the integrated viral '
            'hepatitis program (60 awards expected)',
  'deadline': '2027-02-16',
  'who_can_apply': 'The 51 state health departments or their bona fide agents, '
                   'including the District of Columbia; local health agencies or their '
                   'bona fide agents; and all U.S. territories. Bona fide agents must '
                   'document their arrangement with the eligible applicant.',
  'status': 'Open',
  'source_url': 'https://www.grants.gov/search-results-detail/362731',
  'scope_note': 'Only US state, local, and territorial health departments, or their '
                'bona fide agents, can apply. United States only. The program covers '
                'hepatitis A, B, and C; the funding amount is not specific to '
                'hepatitis C. Testing, treatment, and prevention and the perinatal '
                'hepatitis C program are optional components. Electronic applications '
                'are due by 11:59 pm ET on February 16, 2027.',
  'catalog_ref': 'batch-006',
  'slug': 'diagnosing-and-curing-hepatitis-c-with-direct-acting-antivirals',
  'problem_title': 'Diagnosing and curing hepatitis C with direct-acting antiviral '
                   'medicines',
  'domain': 'Health'},
 {'funder': 'Rainforest Trust',
  'grant_name': 'Protected or Conserved Area Creation Awards and Feasibility Awards',
  'amount': 'Feasibility Awards average $10,000; no set maximum for Protected or '
            'Conserved Area Creation Awards',
  'deadline': None,
  'who_can_apply': 'Legally registered, non-government organizations authorized to '
                   'conduct work in the country of the proposed project. Rainforest '
                   'Trust supports non-profit organizations, Indigenous Peoples, and '
                   'communities.',
  'status': 'Open',
  'source_url': 'https://www.rainforesttrust.org/get-involved/apply-for-funding/',
  'scope_note': 'Tropical and subtropical areas. Projects must create or expand '
                'protection for currently unprotected land or sea areas. Concept notes '
                'are accepted at any time; successful applicants are invited to submit '
                'a full application. Smaller awards and feasibility awards are '
                'accepted on a rolling basis. The next application deadline for '
                'creation awards of $250,000 or more is March 1, 2027, and Rainforest '
                'Trust recommends submitting a concept note four months in advance. '
                'The funder does not support fixed-rate overhead, long-term ecological '
                'monitoring or research, or large-scale habitat restoration such as '
                'tree planting.',
  'catalog_ref': 'batch-006',
  'slug': 'halting-deforestation-by-protecting-standing-forests',
  'problem_title': 'Halting deforestation by protecting standing forests and reducing '
                   'agricultural conversion',
  'domain': 'Climate'}]

REJECTED_GRANTS = [{'funder': 'CooperVision',
  'grant_name': 'CooperVision Science & Technology Awards — Seedling Award',
  'slug': 'connecting-school-vision-screening-to-eyeglasses-for-children',
  'rejection_reason': 'Rejected by VP Product: funds myopia prevention and control '
                      'research and does not mention school screening, referrals, or '
                      'eyeglasses. Leave the school vision problem without a grant '
                      'unless a call specifically funds school vision screening, '
                      "referrals, or children's eyeglasses."}]

WATCHLIST_GRANTS = [{'funder': 'Natural England, on behalf of Defra',
  'grant_name': 'Peatland Restoration Grant Scheme 2027–2029',
  'slug': 'rewetting-drained-peatlands-to-cut-emissions-and-prevent-fires'}]

SKIPPED_DUPLICATE_CANDIDATES = [{'problem_id': 69,
  'problem_title': 'Eliminating malaria with next-generation vaccines and vector '
                   'control',
  'candidate_url': 'https://www.who.int/news/item/09-12-2026-malaria-gains-under-pressure-as-disease-changes-and-progress-slows',
  'reason': 'The WHO World Malaria Report 2026 findings are already on the live page.'},
 {'problem_id': 21,
  'problem_title': 'Reducing dependence on lithium with sodium-ion batteries',
  'candidate_url': 'https://www.ess-news.com/2026/12/21/catl-ships-its-first-sodium-ion-storage-systems-in-china/',
  'reason': "CATL's December 2026 shipment of sodium-ion storage systems to the Renqiu "
            'pilot is already on the live page.'},
 {'problem_id': 63,
  'problem_title': 'Clearing landmines and unexploded ordnance faster with autonomous '
                   'demining robots and drones',
  'candidate_url': 'https://www.halotrust.org/press-releases/pioneering-innovative-technology/',
  'reason': 'The HALO Trust March 2026 report on drones and robots is already on the '
            'live page.'}]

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
