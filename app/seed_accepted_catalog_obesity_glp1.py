"""Accepted catalog draft: obesity / GLP-1 access problem page.

These payloads are applied by ``db.seed_accepted_catalog_obesity_glp1``
(markers ``seed_accepted_catalog_obesity_glp1_v1`` and
``seed_accepted_catalog_obesity_glp1_v2``). The problem is matched by
slug. Bundle wording is stored unchanged. Status and priority are stored in
the catalog Title Case used by earlier accepted seeds.

The stored description is the bundle ``description`` plus the bundle
``existing_work`` paragraph, so the problem page can show both the why-it-matters
overview and the Existing work section. Grants from the bundle are not seeded.
Open questions come from the bundle ``open_questions`` list.
"""
from __future__ import annotations

ACCEPTED_CATALOG_OBESITY_GLP1_KEY = "seed_accepted_catalog_obesity_glp1_v1"
ACCEPTED_CATALOG_OBESITY_GLP1_V2_KEY = "seed_accepted_catalog_obesity_glp1_v2"

IMAGE_URL = (
    "https://upload.wikimedia.org/wikipedia/commons/thumb/f/f5/"
    "Ozempic%C2%AE_3ml.jpg/960px-Ozempic%C2%AE_3ml.jpg"
)
IMAGE_ALT = "A blue pre-filled semaglutide injection pen lying on a grey surface."
IMAGE_CREDIT = "Photo: HualinXMN, CC BY-SA 4.0, via Wikimedia Commons"
IMAGE_CAPTION = f"{IMAGE_ALT} {IMAGE_CREDIT}"
PROBLEM_STAMP = "2027-01-02T12:00:00Z"

