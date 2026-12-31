"""Accepted unpublished catalog drafts from owner-approved batch-007 r3.

These payloads are applied by ``db.seed_accepted_catalog_batch_007``
(markers ``seed_accepted_catalog_batch_007_r3`` and
``seed_accepted_catalog_batch_007_copy_20261231``). Problems are matched by
slug. Bundle wording is stored unchanged except for three CPO copy edits on
31 Dec 2026. An earlier r2 seed is refreshed when the stored copy still
matches the r2 wording. A later pass refreshes stored r3 bottleneck titles
and the first dementia tau explanation when those rows still match r3.

The top-of-page description is the bundle ``description`` only. ``existing_work``
is kept on the payload and is not appended to the description. Grants and
watchlist grants from the bundle are not seeded. Open questions come from the
bundle ``open_questions`` list.
"""
from __future__ import annotations

ACCEPTED_CATALOG_BATCH_007_KEY = "seed_accepted_catalog_batch_007"
ACCEPTED_CATALOG_BATCH_007_R3_KEY = "seed_accepted_catalog_batch_007_r3"
ACCEPTED_CATALOG_BATCH_007_COPY_KEY = "seed_accepted_catalog_batch_007_copy_20261231"

NEW_PROBLEMS = [{'slug': 'screening-for-dementia-early-and-cheaply',
  'title': 'Screening for dementia early and cheaply',
  'description': 'In 2021, 57 million people were living with dementia worldwide, and over 60% of '
                 "them lived in low- and middle-income countries. That same year, Alzheimer's "
                 'Disease International estimated that 75% of people with dementia worldwide had '
                 'not been diagnosed. Standard diagnosis can require expensive scans, while blood '
                 'tests cleared in the US can help assess people who already have symptoms.',
  'existing_work': 'Primary care is the everyday care people get from their usual doctor or '
                   'clinic. Fujirebio makes Lumipulse, the first blood test the US Food and Drug '
                   "Administration (FDA) cleared to help diagnose Alzheimer's. Roche and Eli Lilly "
                   'developed the Elecsys pTau217 blood test, which measures a form of the tau '
                   "protein linked to Alzheimer's disease. Elecsys pTau217 was cleared for primary "
                   'and specialist care. Swedish BioFINDER runs primary-care studies of early '
                   'diagnostic tests. The World Health Organization set requirements in 2024 for '
                   "affordable Alzheimer's blood tests suitable for places with limited resources.",
  'domain': 'Health',
  'status': 'Open',
  'priority': 'High',
  'stage': 'Piloting',
  'progress': 25,
  'source_links': ['https://www.who.int/news-room/fact-sheets/detail/dementia',
                   'https://www.alzint.org/news-events/news/over-41-million-cases-of-dementia-go-undiagnosed-across-the-globe-world-alzheimer-report-reveals/',
                   'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:39068545%20AND%20SRC:MED&resultType=core&format=json',
                   'https://doi.org/10.1001/jama.2024.13855',
                   'https://www.fda.gov/news-events/press-announcements/fda-clears-first-blood-test-used-diagnosing-alzheimers-disease',
                   'https://diagnostics.roche.com/us/en/news-listing/2026/fda-elecsys-ptau217-alzheimers-blood-test.html',
                   'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:41212562%20AND%20SRC:MED&resultType=core&format=json',
                   'https://doi.org/10.1001/jamanetworkopen.2025.42222',
                   'https://www.uspreventiveservicestaskforce.org/uspstf/recommendation/cognitive-impairment-in-older-adults-screening'],
  'research_notes': [{'title': "Blood test found Alzheimer's-related changes more accurately than "
                               'doctors in Sweden',
                      'note_type': 'Paper',
                      'content': 'A 2024 study examined 1,213 patients in Sweden who were being '
                                 'evaluated for problems with memory or thinking. Primary care is '
                                 'the everyday care people get from their usual doctor or clinic. '
                                 'Diagnostic accuracy is the percentage of cases in which '
                                 "Alzheimer's disease was correctly identified or ruled out. Among "
                                 "patients in primary care, doctors' assessments had a diagnostic "
                                 "accuracy of 61% for identifying Alzheimer's disease, compared "
                                 'with 91% using a blood test score. Dementia specialists had a '
                                 'diagnostic accuracy of 73%, compared with 91% using the blood '
                                 'test score. Half of the patients assessed in primary care and '
                                 "specialist care had Alzheimer's-related brain changes. The "
                                 'authors say future studies should evaluate how the use of these '
                                 'blood tests influences patient care.',
                      'source_url': 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:39068545%20AND%20SRC:MED&resultType=core&format=json',
                      'author': 'Palmqvist S, Tideman P, Mattsson-Carlgren N, et al. (JAMA)'},
                     {'title': "US regulator cleared two Alzheimer's blood tests for people 55 and "
                               'older with symptoms',
                      'note_type': 'Existing Work',
                      'content': 'Amyloid plaques are clumps of a protein that builds up in the '
                                 "brains of people with Alzheimer's disease. On 16 May 2025, the "
                                 'US Food and Drug Administration (FDA) cleared the Fujirebio '
                                 'Lumipulse blood test for early detection of amyloid plaques '
                                 "associated with Alzheimer's disease in adults aged 55 years and "
                                 'older who showed signs and symptoms of the disease, in '
                                 'specialized care settings. Elecsys pTau217 is a blood test that '
                                 'measures a form of tau, a protein that forms tangles inside '
                                 "brain cells, linked to Alzheimer's disease. On 24 August 2026, "
                                 'Roche announced FDA clearance of its Elecsys pTau217 blood test '
                                 'for use in primary care and specialist care, for people 55 years '
                                 'and older with signs, symptoms or complaints of worsening memory '
                                 'or thinking. Roche says the test is not intended to be used on '
                                 'its own. Neither clearance covers screening people without '
                                 'symptoms.',
                      'source_url': 'https://www.fda.gov/news-events/press-announcements/fda-clears-first-blood-test-used-diagnosing-alzheimers-disease',
                      'author': 'U.S. Food and Drug Administration; Roche'},
                     {'title': 'Questionnaire and computer checks modestly raised dementia '
                               'diagnoses in Indianapolis',
                      'note_type': 'Paper',
                      'content': 'In this randomized clinical trial, chance determined which '
                                 'clinics used the new tools. Federally qualified primary health '
                                 'care clinics are US clinics that receive federal funding and '
                                 'serve people who have limited access to health care. The trial '
                                 'ran from July 2022 to July 2024 in nine of these clinics in '
                                 'Indianapolis, Indiana, with 5,325 patients. A machine learning '
                                 'tool is a computer program that learns to find patterns in data. '
                                 'Within 12 months, 12.4% of patients in clinics giving usual care '
                                 'received a new dementia diagnosis. Compared with usual care, a '
                                 'new dementia diagnosis was more likely in clinics using the '
                                 'Quick Dementia Rating System questionnaire together with a '
                                 'machine learning tool that uses health records (15.4%). Clinics '
                                 'using the machine learning tool alone did not show a higher '
                                 'chance of a new diagnosis than clinics giving usual care '
                                 '(10.3%). The trial was in one US city and measured recorded '
                                 'diagnoses.',
                      'source_url': 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:41212562%20AND%20SRC:MED&resultType=core&format=json',
                      'author': 'Boustani MA, et al. (JAMA Network Open)'},
                     {'title': '2020: US panel found insufficient evidence on screening older '
                               'adults without symptoms',
                      'note_type': 'Research Note',
                      'content': 'In its 2020 recommendation on adults aged 65 and older, the US '
                                 'Preventive Services Task Force said the evidence is insufficient '
                                 'to assess the balance of benefits and harms of screening older '
                                 'adults for problems with memory or thinking. Its page says the '
                                 'recommendation is being updated.',
                      'source_url': 'https://www.uspreventiveservicestaskforce.org/uspstf/recommendation/cognitive-impairment-in-older-adults-screening',
                      'author': 'US Preventive Services Task Force'},
                     {'title': 'Diagnosing dementia depends on costly scans, spinal fluid tests '
                               'and scarce specialists.',
                      'note_type': 'Bottleneck',
                      'content': 'Spinal fluid tests examine fluid collected from the spine. PET '
                                 "is a type of scan that can show signs of Alzheimer's disease in "
                                 'the brain. MRI is a different type of scan that takes detailed '
                                 "pictures of the brain. Alzheimer's Disease International said in "
                                 '2021 that current dementia diagnostic methods are notoriously '
                                 'complex, involving expensive PET or MRI scans, or spinal fluid '
                                 'tests. It said the resources for these diagnostic methods, and '
                                 'the specialist healthcare professionals trained to provide these '
                                 'services, are in limited supply around the world. The same 2021 '
                                 'report estimated that 75% of people with dementia worldwide were '
                                 'not diagnosed, and as many as 90% in lower-to-middle-income '
                                 'countries. These figures are from 2021.',
                      'source_url': 'https://www.alzint.org/news-events/news/over-41-million-cases-of-dementia-go-undiagnosed-across-the-globe-world-alzheimer-report-reveals/',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/e/e8/Superior-pattern-processing-is-the-essence-of-the-evolved-human-brain-fnins-08-00265-g0004.jpg',
             'caption': 'Three hand-drawn clocks from a test used to check for dementia. The left '
                        'clock and the middle clock both have clock hands, and the left clock '
                        'shows a normal result. The middle clock shows mild problems with memory '
                        'or thinking, called MCI. AD, as written on the middle and right clocks, '
                        "is short for Alzheimer's disease. The right clock shows late-stage "
                        'disease, with scattered numbers and no clear hands. Image: Mattson M, '
                        'Frontiers in Neuroscience, 2014, CC BY 3.0, via Wikimedia Commons.',
             'source_url': 'https://commons.wikimedia.org/wiki/File:Superior-pattern-processing-is-the-essence-of-the-evolved-human-brain-fnins-08-00265-g0004.jpg',
             'license': 'CC BY 3.0',
             'credit': 'Mattson M',
             'license_url': 'https://creativecommons.org/licenses/by/3.0/'}],
  'open_questions': [{'id': 'b007-dementia-oq1',
                      'question': 'Do the benefits of checking older adults without symptoms for '
                                  'memory or thinking problems outweigh the harms?',
                      'source_urls': ['https://www.uspreventiveservicestaskforce.org/uspstf/recommendation/cognitive-impairment-in-older-adults-screening']},
                     {'id': 'b007-dementia-oq2',
                      'question': "How does using blood tests for Alzheimer's disease affect the "
                                  'care patients receive?',
                      'source_urls': ['https://doi.org/10.1001/jama.2024.13855']}]},
 {'slug': 'slowing-or-preventing-alzheimers-disease-and-widening-access-to-new-treatments',
  'title': "Slowing or preventing Alzheimer's disease and widening access to new treatments",
  'description': 'The World Health Organization says 57 million people had dementia worldwide in '
                 "2021; Alzheimer's disease, its most common form, may contribute to 60–70% of "
                 'cases. In 18-month trials, the drugs lecanemab and donanemab slowed decline '
                 "modestly in early Alzheimer's disease but can cause brain swelling or bleeding. "
                 'The Lancet Commission says these drugs are expensive and need close monitoring, '
                 'which many healthcare systems are not equipped to provide.',
  'existing_work': 'Eisai makes lecanemab and Eli Lilly makes donanemab. Both drugs are designed '
                   'to clear amyloid, a protein that builds up in the brains of people with '
                   "Alzheimer's disease. The US Food and Drug Administration (FDA) approved "
                   'lecanemab in July 2023 and donanemab in July 2024. ApoE4 is an inherited form '
                   'of a gene; people with two copies have a higher risk of brain swelling or '
                   'bleeding from these drugs. The European Commission authorised lecanemab in '
                   'April 2025 and donanemab in September 2025, both only for people with one or '
                   'no copy of the ApoE4 gene. The Lancet Commission on dementia and the World '
                   'Health Organization publish evidence on prevention, including 14 risk factors '
                   'for dementia that can be changed. These prevention findings cover dementia '
                   "overall, not Alzheimer's disease alone.",
  'domain': 'Health',
  'status': 'Open',
  'priority': 'High',
  'stage': 'Piloting',
  'progress': 20,
  'source_links': ['https://www.who.int/news-room/fact-sheets/detail/dementia',
                   'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:36449413%20AND%20SRC:MED&resultType=core&format=json',
                   'https://doi.org/10.1056/nejmoa2212948',
                   'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:37459141%20AND%20SRC:MED&resultType=core&format=json',
                   'https://doi.org/10.1001/jama.2023.13239',
                   'https://www.ema.europa.eu/en/documents/medicine-qa/questions-answers-approval-marketing-authorisation-leqembi-lecanemab_en.pdf',
                   'https://www.ema.europa.eu/en/documents/medicine-qa/questions-answers-approval-marketing-authorisation-kisunla-donanemab-outcome-re-examination_en.pdf',
                   'https://www.fda.gov/news-events/press-announcements/fda-converts-novel-alzheimers-disease-treatment-traditional-approval',
                   'https://www.fda.gov/drugs/news-events-human-drugs/fda-approves-treatment-adults-alzheimers-disease',
                   'https://www.nice.org.uk/news/articles/the-benefits-of-alzheimers-treatments-donanemab-and-lecanemab-remain-too-small-to-justify-the-additional-costs-says-nice-in-final-draft-guidance',
                   'https://www.nice.org.uk/guidance/indevelopment/gid-ta11220',
                   'https://www.nice.org.uk/guidance/indevelopment/gid-ta11221',
                   'https://doi.org/10.1016/s0140-6736%2824%2901296-0',
                   'https://pmc.ncbi.nlm.nih.gov/articles/PMC10623183/',
                   'https://doi.org/10.1148/radiol.222441'],
  'research_notes': [{'title': "Lecanemab slowed early Alzheimer's decline modestly over 18 months "
                               'in 1,795 people',
                      'note_type': 'Paper',
                      'content': 'A phase 3 trial tests a drug in a large group of people to see '
                                 'how well it works and how safe it is. In a randomized trial, '
                                 'chance decides which treatment each participant receives. AD is '
                                 "short for Alzheimer's disease. The trial was called CLARITY AD. "
                                 'A placebo is a comparison treatment without the active drug. In '
                                 "this trial, 1,795 participants with early Alzheimer's disease "
                                 'were assigned to lecanemab or placebo. CDR-SB, short for '
                                 'Clinical Dementia Rating-Sum of Boxes, is a scale that measures '
                                 "how severe Alzheimer's disease is, from 0 to 18. Higher scores "
                                 'show more severe problems. The average change on this scale at '
                                 '18 months was 1.21 with lecanemab and 1.66 with placebo, a '
                                 'difference of -0.45. The difference of -0.45 shows that people '
                                 'taking lecanemab worsened, on average, by 0.45 points less than '
                                 'people taking placebo. Brain scans showed swelling linked to '
                                 'amyloid in 12.6% of participants on lecanemab. The authors '
                                 'concluded that lecanemab resulted in moderately less decline in '
                                 'thinking and in everyday abilities than placebo at 18 months but '
                                 'was associated with unwanted side effects.',
                      'source_url': 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:36449413%20AND%20SRC:MED&resultType=core&format=json',
                      'author': 'van Dyck CH, Swanson CJ, Aisen P, et al. (New England Journal of '
                                'Medicine)'},
                     {'title': 'Donanemab slowed decline, with brain swelling or fluid in 24.0% of '
                               'treated participants',
                      'note_type': 'Paper',
                      'content': 'In the TRAILBLAZER-ALZ 2 randomized trial, 1,736 participants '
                                 "with early Alzheimer's disease who already had symptoms received "
                                 'donanemab or placebo. Tau is a protein that forms tangles in the '
                                 "brains of people with Alzheimer's disease. At 76 weeks, the "
                                 'difference in CDR-SB scores between participants taking '
                                 'donanemab and those taking placebo was -0.67 among participants '
                                 'with low or medium tau levels. Across all participants, the '
                                 'difference was -0.7. Brain scans showed swelling or fluid '
                                 'buildup linked to amyloid in 24.0% of the donanemab group and '
                                 '2.1% of the placebo group. Three deaths in the donanemab group '
                                 'and 1 in the placebo group were considered treatment related.',
                      'source_url': 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:37459141%20AND%20SRC:MED&resultType=core&format=json',
                      'author': 'Sims JR, Zimmer JA, Evans CD, et al. (JAMA)'},
                     {'title': 'European Union first refused both drugs, then allowed them only '
                               'for some patients',
                      'note_type': 'Existing Work',
                      'content': 'The European Medicines Agency reviews medicines for use across '
                                 'the European Union. ApoE4 is an inherited form of a gene. The '
                                 'agency initially refused lecanemab on 25 July 2024 and, after '
                                 're-examination, recommended on 14 November 2024 that it be '
                                 "authorised for adults with early Alzheimer's disease who have "
                                 'only 1 or no copy of the ApoE4 gene. The drug received '
                                 'permission to be sold in the European Union on 15 April 2025. '
                                 'Donanemab was initially refused on 27 March 2025, recommended '
                                 'after re-examination on 24 July 2025 for people with one or no '
                                 'copy of ApoE4, and authorised on 24 September 2025. People with '
                                 'two copies of ApoE4 have a higher risk of brain swelling or '
                                 'bleeding from these drugs.',
                      'source_url': 'https://www.ema.europa.eu/en/documents/medicine-qa/questions-answers-approval-marketing-authorisation-leqembi-lecanemab_en.pdf',
                      'author': 'European Medicines Agency'},
                     {'title': 'Benefits of both drugs too small to justify their cost to '
                               "England's health service",
                      'note_type': 'Existing Work',
                      'content': "In final draft guidance published on 19 June 2025, England's "
                                 'National Institute for Health and Care Excellence (NICE) said '
                                 'the benefits of donanemab and lecanemab remain too small to '
                                 'justify the additional cost to the public health service. '
                                 "England's public health service is called the National Health "
                                 'Service (NHS). NICE said the treatments have been shown to delay '
                                 "progression from mild to moderate Alzheimer's by 4-6 months. "
                                 'NICE paused its review of lecanemab on 29 July 2026 and its '
                                 'review of donanemab on 30 July 2026 because the companies and '
                                 'NHS England had started commercial discussions.',
                      'source_url': 'https://www.nice.org.uk/news/articles/the-benefits-of-alzheimers-treatments-donanemab-and-lecanemab-remain-too-small-to-justify-the-additional-costs-says-nice-in-final-draft-guidance',
                      'author': 'National Institute for Health and Care Excellence'},
                     {'title': 'Lancet Commission links 14 changeable risk factors to nearly half '
                               'of dementia risk',
                      'note_type': 'Paper',
                      'content': 'The prevention findings here cover all forms of dementia, not '
                                 "Alzheimer's disease alone. The 2024 report of the Lancet "
                                 'Commission added vision impairment and high cholesterol to the '
                                 '12 risk factors identified in its 2020 report. It says the 14 '
                                 'risk factors account for nearly half of the risk for dementia, '
                                 'and that changing them may prevent or delay dementia. The '
                                 'Commission notes that some of these risk factors may only partly '
                                 'cause dementia.',
                      'source_url': 'https://doi.org/10.1016/s0140-6736%2824%2901296-0',
                      'author': 'Livingston G, Huntley J, Liu KY, et al. (The Lancet)'},
                     {'title': "Computer analysis predicted Alzheimer's signs using previously "
                               'collected brain scans',
                      'note_type': 'Paper',
                      'content': 'In a 2023 retrospective study, researchers used previously '
                                 "collected data from the Alzheimer's Disease Neuroimaging "
                                 'Initiative. MRI is a type of scan that takes detailed pictures '
                                 'of the brain. PET is a different type of scan that can show '
                                 "signs of Alzheimer's disease in the brain. The researchers "
                                 'trained a computer model using MRI scans and other available '
                                 'diagnostic information. The model used deep learning, a form of '
                                 'artificial intelligence that learns patterns from large amounts '
                                 'of data. It predicted whether PET scans showed signs of amyloid, '
                                 'tau, and brain cell loss. AUC measures how well a model '
                                 'separates two groups, where 1 is perfect and 0.5 is chance. In a '
                                 "separate set of data saved for testing, the model's AUC was 0.79 "
                                 'for amyloid, 0.73 for tau, and 0.86 for brain cell loss. The '
                                 'study did not test the model in routine care.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC10623183/',
                      'author': 'Lew CO, Zhou L, Mazurowski MA, Doraiswamy PM, Petrella JR, '
                                "Alzheimer's Disease Neuroimaging Initiative (Radiology)"},
                     {'title': "New Alzheimer's drugs slow decline only slightly; cost, infusions "
                               'and scans limit access.',
                      'note_type': 'Bottleneck',
                      'content': 'Both drugs are given as infusions, through a drip into a vein. '
                                 'Both are antibodies, proteins that attach to amyloid. The 2024 '
                                 'Lancet Commission report says these drugs slow the worsening of '
                                 'the disease only a little after 18 months of treatment (by '
                                 '27-35%). It says they are expensive, burdensome to use, and '
                                 'require close monitoring and follow-up. It also says they can '
                                 'have significant and sometimes serious side effects. The report '
                                 'lists infusions every month or every two weeks and frequent MRI '
                                 'scans for safety checks. It notes that many healthcare systems '
                                 'lack the equipment and services needed to provide these '
                                 'treatments. It says lecanemab has a stated price of $26,500 per '
                                 'patient per year, not including the costs of tests to see who '
                                 'qualifies, giving the drug, and monitoring.',
                      'source_url': 'https://doi.org/10.1016/s0140-6736%2824%2901296-0',
                      'author': 'Human Progress Lab'}],
  'media': [{'media_type': 'image',
             'url': 'https://upload.wikimedia.org/wikipedia/commons/c/c9/Histopathology_of_amyloid_plaque_in_Alzheimer%27s_disease.jpg',
             'caption': 'This microscope image shows brain tissue dyed pink and purple from a '
                        "person with Alzheimer's disease. Amyloid plaques are clumps of a protein "
                        "that builds up in the brains of people with Alzheimer's disease. The "
                        'rounded area near the center is an amyloid plaque in the hippocampus, a '
                        'part of the brain involved in memory. Darker spots are scattered around '
                        'it. Image: Mikael Häggström, M.D., CC0, via Wikimedia Commons.',
             'source_url': 'https://commons.wikimedia.org/wiki/File:Histopathology_of_amyloid_plaque_in_Alzheimer%27s_disease.jpg',
             'license': 'CC0',
             'credit': 'Mikael Häggström, M.D.',
             'license_url': 'https://creativecommons.org/publicdomain/zero/1.0/'}],
  'open_questions': [{'id': 'b007-alzheimers-oq1',
                      'question': 'How well does lecanemab work, and how safe is it, when tested '
                                  "over longer periods in people with early Alzheimer's disease?",
                      'source_urls': ['https://doi.org/10.1056/nejmoa2212948']},
                     {'id': 'b007-alzheimers-oq2',
                      'question': 'What are the longer-term effects and safety of lecanemab and '
                                  'donanemab?',
                      'source_urls': ['https://doi.org/10.1016/s0140-6736%2824%2901296-0']}]}]
