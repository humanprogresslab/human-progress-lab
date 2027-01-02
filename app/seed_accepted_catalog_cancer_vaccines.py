"""Accepted catalog draft: personalized cancer vaccines problem page.

These payloads are applied by ``db.seed_accepted_catalog_cancer_vaccines``
(marker ``seed_accepted_catalog_cancer_vaccines_v1``). The problem is matched
by slug. Bundle wording is stored unchanged. Status and priority are stored in
the catalog Title Case used by earlier accepted seeds.

The stored description is the bundle ``description`` plus the bundle
``existing_work`` paragraph, so the problem page can show both the why-it-matters
overview and the Existing work section. Grants from the bundle are not seeded.
The Who's investing block is not seeded. Open questions come from the bundle
``open_questions`` list.
"""
from __future__ import annotations

ACCEPTED_CATALOG_CANCER_VACCINES_KEY = "seed_accepted_catalog_cancer_vaccines_v1"

IMAGE_URL = (
    "https://upload.wikimedia.org/wikipedia/commons/thumb/3/38/"
    "Scientist_working_in_laboratory_%281%29.jpg/"
    "960px-Scientist_working_in_laboratory_%281%29.jpg"
)
IMAGE_ALT = (
    "A researcher wearing safety glasses, a white lab coat and gloves "
    "places a sample into a laboratory machine beside a computer."
)
IMAGE_CREDIT = (
    "Photo: Diane A. Reid, National Cancer Institute, public domain, "
    "via Wikimedia Commons"
)
IMAGE_CAPTION = (
    "A researcher prepares samples in a cancer research laboratory in 2005. "
    "This is a general laboratory photo, not a photo of personalized cancer "
    "vaccine production. Photo: Diane A. Reid, National Cancer Institute, "
    "public domain, via Wikimedia Commons."
)
PROBLEM_STAMP = "2027-01-02T12:00:00Z"