NEW_PROBLEMS = [{'title': 'Making GLP-1 treatment available to more people with obesity worldwide',
 'slug': 'treating-obesity-and-widening-access-to-glp-1-medicines',
 'description': 'GLP-1 medicines, such as semaglutide (sold as Ozempic and Wegovy), '
                'mimic a natural hormone that helps regulate blood sugar and appetite, '
                'and can help adults lose weight. In 2024, 1 in 7 people (1.1 billion) '
                'in the world were living with obesity, according to the World Health '
                'Organization (WHO). In adults, obesity means having a body mass index '
                "(BMI) of 30 or higher; BMI is a measure calculated from a person's "
                'weight and height. GLP-1 medicines are not available everywhere, and '
                'they are much less available in low- and middle-income countries. '
                'Much is still unknown about their long-term effects, including what '
                'happens when people stop taking them.',
 'domain': 'Health',
 'status': 'Open',
 'priority': 'High',
 'stage': 'Scaling',
 'progress': 10,
 'progress_estimate_note': 'Editorial estimate (10%): GLP-1 medicines are used to '
                           'treat obesity alongside healthy diets, physical activity '
                           'and support from health professionals, and generic '
                           'versions became available in India and Canada in 2026. In '
                           'December 2025, however, the World Health Organization said '
                           'these medicines are much less available in low- and '
                           'middle-income countries and projected that, even with '
                           'rapid expansion in production, GLP-1 therapies would reach '
                           'fewer than 10% of those who could benefit by 2030.',
 'existing_work': 'GLP-1 medicines were first developed to help people with type 2 '
                  'diabetes manage their blood sugar and are now also used to treat '
                  'obesity. In December 2025, WHO issued its first global guidance on '
                  'GLP-1 therapies for obesity in adults. It said these therapies may '
                  'be used for long-term treatment, alongside healthy diets, physical '
                  'activity and support from health professionals, while noting '
                  'limited data on long-term benefits and safety, as well as their '
                  'current costs. Obesity affects people in all regions of the world, '
                  'and WHO says medicines alone will not solve the problem. Generic '
                  'versions of semaglutide (versions of the same medicine made by '
                  'other manufacturers) launched in India in March 2026 after the '
                  "patent, the original maker's exclusive right to sell it, expired "
                  "there. Health Canada, Canada's health department, approved a "
                  'generic semaglutide for weight loss in June 2026. In the United '
                  'States, the survey organization Gallup reported that 11% of adults '
                  'were taking GLP-1 medicines for weight loss in 2026, up from 3% in '
                  '2024.',
 'research_notes': [{'title': '1.1 billion people worldwide were living with obesity '
                              'in 2024',
                     'note_type': 'Research Note',
                     'content': "The World Health Organization's fact sheet, updated "
                                'on 7 October 2026, says that in 2024, 1 in 7 people '
                                '(1.1 billion) in the world were living with obesity. '
                                'It says worldwide adult obesity has more than doubled '
                                'since 1990, and adolescent obesity has quadrupled. It '
                                'also reports that in 2023, higher-than-optimal BMI '
                                'caused an estimated 3.7 million deaths by increasing '
                                'the number of deaths from diseases such as '
                                'cardiovascular diseases, diabetes and cancers. '
                                'Cardiovascular diseases are diseases of the heart and '
                                'blood vessels.',
                     'source_url': 'https://www.who.int/news-room/fact-sheets/detail/obesity-and-overweight',
                     'author': 'World Health Organization'},
                    {'title': 'GLP-1 medicines are much less available in low- and '
                              'middle-income countries',
                     'note_type': 'Research Note',
                     'content': 'The World Health Organization said in December 2025 '
                                'that GLP-1 medicines are not available everywhere. '
                                'Availability depends on how much can be produced, '
                                'whether a medicine is registered in a country, cost, '
                                'and supply. It is highest in high-income countries '
                                'and much lower in low- and middle-income countries. '
                                'GLP-1 medicines should not replace other ways of '
                                'managing weight: WHO says a healthy diet and regular '
                                'physical activity remain important.',
                     'source_url': 'https://www.who.int/news-room/questions-and-answers/item/obesity-glp-1-therapies',
                     'author': 'World Health Organization'},
                    {'title': 'Obesity rise has plateaued in many high-income '
                              'countries and continues in most others',
                     'note_type': 'Paper',
                     'content': 'The NCD Risk Factor Collaboration, an international '
                                'research group that studies long-term noninfectious '
                                'diseases, combined 4,050 studies that measured the '
                                'height and weight of 232 million people to examine '
                                'obesity trends worldwide from 1980 to 2024. In '
                                'adults, the rise in obesity slowed in wealthier '
                                'Western countries, and in some of them the share of '
                                'people with obesity leveled off or possibly declined '
                                'slightly. In most low- and middle-income countries, '
                                'obesity has continued to rise at the same pace or '
                                'faster, and the share of people with obesity there '
                                'has surpassed that of high-income countries. The data '
                                'end in 2024.',
                     'source_url': 'https://www.nature.com/articles/s41586-026-10383-0',
                     'doi': '10.1038/s41586-026-10383-0',
                     'author': 'NCD Risk Factor Collaboration (Nature, 13 May 2026)'},
                    {'title': 'WHO said GLP-1 medicines may be used for long-term '
                              'treatment of obesity in adults, with some reservations',
                     'note_type': 'Existing Work',
                     'content': 'On 1 December 2025, the World Health Organization '
                                'released its first guideline on GLP-1 therapies for '
                                'treating obesity as a long-term disease that can '
                                'return after improvement (a chronic, relapsing '
                                'disease). WHO said GLP-1 therapies may be used by '
                                'adults, excluding pregnant women, for the long-term '
                                'treatment of obesity. It described this '
                                'recommendation as conditional, giving these reasons: '
                                'limited data on long-term benefits and safety and on '
                                'continuing or stopping treatment, as well as current '
                                'costs, health systems that are not ready to provide '
                                'treatment, and possible unfair differences in access. '
                                'WHO also said GLP-1 therapies are projected to reach '
                                'fewer than 10% of those who could benefit by 2030, '
                                'and called for action on manufacturing, affordability '
                                'and preparing health systems.',
                     'source_url': 'https://www.who.int/news/item/01-12-2025-who-issues-global-guideline-on-the-use-of-glp-1-medicines-in-treating-obesity',
                     'author': 'World Health Organization'},
                    {'title': 'GLP-1 use for weight loss reached 11% of US adults in '
                              '2026',
                     'note_type': 'Research Note',
                     'content': 'In a Gallup web survey of 5,065 US adults conducted '
                                'from 28 May to 5 June 2026, 11% of US adults said '
                                'they currently take GLP-1 medications for weight '
                                'loss, up from 3% in 2024. 15% said they had used them '
                                'for weight loss at some point. Among current users, '
                                '18% used a custom-mixed (compounded) version of the '
                                'medicine that the US Food and Drug Administration '
                                'does not review for safety, effectiveness or quality '
                                'before it is sold. These figures are for the United '
                                'States only.',
                     'source_url': 'https://news.gallup.com/poll/712157/glp-usage-reaches-new-high.aspx',
                     'author': 'Gallup'},
                    {'title': 'More than half of US adults who used GLP-1 drugs said '
                              'they were difficult to afford',
                     'note_type': 'Research Note',
                     'content': 'In a poll by KFF, a US health policy research '
                                'organization, conducted from 27 October to 2 November '
                                '2025, 12% of US adults said they were currently '
                                'taking a GLP-1 drug. Even though most GLP-1 users '
                                'said their insurance covered at least some of the '
                                'cost, 56% of users said these drugs were difficult to '
                                'afford, including one in four who said they were very '
                                'difficult to afford. About a quarter (27%) of GLP-1 '
                                'users reported having insurance but paying the whole '
                                'cost themselves. This poll covers GLP-1 use for any '
                                'condition, not only weight loss.',
                     'source_url': 'https://www.kff.org/public-opinion/kff-health-tracking-poll-prescription-drug-costs-views-on-trump-administration-actions-and-glp-1-use/',
                     'author': 'KFF'},
                    {'title': '13 US state Medicaid programs covered GLP-1s for '
                              'obesity in January 2026',
                     'note_type': 'Existing Work',
                     'content': 'Medicaid is the US health insurance program for '
                                'people with low incomes. KFF reported on 16 January '
                                '2026 that US states may choose whether Medicaid '
                                'covers GLP-1 drugs for obesity, while Medicaid must '
                                'cover them for diabetes, heart and blood vessel '
                                'disease, and sleep apnea (a condition in which '
                                'breathing repeatedly stops during sleep). Under the '
                                'part of Medicaid that pays directly for each service, '
                                '13 state Medicaid programs covered GLP-1s for obesity '
                                'as of January 2026, down from 16 in October 2025. KFF '
                                'said some employers and state Medicaid programs are '
                                'limiting coverage because of cost. When these drugs '
                                "are covered, patients typically need the insurer's "
                                'approval first.',
                     'source_url': 'https://www.kff.org/medicaid/medicaid-coverage-of-and-spending-on-glp-1s/',
                     'author': 'KFF'},
                    {'title': 'Severe obesity fell more among low-income adults where '
                              'Medicaid began covering GLP-1s for weight loss',
                     'note_type': 'Paper',
                     'content': 'A short research report published in the medical '
                                'journal Circulation on 2 November 2026 used US survey '
                                'data from 2020 to 2024. The authors conducted a study '
                                'comparing 7 US states that expanded Medicaid coverage '
                                'of GLP-1 drugs for weight loss between 1 January 2023 '
                                'and 1 January 2024 with 23 states that did not (a '
                                'quasi-experimental analysis). They looked at adults '
                                'aged 26 to 64 who were not pregnant and had household '
                                'incomes low enough to qualify for Medicaid, at or '
                                'below 138% of the US federal poverty level. Severe '
                                'obesity (BMI of 40 or more) fell from 10.6% to 8.5% '
                                'in the states that expanded coverage and rose from '
                                '9.7% to 10.1% in the other states. After accounting '
                                'for age and sex, the difference between the two '
                                'groups was 2.5 percentage points. The study found no '
                                'clear difference for overall obesity (BMI of 30 or '
                                'more). The authors wrote that the observed gains may '
                                'be lost as states reverse coverage in response to '
                                'rising costs. Because this is a short research report '
                                'and the study compares existing groups of states, the '
                                'findings show a pattern, not proof that coverage '
                                'caused the change.',
                     'source_url': 'https://www.ahajournals.org/doi/10.1161/circ.154.suppl_1.16686',
                     'doi': '10.1161/circ.154.suppl_1.16686',
                     'author': 'Marinacci, Liu, Wadhera (Circulation abstract 16686)'},
                    {'title': 'Medicaid prescriptions of GLP-1s for obesity fell about '
                              '85% after coverage was withdrawn',
                     'note_type': 'Paper',
                     'content': 'A study comparing US states that withdrew Medicaid '
                                'coverage with states that kept it (a '
                                'quasi-experimental study), published in Cureus on 6 '
                                'November 2026, used Medicaid prescription data for '
                                'all 50 US states and the District of Columbia from '
                                '2021 through early 2026. Five state Medicaid programs '
                                'withdrew coverage of GLP-1 drugs for obesity in late '
                                '2025 and January 2026. Compared with 12 states that '
                                'continued coverage, withdrawal was linked to an 84.7% '
                                'decline in Medicaid prescriptions for GLP-1 drugs '
                                'approved for obesity, per 1,000 people covered by '
                                'Medicaid. The study measured prescriptions, not the '
                                'number of people treated or their weight.',
                     'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC13742067/',
                     'doi': '10.7759/cureus.119224',
                     'author': 'Nyambod FT, Msemakweli JG, Onesphore M (Cureus)'},
                    {'title': 'Generic semaglutide launched in India and was approved '
                              'in Canada in 2026',
                     'note_type': 'Existing Work',
                     'content': 'Indian drugmakers launched generic versions of '
                                'semaglutide injection in March 2026, after the patent '
                                'expired in India. According to one company, its '
                                'generic for long-term weight management in adults '
                                'cost approximately 900 to 2,000 Indian rupees per '
                                'week. On 28 April 2026, Health Canada authorized a '
                                'generic semaglutide injection for type 2 diabetes, '
                                'the first generic semaglutide approved among the G7, '
                                'a group of seven major economies. On 29 June 2026, '
                                'Health Canada authorized a first generic semaglutide '
                                'injection for weight loss, for patients 12 years and '
                                'over. Health Canada said generic drugs are expected '
                                'to bring potential cost savings, but neither '
                                'announcement gave prices.',
                     'source_url': 'https://www.business-standard.com/industry/news/sun-pharma-dr-reddy-s-glenmark-launch-generic-semaglutide-in-india-126032100221_1.html',
                     'author': 'Press Trust of India via Business Standard; Health '
                               'Canada'},
                    {'title': 'US regulator declared the semaglutide shortage resolved '
                              'in February 2025',
                     'note_type': 'Existing Work',
                     'content': 'The US Food and Drug Administration (FDA), which '
                                'approves medicines in the United States, first added '
                                'semaglutide injections to its drug shortage list in '
                                'March 2022 for Wegovy and August 2022 for Ozempic. On '
                                '21 February 2025, the FDA determined that the US '
                                'shortage was resolved. Compounded versions of these '
                                'medicines may be used when an approved medicine '
                                "cannot meet a patient's needs or is unavailable. They "
                                'are not the same as approved generic medicines: the '
                                'FDA does not review compounded drugs for safety, '
                                'effectiveness or quality before they are sold. As of '
                                '31 October 2026, the FDA had received more than 1,150 '
                                'reports of harmful or unwanted medical events linked '
                                'to compounded semaglutide and more than 900 for '
                                'compounded tirzepatide, another medicine used to '
                                'treat obesity. The FDA notes that not all such events '
                                'are reported.',
                     'source_url': 'https://www.fda.gov/drugs/postmarket-drug-safety-information-patients-and-providers/fdas-concerns-unapproved-glp-1-drugs-used-weight-loss',
                     'author': 'U.S. Food and Drug Administration'},
                    {'title': 'People regained about 0.4 kg a month on average after '
                              'stopping weight management medicines',
                     'note_type': 'Paper',
                     'content': 'A review that collected and combined the results of '
                                '37 studies with 9,341 participants (a systematic '
                                'review and meta-analysis) was published in the BMJ on '
                                '7 January 2026. After people stopped weight '
                                'management medications, they regained an average of '
                                '0.4 kg a month. Measures of heart and metabolic '
                                'health were projected to return to their earlier '
                                'levels within 1.4 years after stopping. People '
                                'regained weight faster after stopping these medicines '
                                'than after stopping programs based on diet and '
                                'activity, by 0.3 kg a month. The review covers weight '
                                'management medications in general, not only GLP-1 '
                                'drugs.',
                     'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC12776922/',
                     'doi': '10.1136/bmj-2025-085304',
                     'author': 'West S, Scragg J, Aveyard P, et al. (BMJ)'},
                    {'title': 'Many US adults with overweight or obesity stopped GLP-1 '
                              'drugs within two years',
                     'note_type': 'Paper',
                     'content': 'A study using past US insurance records (a '
                                'retrospective cohort study) looked at adults aged 18 '
                                'to 64 with overweight or obesity (BMI of 25 or more) '
                                'who started liraglutide, semaglutide or tirzepatide, '
                                'three medicines used to treat obesity, between '
                                'January 2019 and June 2025. Among patients without '
                                'type 2 diabetes (113,509 people), 53.1% stopped '
                                'treatment by the end of the first year and 75.0% by '
                                'the end of the second year. Among those with type 2 '
                                'diabetes (62,021 people), 40.9% stopped by the end of '
                                'the first year and 57.2% by the end of the second. Of '
                                'those without type 2 diabetes who stopped, 42.2% '
                                'restarted within one year. The authors said more '
                                'research is needed to learn how much drug supply, '
                                'insurance coverage and health factors explain these '
                                'patterns.',
                     'source_url': 'https://doi.org/10.1016/j.eclinm.2026.104388',
                     'doi': '10.1016/j.eclinm.2026.104388',
                     'author': 'Sontha S, Rampam S, Raquib RV, et al. '
                               '(eClinicalMedicine)'},
                    {'title': 'Weight-loss medicines were linked to lower lean body '
                              'mass in trials where people were assigned by chance '
                              '(randomized controlled trials)',
                     'note_type': 'Paper',
                     'content': 'A review that systematically collected previous '
                                'studies (a systematic review) was published in Cureus '
                                'on 10 October 2026 and examined trials in which '
                                'adults with overweight, obesity or type 2 diabetes '
                                'were assigned by chance to a medicine or to a placebo '
                                'without the active medicine (randomized controlled '
                                'trials). Lean body mass is body weight other than '
                                'fat, including muscle and water. Lean body mass fell '
                                'more with these medicines than with placebo: the '
                                'percentage change was 6.06 percentage points lower '
                                'with semaglutide at a 2.4 mg dose and 8.3 percentage '
                                'points lower with tirzepatide. The authors said lean '
                                'mass measured this way is not the same as muscle mass '
                                'or muscle function, and that these reductions should '
                                'not by themselves be interpreted as evidence of '
                                'harmful muscle loss.',
                     'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC13747210/',
                     'doi': '10.7759/cureus.117738',
                     'author': 'Alhamad et al. (Cureus)'},
                    {'title': 'High cost and limited availability keep GLP-1 medicines '
                              'out of reach for many people worldwide.',
                     'note_type': 'Bottleneck',
                     'content': 'WHO said in December 2025 that GLP-1 medicines are '
                                'not available everywhere. Their availability depends '
                                'on production, approval in each country, cost and '
                                'supply, and is much lower in low- and middle-income '
                                'countries. WHO projected that GLP-1 therapies would '
                                'reach fewer than 10% of those who could benefit by '
                                '2030, and called for urgent action to increase '
                                'production, make the medicines more affordable and '
                                'prepare health systems. In the United States, KFF, a '
                                'health policy research organization, reported in '
                                'January 2026 that, because of their cost, insurance '
                                'coverage of GLP-1s for obesity remained limited '
                                'across Medicaid (US health insurance for people with '
                                'low incomes), plans sold through the Affordable Care '
                                'Act Marketplace (where individuals and families buy '
                                'health insurance), and most large employers. KFF also '
                                'said Medicare, the US government health insurance '
                                'program that mainly covers older adults, is '
                                'prohibited by current law from covering drugs for '
                                'obesity. In a KFF poll from late 2025, 56% of US '
                                'adults who had used GLP-1 drugs said they were '
                                'difficult to afford. Health Canada said generic '
                                'medicines are expected to bring potential cost '
                                'savings for patients in Canada.',
                     'source_url': 'https://www.who.int/news/item/01-12-2025-who-issues-global-guideline-on-the-use-of-glp-1-medicines-in-treating-obesity',
                     'author': 'Human Progress Lab'},
                    {'title': 'Weight often returns after people stop GLP-1 medicines, '
                              'and many people stop within two years.',
                     'note_type': 'Bottleneck',
                     'content': 'A 2026 review in the BMJ that collected and combined '
                                'the results of earlier studies (a systematic review '
                                'and meta-analysis) found that stopping weight '
                                'management medications was followed by rapid weight '
                                'regain, averaging 0.4 kg a month, and that '
                                'improvements in heart and metabolic health reversed. '
                                'A 2026 study using past US insurance records (a '
                                'retrospective cohort study) found that 75.0% of '
                                'adults with overweight or obesity and without type 2 '
                                'diabetes who started GLP-1 medicines had stopped by '
                                'the end of the second year. WHO noted limited data on '
                                'what happens when people continue or stop GLP-1 '
                                'medicines.',
                     'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC12776922/',
                     'doi': '10.1136/bmj-2025-085304',
                     'author': 'Human Progress Lab'},
                    {'title': 'Long-term benefits and safety of GLP-1 medicines for '
                              'obesity are still not well known.',
                     'note_type': 'Bottleneck',
                     'content': 'WHO said in December 2025 that there is limited data '
                                'on the long-term benefits and safety of GLP-1 '
                                'therapies. A 2026 review that collected previous '
                                'trials (a systematic review) in which people were '
                                'assigned by chance to a medicine or a placebo '
                                '(randomized controlled trials) found that people lost '
                                'some lean body mass, or body weight other than fat, '
                                'while taking weight-loss medicines, while noting that '
                                'lean mass is not the same as muscle mass or function.',
                     'source_url': 'https://www.who.int/news/item/01-12-2025-who-issues-global-guideline-on-the-use-of-glp-1-medicines-in-treating-obesity',
                     'author': 'Human Progress Lab'}],
 'source_links': ['https://www.who.int/news-room/fact-sheets/detail/obesity-and-overweight',
                  'https://www.nature.com/articles/s41586-026-10383-0',
                  'https://doi.org/10.1038/s41586-026-10383-0',
                  'https://www.who.int/news/item/01-12-2025-who-issues-global-guideline-on-the-use-of-glp-1-medicines-in-treating-obesity',
                  'https://news.gallup.com/poll/712157/glp-usage-reaches-new-high.aspx',
                  'https://www.kff.org/public-opinion/kff-health-tracking-poll-prescription-drug-costs-views-on-trump-administration-actions-and-glp-1-use/',
                  'https://www.kff.org/medicaid/medicaid-coverage-of-and-spending-on-glp-1s/',
                  'https://www.ahajournals.org/doi/10.1161/circ.154.suppl_1.16686',
                  'https://doi.org/10.1161/circ.154.suppl_1.16686',
                  'https://pmc.ncbi.nlm.nih.gov/articles/PMC13742067/',
                  'https://doi.org/10.7759/cureus.119224',
                  'https://www.business-standard.com/industry/news/sun-pharma-dr-reddy-s-glenmark-launch-generic-semaglutide-in-india-126032100221_1.html',
                  'https://www.canada.ca/en/health-canada/news/2026/04/canada-becomes-the-first-g7-country-to-approve-a-generic-version-of-semaglutide.html',
                  'https://www.canada.ca/en/health-canada/news/2026/06/canada-approves-first-generic-semaglutide-for-weight-loss.html',
                  'https://www.fda.gov/media/185526/download',
                  'https://www.fda.gov/drugs/postmarket-drug-safety-information-patients-and-providers/fdas-concerns-unapproved-glp-1-drugs-used-weight-loss',
                  'https://pmc.ncbi.nlm.nih.gov/articles/PMC12776922/',
                  'https://doi.org/10.1016/j.eclinm.2026.104388',
                  'https://pmc.ncbi.nlm.nih.gov/articles/PMC13747210/',
                  'https://doi.org/10.7759/cureus.117738',
                  'https://doi.org/10.1136/bmj-2025-085304',
                  'https://www.who.int/news-room/questions-and-answers/item/obesity-glp-1-therapies'],
 'image_url': IMAGE_URL,
 'video_url': None,
 'media': [{'media_type': 'image',
            'url': IMAGE_URL,
            'caption': IMAGE_CAPTION,
            'source_url': 'https://commons.wikimedia.org/wiki/File:Ozempic%C2%AE_3ml.jpg',
            'license': 'CC BY-SA 4.0',
            'credit': 'HualinXMN',
            'license_url': 'https://creativecommons.org/licenses/by-sa/4.0/'}],
 'review_status': 'draft',
 'open_questions': [{'id': 'obesity-glp1-oq1',
                     'question': 'For adults with obesity who take semaglutide or '
                                 'tirzepatide, which approaches help most people keep '
                                 'their weight off and stay healthy after stopping the '
                                 'medicine? Cover the evidence and the biggest '
                                 'remaining gaps.',
                     'source_ids': ['who-glp1', 'bmj-regain'],
                     'source_pack': 'obesity-glp1',
                     'source_urls': ['https://www.who.int/news/item/01-12-2025-who-issues-global-guideline-on-the-use-of-glp-1-medicines-in-treating-obesity',
                                     'https://pmc.ncbi.nlm.nih.gov/articles/PMC12776922/']},
                    {'id': 'obesity-glp1-oq2',
                     'question': 'Which approaches, such as joint purchasing by '
                                 'several countries, lower prices for poorer '
                                 'countries, or licensing other manufacturers, have '
                                 'made GLP-1 medicines more affordable in low- and '
                                 'middle-income countries? Name examples and the '
                                 'evidence of their effect.',
                     'source_ids': ['who-glp1', 'bs-india-generics', 'hc-generic-jun'],
                     'source_pack': 'obesity-glp1',
                     'source_urls': ['https://www.who.int/news/item/01-12-2025-who-issues-global-guideline-on-the-use-of-glp-1-medicines-in-treating-obesity',
                                     'https://www.business-standard.com/industry/news/sun-pharma-dr-reddy-s-glenmark-launch-generic-semaglutide-in-india-126032100221_1.html',
                                     'https://www.canada.ca/en/health-canada/news/2026/06/canada-approves-first-generic-semaglutide-for-weight-loss.html']}]}]

NEW_PROBLEM_SLUGS = tuple(p["slug"] for p in NEW_PROBLEMS)


def catalog_description(problem: dict) -> str:
    """Keep the catalog description and append existing work once."""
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