NEW_PROBLEM_SLUGS = tuple(p["slug"] for p in NEW_PROBLEMS)

R2_PREVIOUS = [{'slug': 'screening-for-dementia-early-and-cheaply',
  'description': 'In 2021, 57 million people were living with dementia worldwide, and over 60% of '
                 "them lived in low- and middle-income countries. In 2021, Alzheimer's Disease "
                 'International estimated that 75% of people with dementia worldwide had not been '
                 'diagnosed. Standard diagnosis can require expensive scans, while blood tests '
                 'cleared in the US can help assess people who already have symptoms.',
  'research_notes': [{'title': "Blood test matched Alzheimer's-related brain changes more "
                               "accurately than doctors' usual assessment in Swedish clinics",
                      'content': 'A 2024 study examined 1,213 patients in Sweden who were being '
                                 'evaluated for problems with memory or thinking. In the primary '
                                 'care group, primary care physicians had a diagnostic accuracy of '
                                 "61% for identifying Alzheimer's disease during a doctor's "
                                 'assessment, compared with 91% using a blood test score. Dementia '
                                 'specialists had a diagnostic accuracy of 73%, compared with 91% '
                                 'using the blood test score. Half of the patients assessed in '
                                 "primary care and specialist care had Alzheimer's-related brain "
                                 'changes. The authors say future studies should evaluate how the '
                                 'use of these blood tests influences patient care.',
                      'source_url': 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:39068545%20AND%20SRC:MED&resultType=core&format=json',
                      'author': 'Palmqvist S, Tideman P, Mattsson-Carlgren N, et al. (JAMA)'},
                     {'title': "FDA cleared two Alzheimer's blood tests for people aged 55 and "
                               'older with symptoms (2025 and 2026)',
                      'content': 'Amyloid plaques are clumps of a protein that builds up in the '
                                 "brains of people with Alzheimer's disease. On 16 May 2025, the "
                                 'FDA cleared the Fujirebio Lumipulse blood test for early '
                                 "detection of amyloid plaques associated with Alzheimer's disease "
                                 'in adults aged 55 years and older who showed signs and symptoms '
                                 'of the disease, in specialized care settings. On 24 August 2026, '
                                 'Roche announced FDA clearance of its Elecsys pTau217 blood test '
                                 'for clinicians across primary and specialty care, for people 55 '
                                 'years and older with signs, symptoms or complaints of worsening '
                                 'memory or thinking. Roche says the test is not intended to be '
                                 'used on its own. Neither clearance covers screening people '
                                 'without symptoms.',
                      'source_url': 'https://www.fda.gov/news-events/press-announcements/fda-clears-first-blood-test-used-diagnosing-alzheimers-disease',
                      'author': 'U.S. Food and Drug Administration; Roche'},
                     {'title': 'Adding a questionnaire and a computer analysis of health records '
                               'modestly raised recorded dementia diagnoses in Indianapolis '
                               'clinics',
                      'content': 'A randomized clinical trial ran from July 2022 to July 2024 in '
                                 'nine federally qualified primary health care clinics in '
                                 'Indianapolis, Indiana, with 5,325 patients. In this randomized '
                                 'clinical trial, chance determined which clinics used the new '
                                 'tools. Compared with usual care clinics, where 12.4% of patients '
                                 'received a new dementia diagnosis within 12 months, the odds of '
                                 'a new diagnosis were higher in clinics using the Quick Dementia '
                                 'Rating System questionnaire plus a machine learning tool that '
                                 'uses health records (15.4%). Clinics using the machine learning '
                                 'tool alone did not show higher odds (10.3%). The machine '
                                 'learning tool is a computer program that learns to find patterns '
                                 'in data. The trial was in one US city and measured recorded '
                                 'diagnoses.',
                      'source_url': 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:41212562%20AND%20SRC:MED&resultType=core&format=json',
                      'author': 'Boustani MA, et al. (JAMA Network Open)'},
                     {'title': 'US Preventive Services Task Force found evidence insufficient on '
                               'screening older adults without symptoms (2020)',
                      'content': 'In its 2020 recommendation on adults aged 65 and older, the US '
                                 'Preventive Services Task Force said the evidence is insufficient '
                                 'to assess the balance of benefits and harms of screening older '
                                 'adults for problems with memory or thinking. Its page says the '
                                 'recommendation is being updated.',
                      'source_url': 'https://www.uspreventiveservicestaskforce.org/uspstf/recommendation/cognitive-impairment-in-older-adults-screening',
                      'author': 'US Preventive Services Task Force'},
                     {'title': 'Standard dementia tests often need expensive scans, spinal taps, '
                               'or specialists, and these are in short supply worldwide.',
                      'content': "PET is a type of scan that can show signs of Alzheimer's disease "
                                 'in the brain. MRI is a different type of scan that takes '
                                 "detailed pictures of the brain. Alzheimer's Disease "
                                 'International said in 2021 that current dementia diagnostic '
                                 'methods are notoriously complex, involving expensive PET or MRI '
                                 'scans, or spinal fluid tests. It said the resources for these '
                                 'diagnostic methods, and the specialist healthcare professionals '
                                 'trained to provide these services, are in limited supply around '
                                 'the world. The same 2021 report estimated that 75% of people '
                                 'with dementia worldwide were not diagnosed, and as many as 90% '
                                 'in lower-to-middle-income countries. These figures are from '
                                 '2021.',
                      'source_url': 'https://www.alzint.org/news-events/news/over-41-million-cases-of-dementia-go-undiagnosed-across-the-globe-world-alzheimer-report-reveals/',
                      'author': 'Human Progress Lab'}],
  'media': [{'url': 'https://upload.wikimedia.org/wikipedia/commons/e/e8/Superior-pattern-processing-is-the-essence-of-the-evolved-human-brain-fnins-08-00265-g0004.jpg',
             'caption': 'Three hand-drawn clocks from a test used to check for dementia. The left '
                        'clock shows a normal result. The middle clock shows MCI, which refers to '
                        'mild problems with memory or thinking. The middle and right clocks are '
                        "labelled AD, short for Alzheimer's disease. The first two clocks have "
                        'clock hands, while the right clock shows late-stage disease with '
                        'scattered numbers and no clear hands. Image: Mattson M, Frontiers in '
                        'Neuroscience, 2014, CC BY 3.0, via Wikimedia Commons.'}],
  'open_questions': ['Why do most people with dementia still go undiagnosed, especially where '
                     'scans and specialists are scarce?',
                     'Which dementia screening or blood-test programs are missing from our map?']},
 {'slug': 'slowing-or-preventing-alzheimers-disease-and-widening-access-to-new-treatments',
  'description': 'The World Health Organization says 57 million people had dementia worldwide in '
                 "2021; Alzheimer's disease, its most common form, may contribute to 60–70% of "
                 'cases. In 18-month trials, lecanemab and donanemab slowed decline modestly in '
                 "early Alzheimer's disease but can cause brain swelling or bleeding. The Lancet "
                 'Commission says these drugs are expensive and need close monitoring, which many '
                 'healthcare systems are not equipped to provide.',
  'research_notes': [{'title': 'Lecanemab slowed decline modestly over 18 months in a phase 3 '
                               "trial of 1,795 people with early Alzheimer's disease",
                      'content': 'A phase 3 trial tests a drug in a large group of people to see '
                                 'how well it works and how safe it is. CLARITY AD is the name of '
                                 "a randomized trial, and AD stands for Alzheimer's disease. In "
                                 "this trial, 1,795 participants with early Alzheimer's disease "
                                 'were assigned to lecanemab or placebo. The placebo group '
                                 'received a comparison treatment without the active drug. The '
                                 'trial used a scale called CDR-SB to measure how severe '
                                 "participants' Alzheimer's disease was, with higher scores "
                                 'showing greater impairment. The average change on this scale at '
                                 '18 months was 1.21 with lecanemab and 1.66 with placebo, a '
                                 'difference of -0.45. Brain scans showed swelling linked to '
                                 'amyloid in 12.6% of participants on lecanemab. The authors '
                                 'concluded that lecanemab resulted in moderately less decline in '
                                 'thinking and in everyday abilities than placebo at 18 months but '
                                 'was associated with unwanted side effects.',
                      'source_url': 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:36449413%20AND%20SRC:MED&resultType=core&format=json',
                      'author': 'van Dyck CH, Swanson CJ, Aisen P, et al. (New England Journal of '
                                'Medicine)'},
                     {'title': "Donanemab slowed the worsening of Alzheimer's disease in a phase 3 "
                               'trial, with brain swelling or fluid on scans in 24.0% of treated '
                               'participants',
                      'content': 'In the TRAILBLAZER-ALZ 2 randomized trial, 1,736 participants '
                                 "with early Alzheimer's disease who already had symptoms received "
                                 'donanemab or placebo. Tau is a protein that forms tangles in the '
                                 "brains of people with Alzheimer's disease. On the CDR-SB scale, "
                                 'the difference at 76 weeks was -0.67 in participants with low or '
                                 'medium tau levels and -0.7 in the combined group. Brain scans '
                                 'showed swelling or fluid buildup linked to amyloid in 24.0% of '
                                 'the donanemab group and 2.1% of the placebo group. Three deaths '
                                 'in the donanemab group and 1 in the placebo group were '
                                 'considered treatment related.',
                      'source_url': 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:37459141%20AND%20SRC:MED&resultType=core&format=json',
                      'author': 'Sims JR, Zimmer JA, Evans CD, et al. (JAMA)'},
                     {'title': 'European Union regulators first refused both drugs, then '
                               'authorised them for people with one or no copy of the ApoE4 gene',
                      'content': 'The European Medicines Agency reviews medicines for use across '
                                 'the European Union. It initially refused lecanemab on 25 July '
                                 '2024 and, after re-examination, recommended on 14 November 2024 '
                                 "that it be authorised for adults with early Alzheimer's disease "
                                 'who have only 1 or no copy of the ApoE4 gene. The drug received '
                                 'permission to be sold in the European Union on 15 April 2025. '
                                 'Donanemab was initially refused on 27 March 2025, recommended '
                                 'after re-examination on 24 July 2025 for people with one or no '
                                 'copy of ApoE4, and authorised on 24 September 2025. People with '
                                 'two copies of ApoE4 have a higher risk of these scan '
                                 'abnormalities.',
                      'source_url': 'https://www.ema.europa.eu/en/documents/medicine-qa/questions-answers-approval-marketing-authorisation-leqembi-lecanemab_en.pdf',
                      'author': 'European Medicines Agency'},
                     {'title': "England's National Institute for Health and Care Excellence (NICE) "
                               'said lecanemab and donanemab benefits were too small to justify '
                               'their cost to public healthcare; both reviews paused in July 2026',
                      'content': 'In final draft guidance published on 19 June 2025, NICE said the '
                                 'benefits of donanemab and lecanemab remain too small to justify '
                                 "the additional cost to the public health service. England's "
                                 'public health service is called the National Health Service '
                                 '(NHS). NICE said the treatments have been shown to delay '
                                 "progression from mild to moderate Alzheimer's by 4-6 months. "
                                 'NICE paused its review of lecanemab on 29 July 2026 and its '
                                 'review of donanemab on 30 July 2026 because the companies and '
                                 'NHS England had started commercial discussions.',
                      'source_url': 'https://www.nice.org.uk/news/articles/the-benefits-of-alzheimers-treatments-donanemab-and-lecanemab-remain-too-small-to-justify-the-additional-costs-says-nice-in-final-draft-guidance',
                      'author': 'National Institute for Health and Care Excellence'},
                     {'title': 'Lancet Commission links 14 changeable risk factors to nearly half '
                               'of dementia risk',
                      'content': 'The prevention findings here cover all forms of dementia, not '
                                 "Alzheimer's disease alone. The 2024 report of the Lancet "
                                 'Commission added vision impairment and high cholesterol to the '
                                 '12 risk factors identified in its 2020 report. It says the 14 '
                                 'risk factors account for nearly half of the risk for dementia, '
                                 'and that changing them may prevent or delay dementia. The '
                                 'Commission notes that some of these risk factors may only partly '
                                 'cause dementia.',
                      'source_url': 'https://doi.org/10.1016/s0140-6736%2824%2901296-0',
                      'author': 'Livingston G, Huntley J, Liu KY, et al. (The Lancet)'},
                     {'title': "Computer analysis of brain scans predicted signs of Alzheimer's "
                               'disease in a retrospective study of research data',
                      'content': 'MRI is a type of scan that takes detailed pictures of the brain. '
                                 'PET is a different type of scan that can show signs of '
                                 "Alzheimer's disease in the brain. In a 2023 retrospective study, "
                                 'researchers trained a computer model to predict, from MRI scans '
                                 'and other available diagnostic information, whether PET scans '
                                 'showed signs of amyloid, tau, and brain cell loss. The model '
                                 'used deep learning, a form of artificial intelligence that '
                                 'learns patterns from large amounts of data. AUC measures how '
                                 'well a model separates two groups, where 1 is perfect and 0.5 is '
                                 "chance. In a separate set of data saved for testing, the model's "
                                 'AUC was 0.79 for amyloid, 0.73 for tau, and 0.86 for brain cell '
                                 "loss. The study used past data from the Alzheimer's Disease "
                                 'Neuroimaging Initiative and did not test the model in routine '
                                 'care.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC10623183/',
                      'author': 'Lew CO, Zhou L, Mazurowski MA, Doraiswamy PM, Petrella JR, '
                                "Alzheimer's Disease Neuroimaging Initiative (Radiology)"},
                     {'title': "New Alzheimer's drugs slow decline only a little, and their cost, "
                               'infusions and scan monitoring limit who can get them.',
                      'content': 'Both drugs are given by infusions into a vein. The 2024 Lancet '
                                 'Commission report says the anti-amyloid antibody treatments have '
                                 'a small effect in reducing deterioration after 18 months of '
                                 'treatment (by 27-35%), but are expensive, burdensome to use, '
                                 'require intensive monitoring and follow-up and can have '
                                 'significant and sometimes serious side effects. These antibodies '
                                 'are proteins that attach to amyloid. The report lists monthly or '
                                 'fortnightly infusions and frequent MRI scans for safety checks, '
                                 'and notes that many healthcare systems lack the equipment and '
                                 'services needed to provide these treatments. It says lecanemab '
                                 'has a stated price of $26,500 per patient per year, not '
                                 'including the costs of tests to see who qualifies, giving the '
                                 'drug, and monitoring.',
                      'source_url': 'https://doi.org/10.1016/s0140-6736%2824%2901296-0',
                      'author': 'Human Progress Lab'}],
  'media': [{'url': 'https://upload.wikimedia.org/wikipedia/commons/c/c9/Histopathology_of_amyloid_plaque_in_Alzheimer%27s_disease.jpg',
             'caption': 'This microscope image shows brain tissue dyed pink and purple from a '
                        "person with Alzheimer's disease. The rounded area near the center is an "
                        'amyloid plaque in the hippocampus, a part of the brain involved in '
                        'memory. Darker spots are scattered around it. Image: Mikael Häggström, '
                        'CC0, via Wikimedia Commons.'}],
  'open_questions': ['What still limits who can receive lecanemab or donanemab after the modest '
                     'trial benefits?',
                     "Which Alzheimer's treatment, monitoring, or prevention programs are missing "
                     'from our map?']}]