NEW_PROBLEMS = [{
 'title': 'Making personalized mRNA cancer vaccines available to more patients worldwide',
 'slug': 'making-personalized-mrna-cancer-vaccines-available-to-more-patients-worldwide',
 'description': "Personalized mRNA cancer vaccines are treatments made for one person who already has cancer, using messenger RNA (mRNA), a molecule that carries instructions for making proteins. They are not designed to prevent cancer from starting. The vaccine tells cells to make neoantigens, small pieces of protein that come from changes in that person's tumor and are not found in their normal cells. The aim is to train the immune system to recognize and attack the cancer. Computer tools help researchers choose which neoantigens to include. In one large late-stage trial testing whether a treatment benefits patients (a Phase 3 trial), 1,137 patients whose melanoma, a type of skin cancer, had been completely removed by surgery received the vaccine intismeran autogene plus the drug pembrolizumab, or pembrolizumab alone. The combination reduced the risk of the cancer returning or death by 42% compared with pembrolizumab alone. Researchers measured this by comparing the risk over time in the two groups (a hazard ratio of 0.58). This result comes from one trial in one type of cancer, and the trial is still checking whether patients live longer. Merck and Moderna said the US Food and Drug Administration (FDA), the US agency that reviews medicines, is reviewing intismeran, with a target decision date of 28 June 2027. Cancer caused nearly 10 million deaths worldwide in 2024, according to the World Health Organization (WHO). These vaccines are still mostly being tested in clinical trials, and clinical development remains concentrated in research centers in high-income countries.",
 'domain': 'Health',
 'status': 'Open',
 'priority': 'High',
 'stage': 'Piloting',
 'progress': 10,
 'progress_estimate_note': "Editorial estimate (10%): Personalized cancer vaccines are still mostly in clinical trials. In 2026, a late-stage trial testing whether a treatment benefits patients (a Phase 3 trial) of intismeran autogene plus pembrolizumab in melanoma found a lower risk of the cancer returning or death and a lower risk of the cancer spreading to distant parts of the body or death. On 22 December 2026, according to Merck and Moderna, the US FDA accepted an application for priority review, with a target decision date of 28 June 2027. Russia's Federal Medical-Biological Agency said in April 2026 that it had received permission for clinical use of Oncorna, a personalized mRNA vaccine for colorectal cancer; that statement has not been independently confirmed. These vaccines do not yet reach most people with cancer, results differ by cancer type, and a Phase 2 trial in colorectal cancer was stopped in August 2026.",
 'existing_work': "Personalized cancer vaccines are designed for each patient using samples of that patient's tumor. Merck and Moderna developed intismeran autogene (also called mRNA-4157 or V940), an mRNA vaccine. In one large late-stage trial in which patients were assigned by chance to different treatment groups (a randomized Phase 3 trial), 1,137 patients whose melanoma had been completely removed by surgery received intismeran plus pembrolizumab, a drug that helps the immune system fight cancer, or pembrolizumab alone. The typical follow-up was 24.6 months. At 24 months, the estimated share of patients alive without the cancer returning was 82.2% with the combination and 70.0% with pembrolizumab alone. The combination reduced the risk of the cancer returning or death by 42% (hazard ratio 0.58). This trial covered only melanoma. On 22 December 2026, Merck and Moderna said the US FDA had accepted their application for the faster type of review used for some medicines (priority review), with a target decision date of 28 June 2027. Review is not an approval. The companies said that, if approved, intismeran would be the first FDA-approved mRNA-based cancer therapy and the first individualized treatment targeting neoantigens to be approved by the FDA. In a small early trial in pancreatic cancer focused mainly on safety and dosage (a Phase 1 trial), 8 of 16 patients developed an immune response to autogene cevumeran, developed by BioNTech and Genentech. A larger trial testing how well it works and its side effects, in which pancreatic cancer patients are assigned by chance (a randomized Phase 2 trial), is ongoing. In August 2026, BioNTech stopped a Phase 2 trial of autogene cevumeran given alone in colorectal cancer, which affects the colon or rectum. In England, the NHS Cancer Vaccine Launch Pad, run by England's public health service, helps match patients to cancer vaccine trials. In Russia, the Federal Medical-Biological Agency said in April 2026 that it had received permission for clinical use of Oncorna, a personalized mRNA vaccine for colorectal cancer. That statement has not been independently confirmed, and we found no published clinical results for Oncorna.",
 'research_notes': [
  {
   'title': 'Cancer caused nearly 10 million deaths worldwide in 2024',
   'note_type': 'Research Note',
   'content': "The World Health Organization's cancer fact sheet, dated 3 July 2026, says cancer is a leading cause of death worldwide, accounting for nearly 10 million deaths in 2024, or nearly one in six deaths. It lists lung, breast, colon and rectum, and prostate cancers as the most common cancers. It also says cancer-causing infections, such as human papillomavirus (HPV) and hepatitis, are responsible for approximately 30% of cancer cases in low- and lower-middle-income countries.",
   'source_url': 'https://www.who.int/news-room/fact-sheets/detail/cancer',
   'author': 'World Health Organization'
  },
  {
   'title': 'About 20 million new cancer cases and 9.7 million cancer deaths were estimated worldwide in 2022',
   'note_type': 'Research Note',
   'content': 'On 1 February 2024, the International Agency for Research on Cancer (IARC), the cancer agency of the World Health Organization, released its estimates of the global burden of cancer. It estimated 20 million new cancer cases and 9.7 million deaths in 2022, based on the best sources of data available in countries in 2022. It estimated that 53.5 million people were alive within 5 years of a cancer diagnosis, and said about 1 in 5 people develop cancer in their lifetime. IARC highlighted the greater impact of cancer on populations that receive too little care.',
   'source_url': 'https://www.iarc.who.int/news-events/global-cancer-burden-growing-amidst-mounting-need-for-services/',
   'author': 'International Agency for Research on Cancer'
  },
  {
   'title': 'Personalized cancer vaccines treat people who already have cancer',
   'note_type': 'Organization',
   'content': "NHS England, which runs England's public health service, describes personalized mRNA cancer vaccines as a form of immunotherapy and says they are currently being tested in clinical trials. These vaccines are tailored to each person's cancer and work by training the immune system to recognize, destroy and prevent the spread of cancer cells. NHS England explains that they are called vaccines because they teach the immune system to fight cancer, in the same way that vaccines teach the immune system to protect itself from viruses and bacteria. It states that these personalized cancer vaccines are not designed to prevent cancer from developing in the first place. The plan for a study of the NHS Cancer Vaccine Launch Pad (a study protocol), published in BMJ Open in November 2026, says personalized cancer vaccines are tailored to an individual patient, targeting specific neoantigens unique to their cancer.",
   'source_url': 'https://www.england.nhs.uk/cancer/nhs-cancer-vaccine-launch-pad/',
   'author': 'NHS England; Moxley-Wyles et al. (BMJ Open)'
  },
  {
   'title': 'US FDA accepted an application for intismeran autogene for priority review, with a decision expected by 28 June 2027',
   'note_type': 'Existing Work',
   'content': 'On 22 December 2026, Merck and Moderna announced that the US Food and Drug Administration (FDA) had accepted an application for intismeran autogene and agreed to review it on a faster timetable (priority review). The application is for intismeran, a personalized treatment still being tested, together with pembrolizumab, for patients whose melanoma has been completely removed by surgery. The FDA set 28 June 2027 as its target date for a decision. The companies said that, if approved, intismeran would be the first FDA-approved mRNA-based cancer therapy and the first individualized treatment targeting neoantigens to be approved by the FDA.',
   'source_url': 'https://www.merck.com/news/merck-and-moderna-receive-u-s-fda-priority-review-for-intismeran-autogene-plus-keytruda-pembrolizumab-as-adjuvant-therapy-for-completely-resected-stage-iib-iv-melanoma/',
   'author': 'Merck and Moderna'
  },
  {
   'title': 'One large trial in melanoma: adding intismeran reduced the risk of the cancer returning or death by 42%',
   'note_type': 'Paper',
   'content': 'A large late-stage trial, whose results were published in The New England Journal of Medicine in 2026, studied 1,137 patients whose melanoma of the skin had been completely removed by surgery. Patients were assigned by chance, with twice as many patients in the vaccine group as in the comparison group. Neither the patients nor the researchers knew who received the vaccine (a randomized, double-blind Phase 3 trial). One group received intismeran and the other received a treatment with no active ingredient (a placebo); all patients also received pembrolizumab. The main measure was the time until the cancer returned or the patient died from any cause (recurrence-free survival). The typical follow-up was 24.6 months. At 24 months, the estimated share of patients alive without the cancer returning was 82.2% with intismeran plus pembrolizumab and 70.0% with placebo plus pembrolizumab. The estimated share alive without the cancer spreading to distant parts of the body was 88.5% and 80.2% (distant-metastasis-free survival). Merck and Moderna reported that, in the main analysis planned in advance, the combination reduced the risk of the cancer returning or death by 42% (hazard ratio 0.58, 95% confidence interval 0.45 to 0.75) and the risk of the cancer spreading to distant parts of the body or death by 38% (hazard ratio 0.62, 95% confidence interval 0.45 to 0.85), compared with pembrolizumab alone. Severe or worse medical problems (adverse events of grade 3 or higher) occurred in 23.6% of patients in the intismeran group and 20.3% in the placebo group. These results come from one trial in melanoma and do not show that the vaccine cures cancer or that patients live longer; Merck and Moderna said in August 2026 that the trial would continue to measure survival. The trial is registered on ClinicalTrials.gov, a public registry of clinical trials, as NCT05933577.',
   'source_url': 'https://doi.org/10.1056/nejmoa2609762',
   'author': 'Long GV, Khattak MA, Gogas HJ, et al. (New England Journal of Medicine); Merck and Moderna',
   'doi': '10.1056/nejmoa2609762'
  },
  {
   'title': 'Earlier trial in 157 patients: benefit of the combination continued at 5 years',
   'note_type': 'Paper',
   'content': 'An earlier trial in which patients were assigned by chance to test how well the treatment works, and in which patients and researchers knew which treatment each patient received (an open-label, randomized, Phase 2b trial), included 157 patients. This trial, KEYNOTE-942 (NCT03897881), included patients whose high-risk melanoma had been completely removed by surgery: 107 received mRNA-4157 plus pembrolizumab, and 50 received pembrolizumab alone. In results published in The Lancet in 2024, the time until the cancer returned or the patient died was longer with the combination (hazard ratio for recurrence or death 0.561, 95% confidence interval 0.309 to 1.017; two-sided p=0.053). The range of uncertainty for this first result included the possibility of no difference between the groups. A 5-year update published in the Journal of Clinical Oncology in 2026 reported that intismeran plus pembrolizumab continued to delay the cancer returning or death (hazard ratio 0.510, 95% confidence interval 0.294 to 0.887) and the cancer spreading to distant parts of the body or death (hazard ratio 0.411). The authors reported a favorable trend in how long patients lived overall (overall survival), but that result was uncertain (hazard ratio 0.471, 95% confidence interval 0.165 to 1.345). The 5-year analyses summarized the data without a formal statistical test (descriptive analyses), and the trial enrolled patients from sites in the US and Australia.',
   'source_url': 'https://doi.org/10.1200/jco-26-00835',
   'author': 'Khattak A, Carlino MS, Meniawy T, et al. (Journal of Clinical Oncology); Weber et al. (The Lancet)',
   'doi': '10.1200/jco-26-00835'
  },
  {
   'title': 'Pancreatic cancer: patients with an immune response to the vaccine went longer without the cancer returning in a small early trial',
   'note_type': 'Paper',
   'content': 'An early trial focused on safety and dosage (a Phase 1 trial), published in Nature in 2023, made personalized mRNA vaccines from pancreatic tumors removed by surgery. Sixteen patients received atezolizumab, a drug that helps the immune system fight cancer, and autogene cevumeran. Fifteen of them then received mFOLFIRINOX, a combination of drugs used in chemotherapy. The vaccine produced new immune cells that recognize neoantigens (T cells) in 8 of 16 patients. With a typical follow-up of 18 months, the estimated time by which half of the patients had experienced a return of the cancer or had died could not yet be calculated for patients with these immune cells, because too few had had either event. For patients without these immune cells, that time was 13.4 months. A follow-up study in Nature in 2025, with a typical follow-up of 3.2 years, reported the same pattern for the 8 patients who responded and the 8 who did not. This compares patients whose immune systems responded to the vaccine with those whose immune systems did not; it is not a comparison with a group assigned by chance to receive different treatment.',
   'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC10171177/',
   'author': 'Rojas LA et al. (Nature, 2023); Sethna Z et al. (Nature, 2025)',
   'doi': '10.1038/s41586-023-06063-y'
  },
  {
   'title': 'Pancreatic cancer trial of autogene cevumeran is ongoing',
   'note_type': 'Existing Work',
   'content': 'ClinicalTrials.gov lists a trial after surgery for a type of pancreatic cancer called pancreatic ductal adenocarcinoma (NCT05968326). Patients are assigned by chance, and patients and researchers know which treatment is given (a Phase 2, randomized, open-label study). One group receives autogene cevumeran plus atezolizumab and the chemotherapy combination mFOLFIRINOX; the other receives mFOLFIRINOX alone. Genentech is responsible for the trial, and BioNTech collaborates. The registry says the trial is active but no longer enrolling patients, expects about 260 patients, and estimates completing collection of its main results on 13 August 2030. Its main measure is how long patients remain free of the disease (disease-free survival). Trial sites are listed in Belgium, Canada, France, Germany, the Netherlands, South Korea, Spain, Sweden, the United Kingdom and the United States. No results are posted on the registry.',
   'source_url': 'https://clinicaltrials.gov/study/NCT05968326',
   'author': 'ClinicalTrials.gov'
  },
  {
   'title': 'BioNTech stopped a Phase 2 trial of autogene cevumeran given alone in colorectal cancer',
   'note_type': 'Existing Work',
   'content': 'On 28 August 2026, BioNTech announced that it had decided to stop the Phase 2 trial BNT122-01 (NCT04486378). The trial tested autogene cevumeran given alone after surgery in patients with colorectal cancer who still had DNA from the tumor in their blood after surgery. The decision followed a recommendation from an independent group that monitors patient safety and trial data (the Data Safety Monitoring Board). The group identified a numerical difference in how long patients lived between the treatment groups in this specific group of patients, and noted that continuing the trial was unlikely to change the result on how well the treatment worked. No new safety concerns were identified. The trial compared the vaccine alone, without an additional immunotherapy drug (a checkpoint inhibitor), with closely monitoring patients without giving this treatment (watchful waiting). BioNTech said the Phase 2 trial in pancreatic cancer was not affected and continues as planned.',
   'source_url': 'https://www.sec.gov/Archives/edgar/data/1776985/000177698526000061/a991260828_bntxxcrcxenxfin.htm',
   'author': 'BioNTech'
  },
  {
   'title': "England's NHS Cancer Vaccine Launch Pad matches patients to cancer vaccine trials",
   'note_type': 'Organization',
   'content': 'NHS England describes the NHS Cancer Vaccine Launch Pad (CVLP) as a platform that will speed up access to clinical trials of personalized mRNA cancer vaccines and other immunotherapies for people who have been diagnosed with cancer. It matches patients to trials, using existing NHS patient data, leftover tissue and a blood sample, and is being expanded gradually. On 8 August 2025, NHS England said the CVLP had already helped refer around 550 patients to trials of vaccines for bowel and skin cancers. A plan published in BMJ Open in November 2026 describes the CVLP as a study at several sites that follows patients over time without assigning their treatment, to see whether the approach is workable (a multicentre prospective observational cohort feasibility study), run under the responsibility of NHS England. It notes that patients treated in hospitals that do less research often do not have equal access to these trials.',
   'source_url': 'https://www.england.nhs.uk/cancer/nhs-cancer-vaccine-launch-pad/',
   'author': 'NHS England; Moxley-Wyles et al. (BMJ Open)'
  },
  {
   'title': "Russia's Federal Medical-Biological Agency said it had permission for clinical use of Oncorna; the statement is unconfirmed",
   'note_type': 'Existing Work',
   'content': "On 13 April 2026, a news page of a center of Russia's Federal Medical-Biological Agency (FMBA) said the agency had received permission for clinical use of Oncorna, a personalized mRNA vaccine targeting neoantigens in colorectal cancer. This statement has not been independently confirmed against a Russian regulator's records. The agency said Oncorna is intended for adults whose colorectal cancer has spread to other parts of the body and who have already received at least two courses of treatment affecting the whole body, and, together with checkpoint inhibitors, for a specific type of colorectal cancer (microsatellite instability, MSI-H). On 29 December 2026, the Russian news service Vesti reported that the head of the FMBA said Oncorna would be used from January 2027, that the first patients received treatment in December, and that the vaccine is included in Russia's program of state-guaranteed medical care from January. These later statements have also not been independently confirmed. We found no published clinical results for Oncorna. The same agency page also discusses Oncopept, a different vaccine made from small pieces of protein (a peptide vaccine).",
   'source_url': 'https://sportfmba.ru/press-sluzhby/novosti/veronika-skvortsova-eshchjo-odna-otechestvennaya-onkovaktsina-razrabotannaya-fmba-rossii-poluchila-razreshenie-na-klinicheskoe-primenenie',
   'author': 'Federal Medical-Biological Agency of Russia (news page); Vesti'
  },
  {
   'title': 'Making each vaccine takes weeks, and the time needed can limit which patients can benefit',
   'note_type': 'Paper',
   'content': 'A review published in Biomarker Research on 8 December 2026 says the time industry currently needs to make personalized mRNA vaccines, from taking a tumor sample to giving the vaccine to a patient, ranges from 42 days to a targeted 6 to 8 weeks. It describes the relationship between how fast a tumor grows and how long vaccine production takes as a main factor in predicting whether a patient benefits. It adds that, for colorectal cancer that is growing rapidly or is aggressive and leaves tumor DNA in the blood, the cancer may progress before the vaccine can be given. In the 2023 pancreatic cancer Phase 1 trial, the study plan aimed to produce vaccines in 6 weeks or less and give the first dose within 9 weeks of surgery. The typical time from surgery to the first vaccine dose was 9.4 weeks, with a range of 7.4 to 11.0 weeks.',
   'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC13846429/',
   'author': 'Wang Y, Liang Z, Zhang X, Zhao Y (Biomarker Research); Rojas LA et al. (Nature)',
   'doi': '10.1186/s40364-026-01060-5'
  },
  {
   'title': 'Personalized cancer vaccines need facilities and expertise that vary across Southeast Asia',
   'note_type': 'Paper',
   'content': "A review that summarized published research on the subject (a narrative review), published in Frontiers in Immunology on 11 September 2026, looked at personalized vaccines targeting neoantigens and the capacity of health systems in the 11 member states of ASEAN, the Association of Southeast Asian Nations. It says clinical development remains concentrated in academic research centers in high-income countries. It lists possible barriers, including access to medical-quality analysis of the genetic code of tumor and normal tissue, expertise in analyzing biological data, making each patient's vaccine to the standards required for patient use, transporting vaccines at controlled temperatures, financing, and each country's approval requirements. It says published tools for predicting neoantigens have not been tested in advance with patients who have a representative range of the immune-system markers common in Southeast Asia (HLA types). These markers help the immune system recognize protein fragments, so it is uncertain how well the tools work in the region.",
   'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC13613149/',
   'author': 'Gao Y, Wang Y, Li J (Frontiers in Immunology)',
   'doi': '10.3389/fimmu.2026.1934309'
  },
  {
   'title': 'Each vaccine is made for one patient, and producing it takes several weeks.',
   'note_type': 'Bottleneck',
   'content': "A December 2026 review says the time industry currently needs for personalized mRNA vaccines ranges from 42 days to a targeted 6 to 8 weeks, and describes the match between tumor growth and vaccine production time as a main factor in predicting whether a patient benefits. In the pancreatic cancer Phase 1 trial, the typical time from surgery to the first vaccine dose was 9.4 weeks. Russia's FMBA said that making its personalized peptide vaccine Oncopept, which is made from small pieces of protein, takes 49 days, including at least 7 days of quality checks. That statement has not been independently confirmed, and the figure is for Oncopept, not an mRNA vaccine.",
   'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC13846429/',
   'author': 'Human Progress Lab'
  },
  {
   'title': 'Predicting which neoantigens will trigger a useful immune response is still unreliable.',
   'note_type': 'Bottleneck',
   'content': 'A December 2026 review says that, despite advances in computer prediction, basic difficulties in identifying neoantigens that trigger an immune response continue to limit current vaccines. It says predicting targets for CD4 T cells, a type of immune cell, remains a bottleneck. An independent comparison published in Vaccines in September 2026 tested five computer programs or combinations of programs that predict neoantigens and seven tools that score them, using data on neoantigens checked in laboratory experiments. It found that no single predictor consistently performed best across the groups of patients studied, and that choosing only the highest-ranked protein fragments misses substantially more of the known neoantigens.',
   'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC13709552/',
   'author': 'Human Progress Lab',
   'doi': '10.3390/vaccines14100857'
  },
  {
   'title': 'Costs per patient may be high, and there is little evidence on whether these vaccines give good value for money.',
   'note_type': 'Bottleneck',
   'content': 'The December 2026 review in Biomarker Research says evidence on the economic effects of these vaccines on health care is still largely absent, and that costs exceed USD 100,000 per patient. It says decisions by health systems and insurers on whether to pay for these vaccines will depend on whether testing can identify patients who are unlikely to benefit and whether the vaccines can offer better value for money for those who do benefit. The review does not give a price for any approved product.',
   'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC13846429/',
   'author': 'Human Progress Lab'
  },
  {
   'title': 'Large trials take years, and results differ by cancer type.',
   'note_type': 'Bottleneck',
   'content': 'ClinicalTrials.gov lists estimated dates for completing collection of the main results: 26 October 2029 for the Phase 3 melanoma trial of intismeran (NCT05933577), 25 June 2030 for a Phase 3 lung cancer trial (NCT06077760), and 13 August 2030 for the Phase 2 pancreatic cancer trial of autogene cevumeran (NCT05968326). The companies said in August 2026 that the melanoma trial will continue to measure other outcomes, including how long patients live overall. Results also differ by cancer type: the Phase 3 melanoma trial found a lower risk of the cancer returning or death, while BioNTech stopped a Phase 2 colorectal cancer trial in August 2026 after an independent monitoring group identified a numerical difference between the groups in how long patients lived.',
   'source_url': 'https://clinicaltrials.gov/study/NCT05933577',
   'author': 'Human Progress Lab'
  },
  {
   'title': 'The research and facilities these vaccines need are concentrated in high-income countries.',
   'note_type': 'Bottleneck',
   'content': "A 2026 review of Southeast Asia says clinical development of personalized vaccines targeting neoantigens remains concentrated in academic research centers in high-income countries. It lists possible barriers such as access to medical-quality analysis of tumors' genetic code, making each patient's vaccine to the standards required for patient use, financing and regulatory requirements. The plan for England's Cancer Vaccine Launch Pad study, published in BMJ Open, says patients treated in hospitals that do less research often do not have equal access to cancer vaccine trials. ClinicalTrials.gov lists sites in 26 countries for the Phase 3 melanoma trial of intismeran and in 33 countries for its Phase 3 lung cancer trial, mostly in Europe, North America and East Asia, plus some sites in Argentina, Brazil, Colombia, Malaysia, Mexico, South Africa and Türkiye.",
   'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC13613149/',
   'author': 'Human Progress Lab'
  }
 ],
 'source_links': [
  'https://www.who.int/news-room/fact-sheets/detail/cancer',
  'https://www.iarc.who.int/news-events/global-cancer-burden-growing-amidst-mounting-need-for-services/',
  'https://www.england.nhs.uk/cancer/nhs-cancer-vaccine-launch-pad/',
  'https://pmc.ncbi.nlm.nih.gov/articles/PMC13756454/',
  'https://www.merck.com/news/merck-and-moderna-receive-u-s-fda-priority-review-for-intismeran-autogene-plus-keytruda-pembrolizumab-as-adjuvant-therapy-for-completely-resected-stage-iib-iv-melanoma/',
  'https://doi.org/10.1056/nejmoa2609762',
  'https://news.modernatx.com/merck-and-moderna-announce-phase-3-interpath-001-trial-of-intismeran-plus-keytruda-met-endpoints-of-rfs-and-dmfs-in-melanoma',
  'https://clinicaltrials.gov/study/NCT05933577',
  'https://doi.org/10.1200/jco-26-00835',
  'https://doi.org/10.1016/s0140-6736(23)02268-7',
  'https://pmc.ncbi.nlm.nih.gov/articles/PMC10171177/',
  'https://doi.org/10.1038/s41586-024-08508-4',
  'https://clinicaltrials.gov/study/NCT05968326',
  'https://www.sec.gov/Archives/edgar/data/1776985/000177698526000061/a991260828_bntxxcrcxenxfin.htm',
  'https://www.england.nhs.uk/2025/08/nhs-to-fast-track-patients-with-head-and-neck-cancer-into-cancer-vaccine-trial/',
  'https://sportfmba.ru/press-sluzhby/novosti/veronika-skvortsova-eshchjo-odna-otechestvennaya-onkovaktsina-razrabotannaya-fmba-rossii-poluchila-razreshenie-na-klinicheskoe-primenenie',
  'https://www.vesti.ru/ns/personalnaya-vakcina-onkorna-budet-primenyatsya-s-yanvarya-2027-goda',
  'https://pmc.ncbi.nlm.nih.gov/articles/PMC13846429/',
  'https://pmc.ncbi.nlm.nih.gov/articles/PMC13613149/',
  'https://pmc.ncbi.nlm.nih.gov/articles/PMC13709552/',
  'https://doi.org/10.1038/s41586-023-06063-y',
  'https://doi.org/10.1136/bmjopen-2026-124300',
  'https://doi.org/10.1186/s40364-026-01060-5',
  'https://doi.org/10.3389/fimmu.2026.1934309',
  'https://clinicaltrials.gov/study/NCT06077760',
  'https://www.genome.gov/genetics-glossary/Messenger-RNA-mRNA',
  'https://www.fda.gov/patients/drug-development-process/step-3-clinical-research',
  'https://mrctcenter.org/glossaryterm/hazard-ratio/'
 ],
 'image_url': 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/38/Scientist_working_in_laboratory_%281%29.jpg/960px-Scientist_working_in_laboratory_%281%29.jpg',
 'video_url': None,
 'media': [
  {
   'media_type': 'image',
   'url': 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/38/Scientist_working_in_laboratory_%281%29.jpg/960px-Scientist_working_in_laboratory_%281%29.jpg',
   'caption': 'A researcher prepares samples in a cancer research laboratory in 2005. This is a general laboratory photo, not a photo of personalized cancer vaccine production. Photo: Diane A. Reid, National Cancer Institute, public domain, via Wikimedia Commons.',
   'source_url': 'https://commons.wikimedia.org/wiki/File:Scientist_working_in_laboratory_(1).jpg',
   'license': 'Public domain',
   'credit': 'Photo: Diane A. Reid, National Cancer Institute, public domain, via Wikimedia Commons'
  }
 ],
 'review_status': 'draft',
 'open_questions': [
  {
   'id': 'cancer-vaccines-oq1',
   'question': 'How can doctors explain the published results of the Phase 3 melanoma trial of intismeran autogene plus pembrolizumab to patients after surgery? Cover the results at 24 months, the medical problems reported during the trial, and what patients cannot yet conclude about how long they will live.',
   'source_ids': [
    'moderna-p3',
    'merck-priority',
    'nct05933577'
   ],
   'source_pack': 'cancer-vaccines',
   'source_urls': [
    'https://news.modernatx.com/merck-and-moderna-announce-phase-3-interpath-001-trial-of-intismeran-plus-keytruda-met-endpoints-of-rfs-and-dmfs-in-melanoma',
    'https://www.merck.com/news/merck-and-moderna-receive-u-s-fda-priority-review-for-intismeran-autogene-plus-keytruda-pembrolizumab-as-adjuvant-therapy-for-completely-resected-stage-iib-iv-melanoma/',
    'https://clinicaltrials.gov/study/NCT05933577'
   ]
  },
  {
   'id': 'cancer-vaccines-oq2',
   'question': 'For a hospital in a low- or middle-income country, which steps from collecting a tumor sample to giving the first dose of a personalized mRNA cancer vaccine would be hardest to provide, and which two or three changes could help that hospital take part in clinical trials?',
   'source_ids': [
    'biomarker-mfg',
    'frontiers-sea'
   ],
   'source_pack': 'cancer-vaccines',
   'source_urls': [
    'https://pmc.ncbi.nlm.nih.gov/articles/PMC13846429/',
    'https://pmc.ncbi.nlm.nih.gov/articles/PMC13613149/'
   ]
  }
 ]
}]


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
