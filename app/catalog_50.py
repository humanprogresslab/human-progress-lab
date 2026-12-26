"""Expanded catalog: 50 evidence-backed problems from HPL Research.

Aligned to the ``problems`` / ``research_notes`` schema (Title Case domains,
stages from ``db.STAGES``). Seeded idempotently by ``db.seed`` alongside the
original six sample problems, keyed by slug.

``media`` holds the verified images and YouTube videos from Research's final
seed (``media_type``, ``url``, ``caption``). They are attached once by
``db.seed_catalog_media`` (marker ``seed_catalog_50_media_v1``).

Wikimedia Commons images are stored as compact files under ``app/static/media/``
and served from ``/static/media/`` so catalog cards do not hotlink Commons
(those hotlinks 429 on real devices). Live databases that already stored the
original or thumbnail Commons URLs are rewritten once by
``db.optimize_wikimedia_thumbs`` (marker ``optimize_wikimedia_thumbs_v1``).

The low-carbon cement photo is stored locally at
``/static/media/low-carbon-cement.jpg``. Live databases that still have the
``img.canarymedia.com`` URL, and the two swapped affordable-housing note
source URLs, are rewritten once by ``db.fix_catalog_media_and_notes``
(marker ``fix_catalog_media_and_notes_v1``).

Research-note source URLs below are the post-audit values. Live databases
that still store the previous URLs are updated once by
``db.fix_catalog_link_audit`` (marker ``fix_catalog_link_audit_v1``).
"""

# Commons URLs previously seeded into ``problem_media``, plus the local file
# that replaces them. Production Neon still has the original URLs.
WIKIMEDIA_LOCAL_MEDIA = (
    (
        "https://upload.wikimedia.org/wikipedia/commons/0/07/Fundus_-_diabetic_retinopathy.png",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/0/07/Fundus_-_diabetic_retinopathy.png/500px-Fundus_-_diabetic_retinopathy.png",
        "/static/media/diabetic-retinopathy-fundus.png",
    ),
    (
        "https://upload.wikimedia.org/wikipedia/commons/9/9c/Tuberculosis-x-ray-1.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/9/9c/Tuberculosis-x-ray-1.jpg/960px-Tuberculosis-x-ray-1.jpg",
        "/static/media/tuberculosis-xray.jpg",
    ),
    (
        "https://upload.wikimedia.org/wikipedia/commons/7/7a/Obsteric_ultrasonograph.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/7/7a/Obsteric_ultrasonograph.jpg/960px-Obsteric_ultrasonograph.jpg",
        "/static/media/obstetric-ultrasonograph.jpg",
    ),
    (
        "https://upload.wikimedia.org/wikipedia/commons/b/b0/20150319-OC-LSC-0534_%2816868799182%29.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/b/b0/20150319-OC-LSC-0534_%2816868799182%29.jpg/960px-20150319-OC-LSC-0534_%2816868799182%29.jpg",
        "/static/media/smallholder-farm-field.jpg",
    ),
    (
        "https://upload.wikimedia.org/wikipedia/commons/9/97/Arsenic_contamination_areas.png",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/9/97/Arsenic_contamination_areas.png/960px-Arsenic_contamination_areas.png",
        "/static/media/arsenic-contamination-areas.png",
    ),
    (
        "https://upload.wikimedia.org/wikipedia/commons/0/05/Burnout_ops_on_Mangum_Fire_McCall_Smokejumpers.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/0/05/Burnout_ops_on_Mangum_Fire_McCall_Smokejumpers.jpg/960px-Burnout_ops_on_Mangum_Fire_McCall_Smokejumpers.jpg",
        "/static/media/wildfire-burnout-ops.jpg",
    ),
    (
        "https://upload.wikimedia.org/wikipedia/commons/2/26/Bales_of_PET_bottles_closeup.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/2/26/Bales_of_PET_bottles_closeup.jpg/960px-Bales_of_PET_bottles_closeup.jpg",
        "/static/media/pet-bottle-bales.jpg",
    ),
    (
        "https://upload.wikimedia.org/wikipedia/commons/5/54/SteelMill_interior.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/5/54/SteelMill_interior.jpg/960px-SteelMill_interior.jpg",
        "/static/media/steel-mill-interior.jpg",
    ),
    (
        "https://upload.wikimedia.org/wikipedia/commons/c/ca/500kV_3-Phase_Transmission_Lines.png",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/c/ca/500kV_3-Phase_Transmission_Lines.png/500px-500kV_3-Phase_Transmission_Lines.png",
        "/static/media/transmission-lines-500kv.png",
    ),
    (
        "https://upload.wikimedia.org/wikipedia/commons/5/50/Steel_Bridge_Inspection_-_Snooper_truck.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/5/50/Steel_Bridge_Inspection_-_Snooper_truck.jpg/960px-Steel_Bridge_Inspection_-_Snooper_truck.jpg",
        "/static/media/bridge-inspection.jpg",
    ),
)

# Back-compat alias used by older comments/tests: original -> local path.
WIKIMEDIA_ORIGINAL_TO_THUMB = tuple((original, local) for original, _thumb, local in WIKIMEDIA_LOCAL_MEDIA)