R3_PREVIOUS = [{'slug': 'screening-for-dementia-early-and-cheaply',
  'research_notes': [{'title': "Blood test found Alzheimer's-related changes more accurately than "
                               'doctors in Sweden',
                      'content': 'A 2024 study examined 1,213 patients in Sweden who were being '
                                 'evaluated for problems with memory or thinking. Primary care is '
                                 'the everyday care people get from their usual doctor or clinic. '
                                 'Diagnostic accuracy is the percentage of cases in which '
                                 "Alzheimer's disease was correctly identified or ruled out. Among "
                                 "patients in primary care, doctors' assessments had a diagnostic "
                                 "accuracy of 61% for identifying Alzheimer's disease, compared "
                                 'with 91% using a blood test score. Dementia specialists had a '
                                 'diagnostic accuracy of 73%, compared with 91% using the blood '
                                 'test score. Half of the patients assessed in primary care and '
                                 "specialist care had Alzheimer's-related brain changes. The "
                                 'authors say future studies should evaluate how the use of these '
                                 'blood tests influences patient care.',
                      'source_url': 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:39068545%20AND%20SRC:MED&resultType=core&format=json',
                      'author': 'Palmqvist S, Tideman P, Mattsson-Carlgren N, et al. (JAMA)'},
                     {'title': "US regulator cleared two Alzheimer's blood tests for people 55 and "
                               'older with symptoms',
                      'content': 'Amyloid plaques are clumps of a protein that builds up in the '
                                 "brains of people with Alzheimer's disease. On 16 May 2025, the "
                                 'US Food and Drug Administration (FDA) cleared the Fujirebio '
                                 'Lumipulse blood test for early detection of amyloid plaques '
                                 "associated with Alzheimer's disease in adults aged 55 years and "
                                 'older who showed signs and symptoms of the disease, in '
                                 'specialized care settings. Elecsys pTau217 is a blood test that '
                                 "measures a form of the tau protein linked to Alzheimer's "
                                 'disease. On 24 August 2026, Roche announced FDA clearance of its '
                                 'Elecsys pTau217 blood test for use in primary care and '
                                 'specialist care, for people 55 years and older with signs, '
                                 'symptoms or complaints of worsening memory or thinking. Roche '
                                 'says the test is not intended to be used on its own. Neither '
                                 'clearance covers screening people without symptoms.',
                      'source_url': 'https://www.fda.gov/news-events/press-announcements/fda-clears-first-blood-test-used-diagnosing-alzheimers-disease',
                      'author': 'U.S. Food and Drug Administration; Roche'},
                     {'title': 'Questionnaire and computer checks modestly raised dementia '
                               'diagnoses in Indianapolis',
                      'content': 'In this randomized clinical trial, chance determined which '
                                 'clinics used the new tools. Federally qualified primary health '
                                 'care clinics are US clinics that receive federal funding and '
                                 'serve people who have limited access to health care. The trial '
                                 'ran from July 2022 to July 2024 in nine of these clinics in '
                                 'Indianapolis, Indiana, with 5,325 patients. A machine learning '
                                 'tool is a computer program that learns to find patterns in data. '
                                 'Within 12 months, 12.4% of patients in clinics giving usual care '
                                 'received a new dementia diagnosis. Compared with usual care, a '
                                 'new dementia diagnosis was more likely in clinics using the '
                                 'Quick Dementia Rating System questionnaire together with a '
                                 'machine learning tool that uses health records (15.4%). Clinics '
                                 'using the machine learning tool alone did not show a higher '
                                 'chance of a new diagnosis than clinics giving usual care '
                                 '(10.3%). The trial was in one US city and measured recorded '
                                 'diagnoses.',
                      'source_url': 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:41212562%20AND%20SRC:MED&resultType=core&format=json',
                      'author': 'Boustani MA, et al. (JAMA Network Open)'},
                     {'title': '2020: US panel found insufficient evidence on screening older '
                               'adults without symptoms',
                      'content': 'In its 2020 recommendation on adults aged 65 and older, the US '
                                 'Preventive Services Task Force said the evidence is insufficient '
                                 'to assess the balance of benefits and harms of screening older '
                                 'adults for problems with memory or thinking. Its page says the '
                                 'recommendation is being updated.',
                      'source_url': 'https://www.uspreventiveservicestaskforce.org/uspstf/recommendation/cognitive-impairment-in-older-adults-screening',
                      'author': 'US Preventive Services Task Force'},
                     {'title': 'Costly scans, fluid from the spine and specialists for dementia '
                               'are scarce worldwide.',
                      'content': 'Spinal fluid tests examine fluid collected from the spine. PET '
                                 "is a type of scan that can show signs of Alzheimer's disease in "
                                 'the brain. MRI is a different type of scan that takes detailed '
                                 "pictures of the brain. Alzheimer's Disease International said in "
                                 '2021 that current dementia diagnostic methods are notoriously '
                                 'complex, involving expensive PET or MRI scans, or spinal fluid '
                                 'tests. It said the resources for these diagnostic methods, and '
                                 'the specialist healthcare professionals trained to provide these '
                                 'services, are in limited supply around the world. The same 2021 '
                                 'report estimated that 75% of people with dementia worldwide were '
                                 'not diagnosed, and as many as 90% in lower-to-middle-income '
                                 'countries. These figures are from 2021.',
                      'source_url': 'https://www.alzint.org/news-events/news/over-41-million-cases-of-dementia-go-undiagnosed-across-the-globe-world-alzheimer-report-reveals/',
                      'author': 'Human Progress Lab'}]},
 {'slug': 'slowing-or-preventing-alzheimers-disease-and-widening-access-to-new-treatments',
  'research_notes': [{'title': "Lecanemab slowed early Alzheimer's decline modestly over 18 months "
                               'in 1,795 people',
                      'content': 'A phase 3 trial tests a drug in a large group of people to see '
                                 'how well it works and how safe it is. In a randomized trial, '
                                 'chance decides which treatment each participant receives. AD is '
                                 "short for Alzheimer's disease. The trial was called CLARITY AD. "
                                 'A placebo is a comparison treatment without the active drug. In '
                                 "this trial, 1,795 participants with early Alzheimer's disease "
                                 'were assigned to lecanemab or placebo. CDR-SB, short for '
                                 'Clinical Dementia Rating-Sum of Boxes, is a scale that measures '
                                 "how severe Alzheimer's disease is, from 0 to 18. Higher scores "
                                 'show more severe problems. The average change on this scale at '
                                 '18 months was 1.21 with lecanemab and 1.66 with placebo, a '
                                 'difference of -0.45. The difference of -0.45 shows that people '
                                 'taking lecanemab worsened, on average, by 0.45 points less than '
                                 'people taking placebo. Brain scans showed swelling linked to '
                                 'amyloid in 12.6% of participants on lecanemab. The authors '
                                 'concluded that lecanemab resulted in moderately less decline in '
                                 'thinking and in everyday abilities than placebo at 18 months but '
                                 'was associated with unwanted side effects.',
                      'source_url': 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:36449413%20AND%20SRC:MED&resultType=core&format=json',
                      'author': 'van Dyck CH, Swanson CJ, Aisen P, et al. (New England Journal of '
                                'Medicine)'},
                     {'title': 'Donanemab slowed decline, with brain swelling or fluid in 24.0% of '
                               'treated participants',
                      'content': 'In the TRAILBLAZER-ALZ 2 randomized trial, 1,736 participants '
                                 "with early Alzheimer's disease who already had symptoms received "
                                 'donanemab or placebo. Tau is a protein that forms tangles in the '
                                 "brains of people with Alzheimer's disease. At 76 weeks, the "
                                 'difference in CDR-SB scores between participants taking '
                                 'donanemab and those taking placebo was -0.67 among participants '
                                 'with low or medium tau levels. Across all participants, the '
                                 'difference was -0.7. Brain scans showed swelling or fluid '
                                 'buildup linked to amyloid in 24.0% of the donanemab group and '
                                 '2.1% of the placebo group. Three deaths in the donanemab group '
                                 'and 1 in the placebo group were considered treatment related.',
                      'source_url': 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:37459141%20AND%20SRC:MED&resultType=core&format=json',
                      'author': 'Sims JR, Zimmer JA, Evans CD, et al. (JAMA)'},
                     {'title': 'European Union first refused both drugs, then allowed them only '
                               'for some patients',
                      'content': 'The European Medicines Agency reviews medicines for use across '
                                 'the European Union. ApoE4 is an inherited form of a gene. The '
                                 'agency initially refused lecanemab on 25 July 2024 and, after '
                                 're-examination, recommended on 14 November 2024 that it be '
                                 "authorised for adults with early Alzheimer's disease who have "
                                 'only 1 or no copy of the ApoE4 gene. The drug received '
                                 'permission to be sold in the European Union on 15 April 2025. '
                                 'Donanemab was initially refused on 27 March 2025, recommended '
                                 'after re-examination on 24 July 2025 for people with one or no '
                                 'copy of ApoE4, and authorised on 24 September 2025. People with '
                                 'two copies of ApoE4 have a higher risk of brain swelling or '
                                 'bleeding from these drugs.',
                      'source_url': 'https://www.ema.europa.eu/en/documents/medicine-qa/questions-answers-approval-marketing-authorisation-leqembi-lecanemab_en.pdf',
                      'author': 'European Medicines Agency'},
                     {'title': 'Benefits of both drugs too small to justify their cost to '
                               "England's health service",
                      'content': "In final draft guidance published on 19 June 2025, England's "
                                 'National Institute for Health and Care Excellence (NICE) said '
                                 'the benefits of donanemab and lecanemab remain too small to '
                                 'justify the additional cost to the public health service. '
                                 "England's public health service is called the National Health "
                                 'Service (NHS). NICE said the treatments have been shown to delay '
                                 "progression from mild to moderate Alzheimer's by 4-6 months. "
                                 'NICE paused its review of lecanemab on 29 July 2026 and its '
                                 'review of donanemab on 30 July 2026 because the companies and '
                                 'NHS England had started commercial discussions.',
                      'source_url': 'https://www.nice.org.uk/news/articles/the-benefits-of-alzheimers-treatments-donanemab-and-lecanemab-remain-too-small-to-justify-the-additional-costs-says-nice-in-final-draft-guidance',
                      'author': 'National Institute for Health and Care Excellence'},
                     {'title': 'Lancet Commission links 14 changeable risk factors to nearly half '
                               'of dementia risk',
                      'content': 'The prevention findings here cover all forms of dementia, not '
                                 "Alzheimer's disease alone. The 2024 report of the Lancet "
                                 'Commission added vision impairment and high cholesterol to the '
                                 '12 risk factors identified in its 2020 report. It says the 14 '
                                 'risk factors account for nearly half of the risk for dementia, '
                                 'and that changing them may prevent or delay dementia. The '
                                 'Commission notes that some of these risk factors may only partly '
                                 'cause dementia.',
                      'source_url': 'https://doi.org/10.1016/s0140-6736%2824%2901296-0',
                      'author': 'Livingston G, Huntley J, Liu KY, et al. (The Lancet)'},
                     {'title': "Computer analysis predicted Alzheimer's signs using previously "
                               'collected brain scans',
                      'content': 'In a 2023 retrospective study, researchers used previously '
                                 "collected data from the Alzheimer's Disease Neuroimaging "
                                 'Initiative. MRI is a type of scan that takes detailed pictures '
                                 'of the brain. PET is a different type of scan that can show '
                                 "signs of Alzheimer's disease in the brain. The researchers "
                                 'trained a computer model using MRI scans and other available '
                                 'diagnostic information. The model used deep learning, a form of '
                                 'artificial intelligence that learns patterns from large amounts '
                                 'of data. It predicted whether PET scans showed signs of amyloid, '
                                 'tau, and brain cell loss. AUC measures how well a model '
                                 'separates two groups, where 1 is perfect and 0.5 is chance. In a '
                                 "separate set of data saved for testing, the model's AUC was 0.79 "
                                 'for amyloid, 0.73 for tau, and 0.86 for brain cell loss. The '
                                 'study did not test the model in routine care.',
                      'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC10623183/',
                      'author': 'Lew CO, Zhou L, Mazurowski MA, Doraiswamy PM, Petrella JR, '
                                "Alzheimer's Disease Neuroimaging Initiative (Radiology)"},
                     {'title': "New Alzheimer's drugs slow decline little; cost, drips into a vein "
                               'and scans limit access.',
                      'content': 'Both drugs are given as infusions, through a drip into a vein. '
                                 'Both are antibodies, proteins that attach to amyloid. The 2024 '
                                 'Lancet Commission report says these drugs slow the worsening of '
                                 'the disease only a little after 18 months of treatment (by '
                                 '27-35%). It says they are expensive, burdensome to use, and '
                                 'require close monitoring and follow-up. It also says they can '
                                 'have significant and sometimes serious side effects. The report '
                                 'lists infusions every month or every two weeks and frequent MRI '
                                 'scans for safety checks. It notes that many healthcare systems '
                                 'lack the equipment and services needed to provide these '
                                 'treatments. It says lecanemab has a stated price of $26,500 per '
                                 'patient per year, not including the costs of tests to see who '
                                 'qualifies, giving the drug, and monitoring.',
                      'source_url': 'https://doi.org/10.1016/s0140-6736%2824%2901296-0',
                      'author': 'Human Progress Lab'}]}]


def catalog_description(problem: dict) -> str:
    """Return the bundle description with no appended existing-work paragraph."""
    return problem.get("description") or ""


def media_credit_for_caption(caption: str) -> dict | None:
    """Return credit metadata for a stored batch-007 caption, if it matches."""
    text = caption or ""
    for problem in NEW_PROBLEMS:
        for item in problem.get("media") or []:
            if item.get("caption") == text:
                return item
    return None