CATALOG_PROBLEMS = [{'slug': 'finding-many-cancers-early-with-a-single-blood-test',
  'title': 'Finding many cancers early with a single blood test',
  'description': 'Many deadly cancers are found only after symptoms appear, when treatment is '
                 'harder; a blood test that detects many cancer types early could benefit patients '
                 'and health systems through earlier, more treatable diagnoses. Multi-cancer early '
                 'detection tests exist, but the first large randomized trial (NHS-Galleri, 2026) '
                 'did not reduce late-stage diagnoses overall. Progress means trials showing fewer '
                 'late-stage cancers and deaths, followed by affordable screening that reaches '
                 'people who need it.',
  'domain': 'Health',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 35,
  'research_notes': [{'title': 'GRAIL Galleri test',
                      'note_type': 'Existing Work',
                      'content': 'GRAIL Galleri test.',
                      'source_url': 'https://www.nhs-galleri.org/trial-updates/first-full-nhs-galleri-results-published-in-leading-journals',
                      'author': 'Human Progress Lab'},
                     {'title': 'NHS-Galleri trial (first RCT of an MCED test), whose Sept 2026 '
                               'results missed the primary endpoint of fewer stage 3-4 diagnoses, '
                               'though stage 4 diagnoses alone were lower in the tested group',
                      'note_type': 'Existing Work',
                      'content': 'NHS-Galleri trial (first RCT of an MCED test), whose Sept 2026 '
                                 'results missed the primary endpoint of fewer stage 3-4 '
                                 'diagnoses, though stage 4 diagnoses alone were lower in the '
                                 'tested group.',
                      'source_url': 'https://www.nejm.org/doi/full/10.1056/NEJMoa2505723',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://www.nhs-galleri.org/assets/images/_1200x630_crop_center-center_82_none/Grail-cover.jpg?mtime=1631539209',
             'caption': 'Finding many cancers early with a single blood test'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=U9AMAuoFLUA',
             'caption': 'Finding many cancers early with a single blood test'}]},
 {'slug': 'discovering-new-medicines-faster-with-ai-driven-drug-design',
  'title': 'Discovering new medicines faster with AI-driven drug design',
  'description': 'Bringing a new drug to patients takes many years and large sums, and predicting '
                 'how molecules interact with disease targets is a core bottleneck; patients with '
                 'hard-to-treat diseases would benefit from faster, cheaper discovery. AI '
                 'structure prediction and generative design are speeding up target and molecule '
                 'discovery, and the first generative-AI-designed drug entered Phase III in 2026, '
                 'but none is approved yet. Progress means AI-designed medicines proving safe and '
                 'effective in trials and reaching patients sooner and at lower cost.',
  'domain': 'Health',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 40,
  'research_notes': [{'title': 'Insilico Medicine: Rentosertib for idiopathic pulmonary fibrosis '
                               'entered the first Phase III trial of a generative-AI-designed drug '
                               'in Sept 2026',
                      'note_type': 'Existing Work',
                      'content': 'Insilico Medicine: Rentosertib for idiopathic pulmonary fibrosis '
                                 'entered the first Phase III trial of a generative-AI-designed '
                                 'drug in Sept 2026.',
                      'source_url': 'https://insilico.com/news/isn1009261-insilico-medicine-doses-first-patient-genesis-ipf-3',
                      'author': 'Human Progress Lab'},
                     {'title': 'Google DeepMind AlphaFold / AlphaFold Server',
                      'note_type': 'Existing Work',
                      'content': 'Google DeepMind AlphaFold / AlphaFold Server.',
                      'source_url': 'https://deepmind.google/science/alphafold/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://insilico.com/images/news/rentosertib-genesis-ipf-3-20260910.jpg',
             'caption': 'Discovering new medicines faster with AI-driven drug design'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=gg7WjuFs8F4',
             'caption': 'Discovering new medicines faster with AI-driven drug design'}]},
 {'slug': 'screening-people-with-diabetes-for-eye-disease-in-primary-care-with-autonomous-a',
  'title': 'Screening people with diabetes for eye disease in primary care with autonomous AI',
  'description': 'Diabetic retinopathy is a leading cause of preventable blindness, yet only about '
                 '50-70% of people with diabetes get recommended annual eye exams, especially in '
                 'underserved communities. FDA-authorized autonomous AI cameras can screen in '
                 'primary care without an eye specialist, but adoption is still uneven. Progress '
                 'means most people with diabetes getting timely screening and fewer people losing '
                 'vision.',
  'domain': 'Health',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 55,
  'research_notes': [{'title': 'Digital Diagnostics LumineticsCore (formerly IDx-DR)',
                      'note_type': 'Existing Work',
                      'content': 'Digital Diagnostics LumineticsCore (formerly IDx-DR).',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC11703125/',
                      'author': 'Human Progress Lab'},
                     {'title': "primary-care deployment programs such as Johns Hopkins Medicine's",
                      'note_type': 'Existing Work',
                      'content': 'primary-care deployment programs such as Johns Hopkins '
                                 "Medicine's.",
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC10788651/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': '/static/media/diabetic-retinopathy-fundus.png',
             'caption': 'Screening people with diabetes for eye disease in primary care with '
                        'autonomous AI'}]},
 {'slug': 'finding-undiagnosed-tuberculosis-with-ai-reading-of-chest-x-rays',
  'title': 'Finding undiagnosed tuberculosis with AI reading of chest X-rays',
  'description': 'Tuberculosis remains one of the deadliest infectious diseases, and many cases go '
                 'undiagnosed because trained radiologists are scarce where the burden is highest; '
                 'people in high-burden, low-resource regions would benefit most. Computer-aided '
                 'detection software reads digital chest X-rays automatically, and WHO has '
                 'recommended it for TB screening since 2021. Progress means more people with TB '
                 'found and treated early, closing the gap of undiagnosed cases.',
  'domain': 'Health',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 55,
  'research_notes': [{'title': 'WHO recommendation and 2025 policy statement on computer-aided '
                               'detection for TB screening',
                      'note_type': 'Existing Work',
                      'content': 'WHO recommendation and 2025 policy statement on computer-aided '
                                 'detection for TB screening.',
                      'source_url': 'https://www.who.int/publications/i/item/9789240110373',
                      'author': 'Human Progress Lab'},
                     {'title': 'CAD software products assessed by WHO for TB screening',
                      'note_type': 'Existing Work',
                      'content': 'CAD software products assessed by WHO for TB screening.',
                      'source_url': 'https://www.who.int/publications/i/item/9789240110373',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': '/static/media/tuberculosis-xray.jpg',
             'caption': 'Finding undiagnosed tuberculosis with AI reading of chest X-rays'}]},
 {'slug': 'giving-rural-pregnant-women-access-to-ultrasound-with-ai-assisted-portable-devic',
  'title': 'Giving rural pregnant women access to ultrasound with AI-assisted portable devices',
  'description': 'WHO recommends at least one ultrasound scan before 24 weeks of pregnancy, yet '
                 'nearly two-thirds of women worldwide, mostly in low- and middle-income '
                 'countries, lack access; pregnant women and newborns in rural areas would benefit '
                 'from earlier detection of risks. AI-assisted portable or smartphone ultrasound '
                 'could let frontline health workers scan without specialist sonographers, and is '
                 'being piloted and trialed. Progress means evidence that AI-assisted scans '
                 'improve pregnancy outcomes, and routine access in rural clinics.',
  'domain': 'Health',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Piloting',
  'progress': 30,
  'research_notes': [{'title': "Delft Imaging BabyChecker, deployed with Ethiopia's Ministry of "
                               'Health',
                      'note_type': 'Existing Work',
                      'content': "Delft Imaging BabyChecker, deployed with Ethiopia's Ministry of "
                                 'Health.',
                      'source_url': 'https://delftimaging.com/impact/ethiopia/',
                      'author': 'Human Progress Lab'},
                     {'title': 'AIM-ETH three-arm cluster randomized trial of AI point-of-care '
                               'ultrasound in rural Ethiopia (NCT07171086)',
                      'note_type': 'Existing Work',
                      'content': 'AIM-ETH three-arm cluster randomized trial of AI point-of-care '
                                 'ultrasound in rural Ethiopia (NCT07171086).',
                      'source_url': 'https://clinicaltrials.gov/study/NCT07171086',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': '/static/media/obstetric-ultrasonograph.jpg',
             'caption': 'Giving rural pregnant women access to ultrasound with AI-assisted '
                        'portable devices'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=zZA2LuOO6Hs',
             'caption': 'Giving rural pregnant women access to ultrasound with AI-assisted '
                        'portable devices'}]},
 {'slug': 'detecting-sepsis-early-enough-to-treat-it-in-hospitals',
  'title': 'Detecting sepsis early enough to treat it in hospitals',
  'description': 'Sepsis is a leading cause of hospital deaths, and survival depends on '
                 'recognizing it quickly; patients and clinical teams would benefit from earlier, '
                 'reliable alerts. Early-warning models in electronic health records aim to flag '
                 'sepsis sooner, but external validations have raised concerns about accuracy and '
                 'alert burden. Progress means early-warning tools that demonstrably reduce sepsis '
                 'deaths without overwhelming clinicians with false alarms.',
  'domain': 'Health',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 35,
  'research_notes': [{'title': 'Epic Sepsis Model and other EHR-based early warning systems',
                      'note_type': 'Existing Work',
                      'content': 'Epic Sepsis Model and other EHR-based early warning systems.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC12337131/',
                      'author': 'Human Progress Lab'},
                     {'title': 'external validation studies such as the 2025 emergency-department '
                               'evaluation in the American Journal of Emergency Medicine',
                      'note_type': 'Existing Work',
                      'content': 'external validation studies such as the 2025 '
                                 'emergency-department evaluation in the American Journal of '
                                 'Emergency Medicine.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC12337131/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=WVxmbZJ12s0',
             'caption': 'Detecting sepsis early enough to treat it in hospitals'}]},
 {'slug': 'making-animal-free-dairy-proteins-at-scale-through-precision-fermentation',
  'title': 'Making animal-free dairy proteins at scale through precision fermentation',
  'description': 'Animal farming uses large amounts of land and water and produces significant '
                 'emissions, while demand for protein keeps rising; consumers, food producers and '
                 'the climate would benefit from lower-impact protein. Precision fermentation uses '
                 'microbes to make identical dairy proteins such as whey without cows, but cost '
                 'and manufacturing scale are still the main barriers. Progress means animal-free '
                 'proteins produced at scale at prices competitive with conventional dairy.',
  'domain': 'Food',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 40,
  'research_notes': [{'title': 'Perfect Day (precision-fermented beta-lactoglobulin, ProFerm) with '
                               'its joint plant with Zydus Lifesciences in Gujarat, India',
                      'note_type': 'Existing Work',
                      'content': 'Perfect Day (precision-fermented beta-lactoglobulin, ProFerm) '
                                 'with its joint plant with Zydus Lifesciences in Gujarat, India.',
                      'source_url': 'https://www.greenqueen.com.hk/perfect-day-precision-fermentation-animal-free-dairy-whey-protein/',
                      'author': 'Human Progress Lab'},
                     {'title': 'commercial deliveries expected in Q1 2027',
                      'note_type': 'Existing Work',
                      'content': 'commercial deliveries expected in Q1 2027.',
                      'source_url': 'https://www.greenqueen.com.hk/perfect-day-precision-fermentation-animal-free-dairy-whey-protein/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://www.greenqueen.com.hk/wp-content/uploads/2026/08/perfect-day-precision-fermentation-animal-free-dairy-whey-protein-social.png',
             'caption': 'Making animal-free dairy proteins at scale through precision '
                        'fermentation'}]},
 {'slug': 'breeding-climate-and-stress-tolerant-staple-crops-with-genome-editing',
  'title': 'Breeding climate- and stress-tolerant staple crops with genome editing',
  'description': 'Heat, drought, salinity and water scarcity threaten yields of staple crops such '
                 'as rice; smallholder farmers and food-insecure populations would benefit from '
                 'more resilient harvests. Genome editing makes targeted changes to existing '
                 'varieties faster than conventional breeding, and the first edited rice varieties '
                 "are only now moving toward farmers' fields. Progress means edited varieties "
                 'widely grown by farmers with measurably higher or more stable yields and lower '
                 'water use.',
  'domain': 'Food',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Piloting',
  'progress': 45,
  'research_notes': [{'title': 'Indian Council of Agricultural Research (ICAR): genome-edited rice '
                               'varieties DRR Dhan 100 (Kamala) and Pusa Rice DST1',
                      'note_type': 'Existing Work',
                      'content': 'Indian Council of Agricultural Research (ICAR): genome-edited '
                                 'rice varieties DRR Dhan 100 (Kamala) and Pusa Rice DST1.',
                      'source_url': 'https://iari.res.in/files/Latest-News/ICAR_Genome_Edited_Rice_04052025.pdf',
                      'author': 'Human Progress Lab'},
                     {'title': 'Pusa Rice DST1 was set for commercial production in the 2026 rabi '
                               'season',
                      'note_type': 'Existing Work',
                      'content': 'Pusa Rice DST1 was set for commercial production in the 2026 '
                                 'rabi season.',
                      'source_url': 'https://www.thehindubusinessline.com/blexplainer/indias-gene-edited-rice-is-ready-for-the-fields-what-you-need-to-know/article71359368.ece',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://bl-i.thgim.com/public/incoming/fxvxyt/article71359579.ece/alternates/LANDSCAPE_1200/2025-09-23T085146Z_663305668_RC2WWGAI1S9K_RTRMADP_3_INDONESIA-RICE.JPG',
             'caption': 'Breeding climate- and stress-tolerant staple crops with genome editing'}]},
 {'slug': 'diagnosing-crop-pests-and-diseases-for-smallholder-farmers-with-smartphone-ai',
  'title': 'Diagnosing crop pests and diseases for smallholder farmers with smartphone AI',
  'description': 'Smallholder farmers often lack access to agronomists, so pests and diseases are '
                 'misdiagnosed and the wrong chemicals get sprayed, cutting yields and incomes. AI '
                 'image-recognition apps on smartphones diagnose crop problems in seconds and '
                 'suggest treatments, but offline use and local languages remain gaps. Progress '
                 'means millions of smallholders getting accurate, timely diagnoses and losing '
                 'less of their harvest.',
  'domain': 'Food',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 55,
  'research_notes': [{'title': 'PlantVillage (Penn State) PlantVillage+ / Nuru apps used by '
                               'smallholders in Kenya and elsewhere in Africa',
                      'note_type': 'Existing Work',
                      'content': 'PlantVillage (Penn State) PlantVillage+ / Nuru apps used by '
                                 'smallholders in Kenya and elsewhere in Africa.',
                      'source_url': 'https://iafrica.com/kenyan-smallholder-farmers-use-ai-apps-to-detect-crop-disease-and-cut-costs-as-agritech-spreads-across-africa/',
                      'author': 'Human Progress Lab'},
                     {'title': 'Virtual Agronomist',
                      'note_type': 'Existing Work',
                      'content': 'Virtual Agronomist.',
                      'source_url': 'https://www.isda-africa.com/virtual-agronomist/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://plantvillage.psu.edu/og/site_og_image.jpg',
             'caption': 'Diagnosing crop pests and diseases for smallholder farmers with '
                        'smartphone AI'}]},
 {'slug': 'cutting-fresh-food-waste-in-grocery-supply-chains-with-ai-forecasting',
  'title': 'Cutting fresh-food waste in grocery supply chains with AI forecasting',
  'description': 'A large share of fresh food is wasted because ordering and stocking decisions '
                 'are hard for perishables with short shelf lives; consumers, retailers and the '
                 'climate would benefit from less spoilage. AI demand forecasting and ordering '
                 'tools help grocers match supply to demand and are deployed across thousands of '
                 'store departments. Progress means measurable reductions in food waste across '
                 'grocery supply chains worldwide.',
  'domain': 'Food',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 60,
  'research_notes': [{'title': 'Afresh AI platform, deployed in 12,500+ grocery departments as of '
                               'April 2026',
                      'note_type': 'Existing Work',
                      'content': 'Afresh AI platform, deployed in 12,500+ grocery departments as '
                                 'of April 2026.',
                      'source_url': 'https://www.afresh.com/resources/press-release/afresh-raises-34m',
                      'author': 'Human Progress Lab'},
                     {'title': 'ReFED 2026 report on AI for food-waste reduction',
                      'note_type': 'Existing Work',
                      'content': 'ReFED 2026 report on AI for food-waste reduction.',
                      'source_url': 'https://assets.refed.org/files/downloads/2026-refed-ai-report-final.pdf',
                      'author': 'Human Progress Lab'}]},
 {'slug': 'preventing-post-harvest-losses-with-affordable-cold-storage-for-smallholder-farm',
  'title': 'Preventing post-harvest losses with affordable cold storage for smallholder farmers',
  'description': 'Much fresh produce in developing regions spoils after harvest because farmers '
                 'lack refrigeration and reliable power, cutting incomes and food supply; '
                 'smallholder farmers, many of them women, would benefit most. Off-grid solar cold '
                 'storage lets farmers keep produce fresh and sell when prices are better, but '
                 'upfront cost and financing still limit adoption. Progress means affordable cold '
                 'storage widely available to smallholders and measurable drops in post-harvest '
                 'losses.',
  'domain': 'Food',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 35,
  'research_notes': [{'title': 'Solar Freeze and SunCool (Kenya) solar-powered cold storage for '
                               'smallholders',
                      'note_type': 'Existing Work',
                      'content': 'Solar Freeze and SunCool (Kenya) solar-powered cold storage for '
                                 'smallholders.',
                      'source_url': 'https://www.brookings.edu/articles/how-off-grid-cold-storage-systems-can-help-farmers-reduce-post-harvest-losses/',
                      'author': 'Human Progress Lab'},
                     {'title': 'research on decentralized solar cooling for fruits and vegetables',
                      'note_type': 'Existing Work',
                      'content': 'research on decentralized solar cooling for fruits and '
                                 'vegetables.',
                      'source_url': 'https://www.brookings.edu/articles/how-off-grid-cold-storage-systems-can-help-farmers-reduce-post-harvest-losses/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://www.brookings.edu/wp-content/uploads/2019/10/global_south_africa_grapes.jpg?quality=50&w=500',
             'caption': 'Preventing post-harvest losses with affordable cold storage for '
                        'smallholder farmers'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=hswN8rT-9_k',
             'caption': 'Preventing post-harvest losses with affordable cold storage for '
                        'smallholder farmers'}]},
 {'slug': 'helping-smallholder-farmers-use-the-right-fertilizer-with-fast-low-cost-soil-tes',
  'title': 'Helping smallholder farmers use the right fertilizer with fast, low-cost soil testing',
  'description': 'Many smallholder farmers apply fertilizer without knowing what their soil lacks, '
                 'wasting money and lowering yields; farmers and local food supplies would benefit '
                 'from better-targeted inputs. Portable scanners and prediction models can analyze '
                 'soil nutrients within minutes in the field and generate fertilizer '
                 'recommendations. Progress means soil testing that is cheap and accessible enough '
                 'for smallholders to use routinely, with better yields and less wasted '
                 'fertilizer.',
  'domain': 'Food',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 40,
  'research_notes': [{'title': 'AgroCares SoilCares handheld nutrient scanner with smartphone app',
                      'note_type': 'Existing Work',
                      'content': 'AgroCares SoilCares handheld nutrient scanner with smartphone '
                                 'app.',
                      'source_url': 'https://agrocares.com/soilcares/',
                      'author': 'Human Progress Lab'},
                     {'title': 'used by farmers and agri-service providers in Africa and elsewhere',
                      'note_type': 'Existing Work',
                      'content': 'used by farmers and agri-service providers in Africa and '
                                 'elsewhere.',
                      'source_url': 'https://agrocares.com/soilcares/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': '/static/media/smallholder-farm-field.jpg',
             'caption': 'Helping smallholder farmers use the right fertilizer with fast, low-cost '
                        'soil testing'}]},
 {'slug': 'demonstrating-net-energy-fusion-power-for-clean-firm-electricity',
  'title': 'Demonstrating net-energy fusion power for clean, firm electricity',
  'description': 'Fusion could provide abundant, firm, low-carbon electricity, but no fusion '
                 'machine has yet produced more energy than it consumes in a power-plant-relevant '
                 'way; everyone who relies on electricity would benefit from a new clean, firm '
                 'power source. Compact tokamaks using high-temperature superconducting magnets '
                 'are being built to demonstrate net fusion energy. Progress means a clear '
                 'demonstration of net energy gain, followed by pilot power plants that deliver '
                 'electricity to the grid.',
  'domain': 'Energy',
  'status': 'Researching',
  'priority': 'Medium',
  'stage': 'Researching',
  'progress': 20,
  'research_notes': [{'title': 'Commonwealth Fusion Systems: assembling its SPARC tokamak as of '
                               'Nov 2026, aiming for Q>1, with the ARC power plant planned after',
                      'note_type': 'Existing Work',
                      'content': 'Commonwealth Fusion Systems: assembling its SPARC tokamak as of '
                                 'Nov 2026, aiming for Q>1, with the ARC power plant planned '
                                 'after.',
                      'source_url': 'https://blog.cfs.energy/how-cfs-will-rev-up-our-sparc-tokamak-for-its-q1-fusion-moment/',
                      'author': 'Human Progress Lab'},
                     {'title': 'ITER and national fusion programs',
                      'note_type': 'Existing Work',
                      'content': 'ITER and national fusion programs.',
                      'source_url': 'https://www.iter.org/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://blog.cfs.energy/wp-content/uploads/2026/11/20260917_CFS2_023-1-scaled.jpg',
             'caption': 'Demonstrating net-energy fusion power for clean, firm electricity'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=Wp1rcZ-daBU',
             'caption': 'Demonstrating net-energy fusion power for clean, firm electricity'}]},
 {'slug': 'raising-solar-panel-efficiency-with-perovskite-silicon-tandem-cells',
  'title': 'Raising solar panel efficiency with perovskite-silicon tandem cells',
  'description': 'Conventional silicon solar cells are approaching practical efficiency limits, so '
                 'getting more power from the same area and cost matters for the energy '
                 'transition; electricity users and project developers would benefit from cheaper '
                 'clean power per square meter. Perovskite-on-silicon tandem cells add a '
                 'perovskite layer to capture more sunlight and are now being shipped '
                 'commercially, but in small volumes. Progress means tandem modules that are '
                 'durable, affordable and produced at mass-market scale.',
  'domain': 'Energy',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 40,
  'research_notes': [{'title': 'Oxford PV, shipping perovskite-silicon tandem modules from its '
                               'Brandenburg an der Havel factory',
                      'note_type': 'Existing Work',
                      'content': 'Oxford PV, shipping perovskite-silicon tandem modules from its '
                                 'Brandenburg an der Havel factory.',
                      'source_url': 'https://www.pveurope.eu/solar-modules/oxford-pv-inside-brandenburg-factory-where-perovskite-went-commercial',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://www.pveurope.eu/sites/default/files/styles/discover/public/aurora/2026/09/565789.jpeg?itok=WROA0yyv',
             'caption': 'Raising solar panel efficiency with perovskite-silicon tandem cells'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=N2zeoQnnzl4',
             'caption': 'Raising solar panel efficiency with perovskite-silicon tandem cells'}]},
 {'slug': 'reducing-dependence-on-lithium-with-sodium-ion-batteries',
  'title': 'Reducing dependence on lithium with sodium-ion batteries',
  'description': 'Lithium supply is concentrated and price-volatile, which affects the cost of '
                 'batteries for grids and electric vehicles; consumers, utilities and '
                 'manufacturers would benefit from a cheaper, more abundant alternative. '
                 'Sodium-ion batteries use abundant sodium and work across wide temperature '
                 'ranges, but are only beginning commercial delivery in pilot projects. Progress '
                 'means sodium-ion batteries deployed at scale with costs and performance '
                 'competitive with lithium-ion.',
  'domain': 'Energy',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Piloting',
  'progress': 45,
  'research_notes': [{'title': 'CATL began batch production of sodium-ion energy storage systems '
                               'in Dec 2026 and shipped first units to a 100 MW/400 MWh pilot in '
                               'China',
                      'note_type': 'Existing Work',
                      'content': 'CATL began batch production of sodium-ion energy storage systems '
                                 'in Dec 2026 and shipped first units to a 100 MW/400 MWh pilot in '
                                 'China.',
                      'source_url': 'https://cnevpost.com/2026/12/10/catl-begins-batch-production-sodium-energy-storage-systems/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://cnevpost.com/wp-content/uploads/2026/12/2026121005024337.jpg',
             'caption': 'Reducing dependence on lithium with sodium-ion batteries'}]},
 {'slug': 'making-clean-firm-power-widely-available-with-enhanced-geothermal-systems',
  'title': 'Making clean, firm power widely available with enhanced geothermal systems',
  'description': 'Wind and solar are cheap but variable, and conventional geothermal only works '
                 'where natural hot-water reservoirs exist; grids and communities would benefit '
                 'from clean power available around the clock. Enhanced geothermal systems use '
                 'drilling and reservoir techniques from oil and gas to create geothermal '
                 'reservoirs in more places, and the first commercial plant began operating in '
                 '2026. Progress means enhanced geothermal delivering reliable clean power at '
                 'competitive cost in many regions.',
  'domain': 'Energy',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 40,
  'research_notes': [{'title': 'Fervo Energy: Cape Station in Utah reached commercial operation on '
                               'Sept 30, 2026, the first greenfield enhanced geothermal '
                               'development to do so',
                      'note_type': 'Existing Work',
                      'content': 'Fervo Energy: Cape Station in Utah reached commercial operation '
                                 'on Sept 30, 2026, the first greenfield enhanced geothermal '
                                 'development to do so.',
                      'source_url': 'https://fervoenergy.com/fervo-energy-declares-commercial-operation-at-cape-station-ahead-of-schedule-leading-the-race-for-next-generation-geothermal-energy/',
                      'author': 'Human Progress Lab'},
                     {'title': 'Google power purchase agreements with Fervo',
                      'note_type': 'Existing Work',
                      'content': 'Google power purchase agreements with Fervo.',
                      'source_url': 'https://ir.fervoenergy.com/news-releases/news-release-details/fervo-energy-and-google-sign-396-mw-ppa',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://fervoenergy.com/wp-content/uploads/2026/09/COD-featured-image.png',
             'caption': 'Making clean, firm power widely available with enhanced geothermal '
                        'systems'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=C1J6S7Lk0j0',
             'caption': 'Making clean, firm power widely available with enhanced geothermal '
                        'systems'}]},
 {'slug': 'building-advanced-nuclear-reactors-that-are-cheaper-and-safer-to-deploy',
  'title': 'Building advanced nuclear reactors that are cheaper and safer to deploy',
  'description': 'Nuclear power provides firm low-carbon electricity, but large conventional '
                 'plants are expensive and slow to build; electricity users and climate goals '
                 'would benefit from faster, cheaper firm clean power. Advanced reactors such as '
                 'molten-salt and small modular designs aim to lower cost and improve safety, but '
                 'demonstration plants are still under construction. Progress means advanced '
                 'reactors operating safely and built on time and budget, then replicated '
                 'commercially.',
  'domain': 'Energy',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 25,
  'research_notes': [{'title': 'Kairos Power: broke ground on the Hermes 2 demonstration plant in '
                               'April 2026, planned to supply up to 50 MW to TVA',
                      'note_type': 'Existing Work',
                      'content': 'Kairos Power: broke ground on the Hermes 2 demonstration plant '
                                 'in April 2026, planned to supply up to 50 MW to TVA.',
                      'source_url': 'https://www.kairospower.com/updates/kairos-power-breaks-ground-on-hermes-2-demonstration-plant',
                      'author': 'Human Progress Lab'},
                     {'title': 'other advanced reactor developers such as TerraPower',
                      'note_type': 'Existing Work',
                      'content': 'other advanced reactor developers such as TerraPower.',
                      'source_url': 'https://www.terrapower.com/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://cdn.prod.website-files.com/69c2ac9b7806bfa302dc5820/69e26e145edf163e6e274b1f_H2%20Groundbreaking_Dig_800%20x%20600.jpg',
             'caption': 'Building advanced nuclear reactors that are cheaper and safer to deploy'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=Nt9XJ6ejS0E',
             'caption': 'Building advanced nuclear reactors that are cheaper and safer to '
                        'deploy'}]},
 {'slug': 'producing-low-emissions-hydrogen-cheaply-enough-to-decarbonize-industry',
  'title': 'Producing low-emissions hydrogen cheaply enough to decarbonize industry',
  'description': 'Most hydrogen today is made from fossil fuels and used in refining, fertilizers '
                 'and chemicals; industries, farmers who depend on fertilizer, and the climate '
                 'would benefit from cleaner hydrogen. Low-emissions hydrogen from electrolysis or '
                 'fossil fuels with carbon capture could cut these emissions, but it remains more '
                 'expensive and made up only about 1% of global production. Progress means '
                 'low-emissions hydrogen produced at costs competitive with fossil hydrogen and '
                 'used widely in industry.',
  'domain': 'Energy',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 25,
  'research_notes': [{'title': 'IEA Global Hydrogen Review 2026: low-emissions hydrogen reached '
                               'almost 1 Mt in 2025, and installed electrolysis capacity doubled '
                               'to over 4 GW',
                      'note_type': 'Existing Work',
                      'content': 'IEA Global Hydrogen Review 2026: low-emissions hydrogen reached '
                                 'almost 1 Mt in 2025, and installed electrolysis capacity doubled '
                                 'to over 4 GW.',
                      'source_url': 'https://www.iea.org/reports/global-hydrogen-review-2026/production',
                      'author': 'Human Progress Lab'},
                     {'title': 'large electrolyzer projects in China and Europe',
                      'note_type': 'Existing Work',
                      'content': 'large electrolyzer projects in China and Europe.',
                      'source_url': 'https://www.iea.org/reports/global-hydrogen-review-2026/production',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://iea.imgix.net/86a4fe8f-f32e-4548-b4ad-c3f6358af6b0/shutterstock_2774991691-GlobalHydrogenReview2026.jpg?auto=compress%2Cformat&fit=min&h=600&q=80&rect=1833%2C0%2C2178%2C2178&w=1200',
             'caption': 'Producing low-emissions hydrogen cheaply enough to decarbonize industry'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=RFmKZH-Cfoo',
             'caption': 'Producing low-emissions hydrogen cheaply enough to decarbonize '
                        'industry'}]},
 {'slug': 'finding-and-fixing-hidden-leaks-in-urban-water-networks',
  'title': 'Finding and fixing hidden leaks in urban water networks',
  'description': 'Water utilities lose large volumes of treated water through leaks in aging '
                 'pipes, worsening scarcity; city residents and utilities in water-stressed '
                 'regions would benefit from recovering that water. In-pipe sensors and acoustic '
                 'analytics locate hidden leaks so utilities can repair them and reduce losses. '
                 'Progress means utilities routinely finding and fixing leaks quickly, with '
                 'measurable reductions in water lost.',
  'domain': 'Water & Sanitation',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 55,
  'research_notes': [{'title': 'Aganova Nautilus in-pipe leak detection, including a 2025-2035 '
                               'program with Sabesp and Amazon/AWS in Sao Paulo targeting about '
                               '210 million litres of annual savings',
                      'note_type': 'Existing Work',
                      'content': 'Aganova Nautilus in-pipe leak detection, including a 2025-2035 '
                                 'program with Sabesp and Amazon/AWS in Sao Paulo targeting about '
                                 '210 million litres of annual savings.',
                      'source_url': 'https://aganova.com/amazon-and-sabesp-partner-with-aganova/',
                      'author': 'Human Progress Lab'}]},
 {'slug': 'destroying-pfas-forever-chemicals-in-water-and-waste',
  'title': "Destroying PFAS 'forever chemicals' in water and waste",
  'description': 'PFAS persist in drinking water, biosolids and industrial waste, and conventional '
                 'treatment only concentrates them for disposal elsewhere; communities near '
                 'contaminated water and waste sites would benefit from permanent destruction. '
                 'Destruction technologies such as supercritical water oxidation break PFAS down, '
                 'but are only now moving into municipal projects. Progress means PFAS destroyed '
                 'safely and affordably at full scale rather than moved or stored.',
  'domain': 'Water & Sanitation',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Piloting',
  'progress': 35,
  'research_notes': [{'title': '374Water AirSCWO: delivered a system to OC San and completed a '
                               'campaign in St. Cloud, Minnesota in 2026',
                      'note_type': 'Existing Work',
                      'content': '374Water AirSCWO: delivered a system to OC San and completed a '
                                 'campaign in St. Cloud, Minnesota in 2026.',
                      'source_url': 'https://www.theglobeandmail.com/investing/markets/stocks/SCWO-Q/pressreleases/9348107/374water-highlights-2026-commercial-and-technological-progress-and-outlines-priorities-for-2027/',
                      'author': 'Human Progress Lab'},
                     {'title': 'Revive Environmental',
                      'note_type': 'Existing Work',
                      'content': 'Revive Environmental.',
                      'source_url': 'https://revive-environmental.com/looking-back-on-2025-the-year-pfas-destruction-moved-to-commercial-execution/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://revive-environmental.com/wp-content/uploads/4.jpg',
             'caption': "Destroying PFAS 'forever chemicals' in water and waste"},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=xT01m4dG34g',
             'caption': "Destroying PFAS 'forever chemicals' in water and waste"}]},
 {'slug': 'removing-arsenic-from-drinking-water-with-low-cost-rural-treatment',
  'title': 'Removing arsenic from drinking water with low-cost rural treatment',
  'description': 'Naturally occurring arsenic in groundwater exposes millions of people, '
                 'especially in South Asia, to cancer and other diseases; rural households '
                 'drinking from contaminated wells would benefit most. Low-cost household and '
                 'community filters can remove arsenic, but sustained use, chemical supply and '
                 'maintenance remain challenges. Progress means affected communities reliably '
                 'drinking arsenic-safe water over the long term.',
  'domain': 'Water & Sanitation',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 40,
  'research_notes': [{'title': 'Arsiron Nilogon, a rural arsenic-removal technology from Assam, '
                               'India, evaluated for effectiveness and sustainability in RSC '
                               'Sustainability (2025)',
                      'note_type': 'Existing Work',
                      'content': 'Arsiron Nilogon, a rural arsenic-removal technology from Assam, '
                                 'India, evaluated for effectiveness and sustainability in RSC '
                                 'Sustainability (2025).',
                      'source_url': 'https://pubs.rsc.org/su/article/3/6/2669/913258/Effectiveness-user-acceptability-and',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': '/static/media/arsenic-contamination-areas.png',
             'caption': 'Removing arsenic from drinking water with low-cost rural treatment'}]},
 {'slug': 'recycling-treated-wastewater-into-safe-drinking-water',
  'title': 'Recycling treated wastewater into safe drinking water',
  'description': 'Many regions face growing water stress while treated wastewater is discharged '
                 'unused; cities and communities facing shortages would benefit from a '
                 'drought-resilient water source. Advanced treatment can turn wastewater into '
                 'high-quality drinking water, as Singapore has done at scale, but cost, energy '
                 'use and public acceptance slow adoption elsewhere. Progress means safe water '
                 'reuse adopted widely in water-stressed regions at acceptable cost.',
  'domain': 'Water & Sanitation',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 50,
  'research_notes': [{'title': "Singapore PUB NEWater, which supplies about 40% of Singapore's "
                               'water demand',
                      'note_type': 'Existing Work',
                      'content': "Singapore PUB NEWater, which supplies about 40% of Singapore's "
                                 'water demand.',
                      'source_url': 'https://www.vox.com/future-perfect/513783/wastewater-recycling-toilet-tap-drinking-water-singapore',
                      'author': 'Human Progress Lab'},
                     {'title': 'potable reuse projects in Southern California such as Orange '
                               'County',
                      'note_type': 'Existing Work',
                      'content': 'potable reuse projects in Southern California such as Orange '
                                 'County.',
                      'source_url': 'https://www.vox.com/future-perfect/513783/wastewater-recycling-toilet-tap-drinking-water-singapore',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=usWbRLk1riY',
             'caption': 'Recycling treated wastewater into safe drinking water'}]},
 {'slug': 'giving-rain-fed-smallholder-farmers-affordable-irrigation',
  'title': 'Giving rain-fed smallholder farmers affordable irrigation',
  'description': 'Most smallholder farmers in places like Kenya rely entirely on rainfall, leaving '
                 'harvests and incomes exposed to drought; smallholder families would benefit from '
                 'reliable water for crops. Solar-powered irrigation pumps sold through '
                 'pay-as-you-go financing can make irrigation affordable off-grid, but irrigation '
                 'potential remains largely untapped. Progress means many more rain-fed '
                 'smallholders irrigating affordably, with more stable yields and incomes.',
  'domain': 'Water & Sanitation',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 45,
  'research_notes': [{'title': 'SunCulture pay-as-you-go solar irrigation pumps in Kenya, '
                               'supported by Shell Foundation and UK FCDO',
                      'note_type': 'Existing Work',
                      'content': 'SunCulture pay-as-you-go solar irrigation pumps in Kenya, '
                                 'supported by Shell Foundation and UK FCDO.',
                      'source_url': 'https://shellfoundation.org/news/how-solar-irrigation-is-transforming-the-lives-of-smallholder-farmers-in-kenya-lessons-',
                      'author': 'Human Progress Lab'},
                     {'title': "only about 15% of Kenya's irrigation potential is developed",
                      'note_type': 'Existing Work',
                      'content': "only about 15% of Kenya's irrigation potential is developed.",
                      'source_url': 'https://shellfoundation.org/news/how-solar-irrigation-is-transforming-the-lives-of-smallholder-farmers-in-kenya-lessons-',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://shellfoundation.org/wp-content/uploads/2024/08/CommForDev_ShellFoundation_Kenya_SunCulture_017.jpg',
             'caption': 'Giving rain-fed smallholder farmers affordable irrigation'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=EBQrPqdU6Fk',
             'caption': 'Giving rain-fed smallholder farmers affordable irrigation'}]},
 {'slug': 'detecting-methane-super-emitters-from-space-so-leaks-can-be-fixed',
  'title': 'Detecting methane super-emitters from space so leaks can be fixed',
  'description': 'Methane is a potent greenhouse gas, and a small number of large leaks account '
                 'for much of oil, gas and waste emissions; communities and the climate would '
                 'benefit from finding and fixing them quickly. Satellite imaging spectrometers '
                 'pinpoint large methane plumes so operators and regulators can act, and some '
                 'detections have already led to repairs. Progress means super-emitters detected '
                 'and fixed routinely worldwide, with measurable cuts in methane emissions.',
  'domain': 'Climate',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 55,
  'research_notes': [{'title': 'Carbon Mapper and Planet Tanager satellites (Tanager-2 launched '
                               'Oct 1, 2026)',
                      'note_type': 'Existing Work',
                      'content': 'Carbon Mapper and Planet Tanager satellites (Tanager-2 launched '
                                 'Oct 1, 2026).',
                      'source_url': 'https://www.prnewswire.com/news-releases/tanager-2-launch-to-scale-up-carbon-mappers-methane-impact-302896690.html',
                      'author': 'Human Progress Lab'},
                     {'title': 'May 2026 Tanager-1 detection led to repair of a leaking gas '
                               'pipeline in Texas',
                      'note_type': 'Existing Work',
                      'content': 'A May 2026 Tanager-1 detection led to repair of a leaking gas '
                                 'pipeline in Texas.',
                      'source_url': 'https://www.prnewswire.com/news-releases/tanager-2-launch-to-scale-up-carbon-mappers-methane-impact-302896690.html',
                      'author': 'Human Progress Lab'},
                     {'title': 'MethaneSAT was lost in 2025',
                      'note_type': 'Existing Work',
                      'content': 'MethaneSAT was lost in 2025.',
                      'source_url': 'https://www.methanesat.org/project-updates/results-anomaly-investigation-loss-communication-methanesat',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://www.methanesat.org/sites/default/files/2024-08/Satellite.png',
             'caption': 'Detecting methane super-emitters from space so leaks can be fixed'}]},
 {'slug': 'giving-communities-earlier-warnings-of-floods-and-extreme-weather-with-ai-foreca',
  'title': 'Giving communities earlier warnings of floods and extreme weather with AI forecasts',
  'description': 'Floods and extreme weather kill people and destroy livelihoods, especially where '
                 'forecasting capacity is limited; communities in vulnerable and data-poor regions '
                 'would benefit most from earlier warnings. AI weather and flood models produce '
                 'faster, often more accurate forecasts and already cover hundreds of millions of '
                 'people. Progress means timely, actionable warnings reaching every at-risk '
                 'community and fewer lives and livelihoods lost.',
  'domain': 'Climate',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 75,
  'research_notes': [{'title': 'ECMWF AI Forecasting System (AIFS), operational since 2025',
                      'note_type': 'Existing Work',
                      'content': 'ECMWF AI Forecasting System (AIFS), operational since 2025.',
                      'source_url': 'https://www.ecmwf.int/en/about/media-centre/news/2025/ecmwfs-ensemble-ai-forecasts-become-operational',
                      'author': 'Human Progress Lab'},
                     {'title': 'Google Flood Hub, with AI river-flood forecasts up to 7 days ahead '
                               'covering 700M+ people in 100+ countries',
                      'note_type': 'Existing Work',
                      'content': 'Google Flood Hub, with AI river-flood forecasts up to 7 days '
                                 'ahead covering 700M+ people in 100+ countries.',
                      'source_url': 'https://research.google/blog/how-ai-is-helping-us-build-a-more-resilient-planet/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=Mz0ikfuE_z0',
             'caption': 'Giving communities earlier warnings of floods and extreme weather with AI '
                        'forecasts'}]},
 {'slug': 'detecting-wildfires-early-enough-to-stop-them-from-spreading',
  'title': 'Detecting wildfires early enough to stop them from spreading',
  'description': 'Wildfires are growing in size and cost, and early detection is critical for fast '
                 'response; people living in fire-prone regions would benefit from faster '
                 'detection and response. Networks of cameras monitored by AI can spot smoke early '
                 'and alert human analysts, and are being adopted across fire-prone regions. '
                 'Progress means ignitions detected within minutes across high-risk areas and '
                 'fewer fires growing into disasters.',
  'domain': 'Climate',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 55,
  'research_notes': [{'title': 'ALERTCalifornia camera network (UC San Diego)',
                      'note_type': 'Existing Work',
                      'content': 'ALERTCalifornia camera network (UC San Diego).',
                      'source_url': 'https://alertcalifornia.org/technology/',
                      'author': 'Human Progress Lab'},
                     {'title': 'Pano AI camera systems used by western US states and communities',
                      'note_type': 'Existing Work',
                      'content': 'Pano AI camera systems used by western US states and '
                                 'communities.',
                      'source_url': 'https://apnews.com/article/ai-wildfire-detection-cameras-194656fe63ea89dbc4661eaf8b79f6bb',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': '/static/media/wildfire-burnout-ops.jpg',
             'caption': 'Detecting wildfires early enough to stop them from spreading'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=izOWprkTqkA',
             'caption': 'Detecting wildfires early enough to stop them from spreading'}]},
 {'slug': 'warning-vulnerable-people-about-dangerous-heat-before-it-strikes',
  'title': 'Warning vulnerable people about dangerous heat before it strikes',
  'description': 'Extreme heat is one of the deadliest weather hazards, and deaths rise sharply '
                 'during heatwaves among older people and outdoor workers; these vulnerable groups '
                 'would benefit most from timely warnings and protective action. Heat-health early '
                 'warning systems and action plans can trigger protective measures, but coverage '
                 'and effectiveness vary widely between countries. Progress means effective heat '
                 'warnings and action plans in place wherever people face dangerous heat, with '
                 'fewer heat-related deaths.',
  'domain': 'Climate',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 50,
  'research_notes': [{'title': 'WMO/WHO heat-health guidance and the Early Warnings for All '
                               'initiative',
                      'note_type': 'Existing Work',
                      'content': 'WMO/WHO heat-health guidance and the Early Warnings for All '
                                 'initiative.',
                      'source_url': 'https://wmo.int/themes/extreme-heat',
                      'author': 'Human Progress Lab'},
                     {'title': 'research showing heat-health emergencies can be forecast at least '
                               'a week ahead (Nature Medicine, 2025)',
                      'note_type': 'Existing Work',
                      'content': 'research showing heat-health emergencies can be forecast at '
                                 'least a week ahead (Nature Medicine, 2025).',
                      'source_url': 'https://www.nature.com/articles/s41591-025-04123-6',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://wmo.int/sites/default/files/2023-03/AdobeStock_300306019.jpeg',
             'caption': 'Warning vulnerable people about dangerous heat before it strikes'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=LOfcD__730k',
             'caption': 'Warning vulnerable people about dangerous heat before it strikes'}]},
 {'slug': 'cutting-methane-emissions-from-cattle-with-feed-additives',
  'title': 'Cutting methane emissions from cattle with feed additives',
  'description': 'Cattle release large amounts of methane, a major source of agricultural '
                 'greenhouse gas emissions; farmers, the dairy and beef sectors and the climate '
                 'would benefit from practical ways to cut it. Feed additives such as 3-NOP reduce '
                 'methane from cattle, and adoption is growing, but cost, delivery in grazing '
                 'systems and farmer incentives limit wider use. Progress means methane-reducing '
                 'practices adopted widely across cattle farming, including grazing systems, with '
                 'verified emission cuts.',
  'domain': 'Climate',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 45,
  'research_notes': [{'title': 'dsm-firmenich Bovaer (3-NOP): reported over 1 million metric tons '
                               'of CO2e avoided since 2022, with EFSA reconfirming safety in Dec '
                               '2026',
                      'note_type': 'Existing Work',
                      'content': 'dsm-firmenich Bovaer (3-NOP): reported over 1 million metric '
                                 'tons of CO2e avoided since 2022, with EFSA reconfirming safety '
                                 'in Dec 2026.',
                      'source_url': 'https://our-company.dsm-firmenich.com/en/our-company/news/trade-news/2026/bovaer-safety-conclusions-confirmed-by-efsa-feedap-while-global-adoption-continues-to-grow.html',
                      'author': 'Human Progress Lab'},
                     {'title': 'recent approvals in China, India and Indonesia',
                      'note_type': 'Existing Work',
                      'content': 'recent approvals in China, India and Indonesia.',
                      'source_url': 'https://our-company.dsm-firmenich.com/en/our-company/news/trade-news/2026/bovaer-safety-conclusions-confirmed-by-efsa-feedap-while-global-adoption-continues-to-grow.html',
                      'author': 'Human Progress Lab'}]},
 {'slug': 'producing-low-carbon-cement-and-concrete-at-commercial-scale',
  'title': 'Producing low-carbon cement and concrete at commercial scale',
  'description': 'Cement and concrete production is one of the largest industrial sources of CO2 '
                 'emissions, and demand for construction materials keeps growing; builders, cities '
                 'and the climate would benefit from low-carbon alternatives. Electrochemical and '
                 'alternative-rock processes, plus clinker substitutes such as calcined clay, aim '
                 "to cut cement's carbon footprint, but commercial plants have faced delays and "
                 'funding setbacks. Progress means low-carbon cement produced at commercial scale '
                 'at competitive cost and used widely in construction.',
  'domain': 'Materials',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 30,
  'research_notes': [{'title': 'Sublime Systems paused its Holyoke plant after losing an $87M DOE '
                               'grant',
                      'note_type': 'Existing Work',
                      'content': 'Sublime Systems paused its Holyoke plant after losing an $87M '
                                 'DOE grant.',
                      'source_url': 'https://www.canarymedia.com/articles/clean-industry/clean-cement-startup-sublime-cuts-jobs',
                      'author': 'Human Progress Lab'},
                     {'title': 'Brimstone had its $189M DOE award reinstated in Dec 2026 for a '
                               'phased scale-up',
                      'note_type': 'Existing Work',
                      'content': 'Brimstone had its $189M DOE award reinstated in Dec 2026 for a '
                                 'phased scale-up.',
                      'source_url': 'https://www.morningstar.com/news/business-wire/20261220860017/brimstone-announces-that-doe-restored-189m-award',
                      'author': 'Human Progress Lab'},
                     {'title': 'DOE-backed calcined clay project at Roanoke Cement',
                      'note_type': 'Existing Work',
                      'content': 'DOE-backed calcined clay project at Roanoke Cement.',
                      'source_url': 'https://www.energy.gov/cmei/oced/industrial-demonstrations-program-selected-and-awarded-projects-cement-and-concrete',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': '/static/media/low-carbon-cement.jpg',
             'caption': 'Producing low-carbon cement and concrete at commercial scale'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=cc5mdBsfQ6g',
             'caption': 'Producing low-carbon cement and concrete at commercial scale'}]},
 {'slug': 'recycling-hard-to-recycle-pet-plastics-with-engineered-enzymes',
  'title': 'Recycling hard-to-recycle PET plastics with engineered enzymes',
  'description': 'Most plastic waste is landfilled, incinerated or downcycled, and food-grade '
                 'recycling is limited; communities, brands and ecosystems would benefit from '
                 'plastics that can be recycled repeatedly. Engineered enzymes can break PET down '
                 'into its building blocks so it can be remade into new plastic, but the first '
                 'industrial plants are still being financed. Progress means enzymatic recycling '
                 'operating at industrial scale and turning more plastic waste into new, '
                 'high-quality material.',
  'domain': 'Materials',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 30,
  'research_notes': [{'title': 'Carbios enzymatic PET biorecycling: as of Sept 2026 its '
                               'Longlaville, France plant was still securing financing before '
                               'construction resumes',
                      'note_type': 'Existing Work',
                      'content': 'Carbios enzymatic PET biorecycling: as of Sept 2026 its '
                                 'Longlaville, France plant was still securing financing before '
                                 'construction resumes.',
                      'source_url': 'https://www.carbios.com/en/carbios-reports-first-half-2026-results/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': '/static/media/pet-bottle-bales.jpg',
             'caption': 'Recycling hard-to-recycle PET plastics with engineered enzymes'}]},
 {'slug': 'recovering-critical-battery-minerals-through-large-scale-battery-recycling',
  'title': 'Recovering critical battery minerals through large-scale battery recycling',
  'description': 'Lithium, cobalt, nickel and copper are costly to mine and come from concentrated '
                 'supply chains, while used batteries hold large amounts of these materials; '
                 'manufacturers, consumers and communities affected by mining would benefit from '
                 'recovering them. Recycling already recovers critical minerals at significant '
                 'scale in some regions. Progress means most end-of-life batteries collected and '
                 'recycled worldwide, supplying a growing share of critical minerals.',
  'domain': 'Materials',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 60,
  'research_notes': [{'title': 'Redwood Materials: Nevada campus produced 60,000+ metric tons of '
                               'materials in the prior year',
                      'note_type': 'Existing Work',
                      'content': 'Redwood Materials: Nevada campus produced 60,000+ metric tons of '
                                 'materials in the prior year.',
                      'source_url': 'https://www.redwoodmaterials.com/news/redwood-begins-critical-materials-recovery-in-south-carolina/',
                      'author': 'Human Progress Lab'},
                     {'title': 'South Carolina campus adding 20,000 metric tons of initial annual '
                               'capacity',
                      'note_type': 'Existing Work',
                      'content': 'South Carolina campus adding 20,000 metric tons of initial '
                                 'annual capacity.',
                      'source_url': 'https://www.redwoodmaterials.com/news/redwood-begins-critical-materials-recovery-in-south-carolina/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://a.storyblok.com/f/170040/4800x2700/4ccc4ecddf/sc_campus_blog.jpg/m/1200x630',
             'caption': 'Recovering critical battery minerals through large-scale battery '
                        'recycling'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=FTHehnj4rEY',
             'caption': 'Recovering critical battery minerals through large-scale battery '
                        'recycling'}]},
 {'slug': 'discovering-useful-new-materials-faster-with-ai-and-autonomous-labs',
  'title': 'Discovering useful new materials faster with AI and autonomous labs',
  'description': 'Finding new materials for batteries, catalysts and carbon capture traditionally '
                 'takes years of trial and error; researchers, industry and the climate would '
                 'benefit from faster discovery of better materials. Deep learning predicts '
                 'millions of candidate materials and self-driving labs try to synthesize them, '
                 'though experts debate how many AI-predicted compounds are truly new and stable. '
                 'Progress means AI-discovered materials that are verified in the lab and go on to '
                 'real-world use.',
  'domain': 'Materials',
  'status': 'Researching',
  'priority': 'Medium',
  'stage': 'Researching',
  'progress': 25,
  'research_notes': [{'title': 'Google DeepMind GNoME',
                      'note_type': 'Existing Work',
                      'content': 'Google DeepMind GNoME.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC10700131/',
                      'author': 'Human Progress Lab'},
                     {'title': 'Lawrence Berkeley National Lab A-Lab',
                      'note_type': 'Existing Work',
                      'content': 'Lawrence Berkeley National Lab A-Lab.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC10700133/',
                      'author': 'Human Progress Lab'},
                     {'title': '2024 Chemistry of Materials critique by Cheetham and Seshadri',
                      'note_type': 'Existing Work',
                      'content': '2024 Chemistry of Materials critique by Cheetham and Seshadri.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC11044265/',
                      'author': 'Human Progress Lab'}]},
 {'slug': 'making-steel-without-coal-using-green-hydrogen',
  'title': 'Making steel without coal using green hydrogen',
  'description': 'Steelmaking is one of the largest industrial sources of CO2 because coal is used '
                 'to reduce iron ore; construction, manufacturing and the climate would benefit '
                 'from near-zero-emission steel. Hydrogen-based direct reduction replaces coal and '
                 'emits mostly water, but first-of-a-kind plants face high costs and delays. '
                 'Progress means green steel produced commercially at competitive cost and making '
                 'up a growing share of global steel.',
  'domain': 'Materials',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 30,
  'research_notes': [{'title': "Stegra's large-scale green steel plant in Boden, Sweden, with "
                               'production slipped toward 2027',
                      'note_type': 'Existing Work',
                      'content': "Stegra's large-scale green steel plant in Boden, Sweden, with "
                                 'production slipped toward 2027.',
                      'source_url': 'https://ourclimate.org/stegra-green-steel-boden-plant-status/',
                      'author': 'Human Progress Lab'},
                     {'title': 'SSAB/HYBRIT fossil-free steel',
                      'note_type': 'Existing Work',
                      'content': 'SSAB/HYBRIT fossil-free steel.',
                      'source_url': 'https://www.hybritdevelopment.se/en/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': '/static/media/steel-mill-interior.jpg',
             'caption': 'Making steel without coal using green hydrogen'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=twTczghAYUg',
             'caption': 'Making steel without coal using green hydrogen'}]},
 {'slug': 'producing-nitrogen-fertilizer-with-low-carbon-ammonia',
  'title': 'Producing nitrogen fertilizer with low-carbon ammonia',
  'description': 'Synthetic nitrogen fertilizer feeds much of the world, but making its ammonia '
                 'from fossil fuels is a major source of emissions and exposes farmers to gas '
                 'price shocks; farmers, food systems and the climate would benefit from cleaner '
                 'production. Renewable ammonia made with green hydrogen could decarbonize '
                 'fertilizer, but projects are few and cost more than conventional production. '
                 'Progress means low-carbon fertilizer produced at scale and affordable enough for '
                 'farmers to use widely.',
  'domain': 'Materials',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 20,
  'research_notes': [{'title': 'Agora Industry Global Green Fertiliser Tracker (2026)',
                      'note_type': 'Existing Work',
                      'content': 'Agora Industry Global Green Fertiliser Tracker (2026).',
                      'source_url': 'https://www.agora-industry.org/data-tools/global-green-fertiliser-tracker-1',
                      'author': 'Human Progress Lab'},
                     {'title': 'UNIDO green ammonia for low-carbon fertilizer report (2026)',
                      'note_type': 'Existing Work',
                      'content': 'UNIDO green ammonia for low-carbon fertilizer report (2026).',
                      'source_url': 'https://hydrogen.unido.org/publication/green-ammonia-low-carbon-fertilizer-production-case-studies-north-africa',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=3y690FnYwBY',
             'caption': 'Producing nitrogen fertilizer with low-carbon ammonia'}]},
 {'slug': 'removing-weeds-without-herbicides-or-hand-labor-using-ai-laser-weeding-robots',
  'title': 'Removing weeds without herbicides or hand labor using AI laser-weeding robots',
  'description': 'Weed control relies on herbicides or scarce, costly hand labor; farmers, farm '
                 'workers and surrounding ecosystems would benefit from effective weeding with '
                 'fewer chemicals. AI vision identifies crops and weeds and lasers kill weeds with '
                 'high accuracy, and the machines are used by growers in several regions, though '
                 'they are expensive for smaller farms. Progress means chemical-free weeding that '
                 'is affordable and accessible to farms of all sizes.',
  'domain': 'Robotics',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 55,
  'research_notes': [{'title': 'Carbon Robotics LaserWeeder, which the company says is used by '
                               'more than 100 growers across North America, Europe and Australia',
                      'note_type': 'Existing Work',
                      'content': 'Carbon Robotics LaserWeeder, which the company says is used by '
                                 'more than 100 growers across North America, Europe and '
                                 'Australia.',
                      'source_url': 'https://www.carbonrobotics.com/laserweeder',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://static1.squarespace.com/static/606b788e71df0270bd2616de/t/6780807c1d7fe058bd2d97a0/1736474757342/LaserWeeder+Blue+Skies++-++1+-+Europe.jpg?format=1500w',
             'caption': 'Removing weeds without herbicides or hand labor using AI laser-weeding '
                        'robots'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=X0AqgWQzrVA',
             'caption': 'Removing weeds without herbicides or hand labor using AI laser-weeding '
                        'robots'}]},
 {'slug': 'automating-harvest-of-delicate-fruits-and-vegetables-amid-farm-labor-shortages',
  'title': 'Automating harvest of delicate fruits and vegetables amid farm labor shortages',
  'description': 'Crops like strawberries are still picked by hand, and growers face labor '
                 'shortages and rising costs; farmers, farm workers and consumers would benefit '
                 'from reliable, affordable harvesting. AI and computer-vision harvesting robots '
                 'can identify and pick delicate fruit, but commercial deployment is still '
                 'limited. Progress means harvesting robots that reliably match or beat hand '
                 'picking in commercial fields and are widely adopted.',
  'domain': 'Robotics',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Piloting',
  'progress': 35,
  'research_notes': [{'title': 'Harvest CROO Robotics: reported in April 2025 that its B8 '
                               'strawberry harvester matched human picking rates in Florida field '
                               'trials',
                      'note_type': 'Existing Work',
                      'content': 'Harvest CROO Robotics: reported in April 2025 that its B8 '
                                 'strawberry harvester matched human picking rates in Florida '
                                 'field trials.',
                      'source_url': 'https://www.harvestcroorobotics.com/press/harvest-croo-demonstrates-commercially-viable-automated-robotic-strawberry-harvesting',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://static1.squarespace.com/static/5f8df4f778ba336db49821c2/5fc669f908845d0924672179/681289b95f09744a6069c255/1746050693150/Harvest_CROO_B8_Robotic_Autonomus_Strawberry_Harvester_Picking_in_a_Strawberry_Field_2024-2025_Florida_Pick_Season_4.jpg?format=1500w',
             'caption': 'Automating harvest of delicate fruits and vegetables amid farm labor '
                        'shortages'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=TNghW8qaQbQ',
             'caption': 'Automating harvest of delicate fruits and vegetables amid farm labor '
                        'shortages'}]},
 {'slug': 'restoring-mobility-for-people-with-paralysis-using-wearable-robotic-exoskeletons',
  'title': 'Restoring mobility for people with paralysis using wearable robotic exoskeletons',
  'description': 'Spinal cord injury, stroke and other conditions leave many people unable to '
                 'walk, with health complications from prolonged sitting; people with paralysis '
                 'and their caregivers would benefit from restored mobility. Powered exoskeletons '
                 'help users stand and walk in rehabilitation and, for some, at home, but cost and '
                 'eligibility limit access. Progress means affordable exoskeletons that many more '
                 'people with mobility impairments can use in daily life.',
  'domain': 'Robotics',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 45,
  'research_notes': [{'title': 'Ekso Bionics (EksoNR, Ekso Indego Personal)',
                      'note_type': 'Existing Work',
                      'content': 'Ekso Bionics (EksoNR, Ekso Indego Personal).',
                      'source_url': 'https://eksobionics.com/personal-use/',
                      'author': 'Human Progress Lab'},
                     {'title': 'personal exoskeletons from ReWalk/Lifeward and Wandercraft',
                      'note_type': 'Existing Work',
                      'content': 'personal exoskeletons from ReWalk/Lifeward and Wandercraft.',
                      'source_url': 'https://www.christopherreeve.org/todays-care/living-with-paralysis/rehabilitation/personal-exoskeletons/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://www.christopherreeve.org/wp-content/uploads/2025/01/Exoskeletons--scaled.jpg',
             'caption': 'Restoring mobility for people with paralysis using wearable robotic '
                        'exoskeletons'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=-ED3Spz2ISA',
             'caption': 'Restoring mobility for people with paralysis using wearable robotic '
                        'exoskeletons'}]},
 {'slug': 'searching-collapsed-buildings-for-disaster-survivors-with-robots',
  'title': 'Searching collapsed buildings for disaster survivors with robots',
  'description': 'After earthquakes and building collapses, rescuers cannot safely reach many '
                 'voids where survivors may be trapped; disaster survivors and rescue teams would '
                 'benefit from faster, safer searches. Snake-like and other search robots with '
                 'cameras can enter tight spaces and help teams locate survivors, and have been '
                 'used in real disaster responses, but are not yet standard rescue equipment. '
                 'Progress means search robots routinely available to rescue teams and helping '
                 'find survivors faster.',
  'domain': 'Robotics',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Piloting',
  'progress': 30,
  'research_notes': [{'title': 'Carnegie Mellon University Biorobotics Lab snake robots, used with '
                               'international search-and-rescue teams after the 2026 earthquakes '
                               'in Venezuela',
                      'note_type': 'Existing Work',
                      'content': 'Carnegie Mellon University Biorobotics Lab snake robots, used '
                                 'with international search-and-rescue teams after the 2026 '
                                 'earthquakes in Venezuela.',
                      'source_url': 'https://www.cmu.edu/news/stories/archives/2026/july/snake-robots-support-earthquake-search-and-rescue-in-venezuela',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://www.cmu.edu/news/sites/default/files/styles/embedded_max/public/2026-08/venezuela%20photo%2001%20crop.jpg.webp?itok=h81vK03U',
             'caption': 'Searching collapsed buildings for disaster survivors with robots'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=ajhZiGYq3Pw',
             'caption': 'Searching collapsed buildings for disaster survivors with robots'}]},
 {'slug': 'supporting-overstretched-elder-care-workers-with-care-robots',
  'title': 'Supporting overstretched elder-care workers with care robots',
  'description': 'Aging populations face severe shortages of care workers, straining nursing homes '
                 'and families; older people, caregivers and care staff would benefit from support '
                 'that eases physically demanding work. Care robots can take on routine or '
                 'strenuous tasks, and early evidence suggests they can complement rather than '
                 'replace caregivers. Progress means care robots that measurably improve care '
                 'quality and staff retention and are widely adopted in care settings.',
  'domain': 'Robotics',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 35,
  'research_notes': [{'title': 'Care robots in Japanese nursing homes',
                      'note_type': 'Existing Work',
                      'content': 'Care robots in Japanese nursing homes.',
                      'source_url': 'https://news.stanford.edu/stories/2026/08/care-robots-japan-employment-labor-shortage-research',
                      'author': 'Human Progress Lab'},
                     {'title': 'Stanford-led study (2026) found robot adoption raised care worker '
                               'employment by 28% and eased retention problems',
                      'note_type': 'Existing Work',
                      'content': 'Stanford-led study (2026) found robot adoption raised care '
                                 'worker employment by 28% and eased retention problems.',
                      'source_url': 'https://news.stanford.edu/stories/2026/08/care-robots-japan-employment-labor-shortage-research',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=Ochuq--Agoc',
             'caption': 'Supporting overstretched elder-care workers with care robots'}]},
 {'slug': 'giving-every-student-an-effective-personal-ai-tutor',
  'title': 'Giving every student an effective personal AI tutor',
  'description': 'One-on-one tutoring is highly effective but too expensive to give to every '
                 'student; students who lack access to individual support would benefit most. '
                 'Generative AI tutors could offer personalized coaching at scale, but a large '
                 'two-year trial found modest gains, largely because students engaged with the '
                 'tutor infrequently. Progress means AI tutoring that students actually use and '
                 'that produces learning gains comparable to human tutoring.',
  'domain': 'Education',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 35,
  'research_notes': [{'title': 'Khan Academy Khanmigo: two-year randomized trial in 18 Tennessee '
                               'middle schools (NBER, Aug 2026) found gains of about 0.06-0.08 SD '
                               'per school year, similar to practice without AI',
                      'note_type': 'Existing Work',
                      'content': 'Khan Academy Khanmigo: two-year randomized trial in 18 Tennessee '
                                 'middle schools (NBER, Aug 2026) found gains of about 0.06-0.08 '
                                 'SD per school year, similar to practice without AI.',
                      'source_url': 'https://www.nber.org/papers/w35620',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=rnIgnS8Susg',
             'caption': 'Giving every student an effective personal AI tutor'}]},
 {'slug': 'making-phones-and-learning-tools-accessible-to-sign-language-users',
  'title': 'Making phones and learning tools accessible to sign language users',
  'description': 'An estimated 70 million Deaf and hard-of-hearing people use sign languages, yet '
                 'phones and digital tools have long required typing or interpreters; Deaf and '
                 'hard-of-hearing people would benefit from using their own languages with '
                 'technology. AI sign-language-to-text models now let users sign to their devices, '
                 'though current products support only American Sign Language to English. Progress '
                 'means accurate sign-language input and translation across many sign languages '
                 'and devices.',
  'domain': 'Education',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 40,
  'research_notes': [{'title': 'Google DeepMind SL2T model, launched Aug 2026 in Gboard and Live '
                               'Transcribe on Pixel 11 for ASL to English',
                      'note_type': 'Existing Work',
                      'content': 'Google DeepMind SL2T model, launched Aug 2026 in Gboard and Live '
                                 'Transcribe on Pixel 11 for ASL to English.',
                      'source_url': 'https://deepmind.google/blog/putting-sign-language-ai-into-users-hands/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://storage.googleapis.com/gweb-uniblog-publish-prod/images/American_Sign_Language_Pixel_11_Pro_Fold_so.max-1440x810.png',
             'caption': 'Making phones and learning tools accessible to sign language users'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=DDjr6gXqtN8',
             'caption': 'Making phones and learning tools accessible to sign language users'}]},
 {'slug': 'reducing-teacher-workload-with-ai-lesson-planning-assistants',
  'title': 'Reducing teacher workload with AI lesson-planning assistants',
  'description': 'Teachers spend many hours preparing lessons and materials, contributing to '
                 'burnout and attrition; teachers and their students would benefit from less time '
                 'lost to preparation. AI assistants that generate curriculum-aligned lesson plans '
                 'can save time, and a randomized trial found workload reductions without lowering '
                 'resource quality. Progress means teachers widely saving meaningful time while '
                 'lesson quality and student learning are maintained or improved.',
  'domain': 'Education',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 40,
  'research_notes': [{'title': 'Oak National Academy Aila: NFER randomized trial with 464 teachers '
                               'found lesson preparation time fell to 76% of the comparison group, '
                               'saving about 49 minutes per week',
                      'note_type': 'Existing Work',
                      'content': 'Oak National Academy Aila: NFER randomized trial with 464 '
                                 'teachers found lesson preparation time fell to 76% of the '
                                 'comparison group, saving about 49 minutes per week.',
                      'source_url': 'https://www.nfer.ac.uk/publications/lesson-planning-using-ai-lesson-assistant-aila-a-teacher-choices-trial/',
                      'author': 'Human Progress Lab'}]},
 {'slug': 'making-speech-technology-work-for-low-resource-languages',
  'title': 'Making speech technology work for low-resource languages',
  'description': 'Speech recognition approaches human accuracy in major languages, but most of '
                 "Africa's more than 2,000 languages have little or no usable support, limiting "
                 'voice-based learning and services; speakers of these languages, including '
                 'children learning to read, would benefit. Open multilingual models are starting '
                 'to close this gap. Progress means accurate, usable speech technology available '
                 'in hundreds of low-resource languages and used in education and public services.',
  'domain': 'Education',
  'status': 'Researching',
  'priority': 'Medium',
  'stage': 'Researching',
  'progress': 25,
  'research_notes': [{'title': 'SunflowerASR, an open speech recognition model for 51 African '
                               'languages (AI for African Languages Conference 2026)',
                      'note_type': 'Existing Work',
                      'content': 'SunflowerASR, an open speech recognition model for 51 African '
                                 'languages (AI for African Languages Conference 2026).',
                      'source_url': 'https://proceedings.mlr.press/v362/hu26a.html',
                      'author': 'Human Progress Lab'},
                     {'title': "research on speech-based assessment of children's reading",
                      'note_type': 'Existing Work',
                      'content': "research on speech-based assessment of children's reading.",
                      'source_url': 'https://proceedings.mlr.press/v362/hu26a.html',
                      'author': 'Human Progress Lab'}]},
 {'slug': 'helping-blind-and-low-vision-people-understand-the-visual-world-with-ai',
  'title': 'Helping blind and low-vision people understand the visual world with AI',
  'description': 'Blind and low-vision people face daily barriers reading text, identifying '
                 'objects and navigating unfamiliar places; they would benefit from tools that '
                 'describe the visual world reliably. Smartphone apps that use AI to describe '
                 'scenes, read text and answer questions about images increase independence, '
                 'though accuracy and reliability still vary. Progress means AI assistance that is '
                 'accurate, affordable and trusted enough for blind and low-vision people to rely '
                 'on daily.',
  'domain': 'Education',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 55,
  'research_notes': [{'title': 'Microsoft Seeing AI',
                      'note_type': 'Existing Work',
                      'content': 'Microsoft Seeing AI.',
                      'source_url': 'https://nfb.org/resources/publications-and-media/access-podcast/look-some-smartphone-visual-interpretation-apps',
                      'author': 'Human Progress Lab'},
                     {'title': 'Be My Eyes Be My AI',
                      'note_type': 'Existing Work',
                      'content': 'Be My Eyes Be My AI.',
                      'source_url': 'https://nfb.org/resources/publications-and-media/access-podcast/look-some-smartphone-visual-interpretation-apps',
                      'author': 'Human Progress Lab'},
                     {'title': 'Google Gemini and other AI visual interpretation apps reviewed by '
                               'the National Federation of the Blind (2026)',
                      'note_type': 'Existing Work',
                      'content': 'Google Gemini and other AI visual interpretation apps reviewed '
                                 'by the National Federation of the Blind (2026).',
                      'source_url': 'https://nfb.org/resources/publications-and-media/access-podcast/look-some-smartphone-visual-interpretation-apps',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=DybczED-GKE',
             'caption': 'Helping blind and low-vision people understand the visual world with '
                        'AI'}]},
 {'slug': 'connecting-new-clean-power-and-storage-to-the-grid-faster',
  'title': 'Connecting new clean power and storage to the grid faster',
  'description': 'Thousands of gigawatts of proposed generation and storage are waiting in '
                 'interconnection queues, and projects that get built are taking longer to '
                 'complete required studies; electricity users would benefit from faster access to '
                 'new, often cheaper clean power. Faster interconnection processes and better use '
                 'of existing lines through reconductoring and grid-enhancing technologies can add '
                 'capacity sooner. Progress means shorter waits to connect new projects and more '
                 'grid capacity available for growing demand.',
  'domain': 'Infrastructure',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 35,
  'research_notes': [{'title': 'Berkeley Lab Queued Up 2026: over 2,060 GW of generation and '
                               'storage seeking grid connection at end of 2025',
                      'note_type': 'Existing Work',
                      'content': 'Berkeley Lab Queued Up 2026: over 2,060 GW of generation and '
                                 'storage seeking grid connection at end of 2025.',
                      'source_url': 'https://emp.lbl.gov/queued-2026-edition-characteristics-power-plants-seeking-transmission-interconnection-end-2025',
                      'author': 'Human Progress Lab'},
                     {'title': 'US DOE SPARK program funding reconductoring and grid-enhancing '
                               'technologies',
                      'note_type': 'Existing Work',
                      'content': 'US DOE SPARK program funding reconductoring and grid-enhancing '
                                 'technologies.',
                      'source_url': 'https://www.energy.gov/oe/speed-power-through-accelerated-reconductoring-and-other-key-advanced-transmission-technology',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': '/static/media/transmission-lines-500kv.png',
             'caption': 'Connecting new clean power and storage to the grid faster'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=GN9Nghb9rU0',
             'caption': 'Connecting new clean power and storage to the grid faster'}]},
 {'slug': 'inspecting-aging-bridges-and-roads-faster-and-more-consistently',
  'title': 'Inspecting aging bridges and roads faster and more consistently',
  'description': 'Many bridges and roads are aging, and traditional inspections rely on manual '
                 'visual surveys that are labor-intensive, subjective and sometimes unsafe; '
                 'drivers, communities and infrastructure agencies would benefit from earlier '
                 'detection of damage. Drones and AI can detect and grade defects from images, '
                 'helping agencies prioritize repairs. Progress means inspections that are faster, '
                 'safer and more consistent, leading to timely repairs and fewer structural '
                 'failures.',
  'domain': 'Infrastructure',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 35,
  'research_notes': [{'title': 'University of Maryland research on AI bridge defect detection from '
                               'drone imagery (Communications Engineering, 2026)',
                      'note_type': 'Existing Work',
                      'content': 'University of Maryland research on AI bridge defect detection '
                                 'from drone imagery (Communications Engineering, 2026).',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC13809203/',
                      'author': 'Human Progress Lab'},
                     {'title': 'autonomous UAV inspection research for steel railway bridges',
                      'note_type': 'Existing Work',
                      'content': 'autonomous UAV inspection research for steel railway bridges.',
                      'source_url': 'https://www.nature.com/articles/s41598-026-68249-4',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': '/static/media/bridge-inspection.jpg',
             'caption': 'Inspecting aging bridges and roads faster and more consistently'}]},
 {'slug': 'keeping-power-on-during-disasters-with-resilient-community-microgrids',
  'title': 'Keeping power on during disasters with resilient community microgrids',
  'description': 'Storms and fragile grids leave communities without power for days or weeks, '
                 'disrupting water, health care and communications; residents of disaster-prone '
                 'and remote areas would benefit most. Solar, storage and microgrids that can '
                 'operate independently of the main grid can keep critical services running. '
                 'Progress means vulnerable communities able to keep essential services powered '
                 'through disasters, at affordable cost.',
  'domain': 'Infrastructure',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 40,
  'research_notes': [{'title': 'Cooperativa Hidroelectrica de la Montana microgrids in Puerto '
                               'Rico, cleared to operate by the regulator in Jan 2026',
                      'note_type': 'Existing Work',
                      'content': 'Cooperativa Hidroelectrica de la Montana microgrids in Puerto '
                                 'Rico, cleared to operate by the regulator in Jan 2026.',
                      'source_url': 'https://www.thenews.coop/puerto-ricos-first-electric-co-op-cleared-to-run-its-microgrids/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=-1hPfmCbeGA',
             'caption': 'Keeping power on during disasters with resilient community microgrids'}]},
 {'slug': 'decarbonizing-heating-with-heat-pumps-and-cleaner-district-heating',
  'title': 'Decarbonizing heating with heat pumps and cleaner district heating',
  'description': 'Heating buildings relies heavily on fossil fuels, driving emissions and exposure '
                 'to fuel price swings; households, cities and the climate would benefit from '
                 'cleaner, more efficient heating. Heat pumps, including large units that recover '
                 'heat from wastewater or seawater for district heating, can cut emissions, but '
                 'upfront costs and building retrofits slow adoption. Progress means heat pumps '
                 'and clean district heating becoming the affordable default for heating homes and '
                 'cities.',
  'domain': 'Infrastructure',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 50,
  'research_notes': [{'title': 'IEA Heat Pump Monitor 2026',
                      'note_type': 'Existing Work',
                      'content': 'IEA Heat Pump Monitor 2026.',
                      'source_url': 'https://www.iea.org/reports/heat-pump-monitor-2026',
                      'author': 'Human Progress Lab'},
                     {'title': "Helen's Eiranranta heat pump plant in Helsinki, which began "
                               'operating in 2026 and produces about 300 GWh of district heating a '
                               'year from treated wastewater',
                      'note_type': 'Existing Work',
                      'content': "Helen's Eiranranta heat pump plant in Helsinki, which began "
                                 'operating in 2026 and produces about 300 GWh of district heating '
                                 'a year from treated wastewater.',
                      'source_url': 'https://www.helen.fi/en/news/2026/eiranrannassa-kaynnistyi-uuden-teknologian-lampopumppulaitos--lampoa-talteen-jopa-5-asteisesta-vedesta',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://www.helen.fi/contentassets/ab067db6e65a47bd9541a2908dab3571/eiranranta-teaser-ja-open-graph-1200x630.jpg',
             'caption': 'Decarbonizing heating with heat pumps and cleaner district heating'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=YUmFQM4jvD8',
             'caption': 'Decarbonizing heating with heat pumps and cleaner district heating'}]},
 {'slug': 'building-affordable-housing-faster-and-at-lower-cost',
  'title': 'Building affordable housing faster and at lower cost',
  'description': 'Housing shortages and high construction costs leave many people unable to afford '
                 'decent homes; low- and middle-income households and communities facing '
                 'homelessness would benefit most. Factory-built modular housing and 3D-printed '
                 'construction promise faster, cheaper building, but modular methods remain a '
                 'small share of construction and cost savings are inconsistent. Progress means '
                 'new building methods that reliably deliver quality homes faster and at lower '
                 'cost, at meaningful scale.',
  'domain': 'Infrastructure',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Prototyping',
  'progress': 30,
  'research_notes': [{'title': 'ICON 3D-printed homes, including 100+ homes at Community First! '
                               'Village in Austin',
                      'note_type': 'Existing Work',
                      'content': 'ICON 3D-printed homes, including 100+ homes at Community First! '
                                 'Village in Austin.',
                      'source_url': 'https://www.axios.com/local/austin/2026/07/15/icon-texas-3d-printed-homes-community-first-village',
                      'author': 'Human Progress Lab'},
                     {'title': 'modular apartment projects, which with panelized construction were '
                               'about 3% of US multifamily buildings completed in 2025',
                      'note_type': 'Existing Work',
                      'content': 'modular apartment projects, which with panelized construction '
                                 'were about 3% of US multifamily buildings completed in 2025.',
                      'source_url': 'https://www.housingwire.com/articles/modular-housing-was-supposed-to-be-cheaper/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://www.housingwire.com/wp-content/uploads/2026/12/modular-apartment-construction.png',
             'caption': 'Building affordable housing faster and at lower cost'},
            {'media_type': 'video',
             'url': 'https://www.youtube.com/watch?v=wnCII1v6W5o',
             'caption': 'Building affordable housing faster and at lower cost'}]},
 {'slug': 'connecting-remote-schools-and-communities-to-reliable-internet',
  'title': 'Connecting remote schools and communities to reliable internet',
  'description': 'Many remote schools and communities still lack internet access, cutting students '
                 'off from online learning resources and digital skills; students and teachers in '
                 'isolated areas would benefit most. Satellite broadband, local ownership and '
                 'reliable power can connect them, but cost and maintenance remain barriers. '
                 'Progress means remote schools and communities reliably online and able to use '
                 'digital learning resources.',
  'domain': 'Infrastructure',
  'status': 'In Progress',
  'priority': 'Medium',
  'stage': 'Scaling',
  'progress': 50,
  'research_notes': [{'title': 'Satellite and community connectivity programs for remote schools '
                               'in the Philippines, where about 12,000 schools remain unconnected '
                               '(Asian Development Bank, 2026)',
                      'note_type': 'Existing Work',
                      'content': 'Satellite and community connectivity programs for remote schools '
                                 'in the Philippines, where about 12,000 schools remain '
                                 'unconnected (Asian Development Bank, 2026).',
                      'source_url': 'https://blogs.adb.org/blog/how-satellite-and-community-action-are-connecting-remote-schools',
                      'author': 'Human Progress Lab'},
                     {'title': 'Starlink and other low-Earth-orbit satellite services',
                      'note_type': 'Existing Work',
                      'content': 'Starlink and other low-Earth-orbit satellite services.',
                      'source_url': 'https://blogs.adb.org/blog/how-satellite-and-community-action-are-connecting-remote-schools',
                      'author': 'Human Progress Lab'}]}]
