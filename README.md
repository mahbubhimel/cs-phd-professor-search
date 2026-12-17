<a href="https://mahbubhimel.github.io/cs-phd-professor-search/"><img src="docs/banner.svg" alt="Find your PhD supervisor. One dot for each professor in the hub, grouped by country." width="100%"></a>

# CS PhD Professor Hub

**Find a PhD supervisor in NLP, LLMs, computer vision and AI. Or build the same search for your own field.**

<!-- AUTO:STATS:START -->
![Professors: 3,375](https://img.shields.io/badge/Professors-3%2C375-2563eb?style=for-the-badge) ![Universities: 246](https://img.shields.io/badge/Universities-246-7c3aed?style=for-the-badge) ![Countries: 6](https://img.shields.io/badge/Countries-6-0891b2?style=for-the-badge) ![PhD signals: 1,039](https://img.shields.io/badge/PhD%20signals-1%2C039-16a34a?style=for-the-badge) ![Newest data: 2026-07-30](https://img.shields.io/badge/Newest%20data-2026--07--30-64748b?style=for-the-badge)
<!-- AUTO:STATS:END -->

> 👋 Made by **Mahbub E Sobhani Himel**, a PhD applicant working on efficient large language models and multimodal systems. **[See my portfolio →](https://mahbubhimel.github.io)**

## 🚀 Start here

| I want to… | Open | You need |
|---|---|---|
| **Find professors in AI, NLP or computer vision** | [**▶ Professor table**](https://mahbubhimel.github.io/cs-phd-professor-search/) | A browser |
| **Find professors in another field**, such as robotics, security or materials science | [**▶ Prompt Builder**](https://mahbubhimel.github.io/cs-phd-professor-search/prompt-builder.html) | A browser and an AI assistant such as Gemini, ChatGPT, Claude or Perplexity |
| **Search many universities in one go** | [Run the code](#-run-the-code-yourself) | Python and a paid Gemini API key |

Prefer to read on GitHub? Browse [by country](#-browse-by-country), [by research area](#-browse-by-research-area), or see [who mentioned PhD openings](PHD_OPENINGS.md).

## 🔎 Find a professor

[![Animated preview: choosing Canada, then the University of Toronto, then a topic, while the dots, the table and the counts update](docs/preview.gif)](https://mahbubhimel.github.io/cs-phd-professor-search/)

Click a country, a university or a topic, in any order. Each dot at the top is one professor, and the ones that match stay lit. You can also search by keyword, sort, save a shortlist and download your results as CSV. The address keeps your filters, so you can bookmark or share a view.

Try one: [🇨🇦 Canada + NLP](https://mahbubhimel.github.io/cs-phd-professor-search/#country=canada&topic=nlp) · [🇺🇸 United States + robotics](https://mahbubhimel.github.io/cs-phd-professor-search/#country=usa&topic=robotics) · [🇦🇺 Australia + medical AI](https://mahbubhimel.github.io/cs-phd-professor-search/#country=australia&topic=health-medical) · [🇫🇮 Finland, openings mentioned](https://mahbubhimel.github.io/cs-phd-professor-search/#country=finland&phd=1)

Each entry gives the professor's research focus, university email and sample papers. Where they were found, it also has their website, Google Scholar link, lab, funding and any sign that they are taking PhD students.

## 🧭 Search your own field

[![Animated preview: choosing Robotics, then Bioinformatics, then typing Quantum computing, while the highlighted parts of the prompt change](docs/builder.gif)](https://mahbubhimel.github.io/cs-phd-professor-search/prompt-builder.html)

1. Open the **[Prompt Builder](https://mahbubhimel.github.io/cs-phd-professor-search/prompt-builder.html)** and choose a field, or type your own. Only the name is required.
2. Choose a country and a university. The topics, keywords, departments and venues in the prompt change for you.
3. Copy the prompt, paste it into Gemini, ChatGPT, Claude or Perplexity, and **turn on its research mode**. You get a table of professors with links.

Ready-made fields: [Computer vision](https://mahbubhimel.github.io/cs-phd-professor-search/prompt-builder.html#field=computer-vision) · [Robotics](https://mahbubhimel.github.io/cs-phd-professor-search/prompt-builder.html#field=robotics) · [Cybersecurity](https://mahbubhimel.github.io/cs-phd-professor-search/prompt-builder.html#field=cybersecurity) · [Human-computer interaction](https://mahbubhimel.github.io/cs-phd-professor-search/prompt-builder.html#field=human-computer-interaction) · [Systems and networking](https://mahbubhimel.github.io/cs-phd-professor-search/prompt-builder.html#field=systems-and-networking) · [Software engineering](https://mahbubhimel.github.io/cs-phd-professor-search/prompt-builder.html#field=software-engineering) · [Databases and data mining](https://mahbubhimel.github.io/cs-phd-professor-search/prompt-builder.html#field=databases-and-data-mining) · [Theory](https://mahbubhimel.github.io/cs-phd-professor-search/prompt-builder.html#field=theory-and-algorithms) · [Bioinformatics](https://mahbubhimel.github.io/cs-phd-professor-search/prompt-builder.html#field=bioinformatics) · [Materials science](https://mahbubhimel.github.io/cs-phd-professor-search/prompt-builder.html#field=materials-science)

> The professors in this hub were found with the NLP prompt. The other fields follow the same steps but have not been run at scale yet, so check their results with extra care.

## 🌍 Browse by country

<!-- AUTO:COUNTRIES:START -->
| Country | Universities | Professors | 🟢 PhD signals | Spreadsheet |
|---|:-:|:-:|:-:|:-:|
| 🇺🇸 **[United States](professors/usa/README.md)** | 169 | 2,390 | 699 | [CSV](professors/usa/professors.csv) |
| 🇨🇦 **[Canada](professors/canada/README.md)** | 53 | 602 | 197 | [CSV](professors/canada/professors.csv) |
| 🇦🇺 **[Australia](professors/australia/README.md)** | 16 | 242 | 98 | [CSV](professors/australia/professors.csv) |
| 🇳🇿 **[New Zealand](professors/new-zealand/README.md)** | 2 | 32 | 13 | [CSV](professors/new-zealand/professors.csv) |
| 🇫🇮 **[Finland](professors/finland/README.md)** | 5 | 70 | 23 | [CSV](professors/finland/professors.csv) |
| 🇦🇪 **[United Arab Emirates](professors/uae/README.md)** | 1 | 39 | 9 | [CSV](professors/uae/professors.csv) |

<details><summary><b>🇺🇸 United States</b>: jump to a university (169, in US News CS rank order)</summary>

[Massachusetts Institute of Technology](professors/usa/massachusetts-institute-of-technology/README.md) (27) · [Carnegie Mellon University](professors/usa/carnegie-mellon-university/README.md) (22) · [Stanford University](professors/usa/stanford-university/README.md) (17) · [University of California, Berkeley](professors/usa/university-of-california-berkeley/README.md) (32) · [University of Illinois, Urbana-Champaign](professors/usa/university-of-illinois-urbana-champaign/README.md) (30) · [Georgia Institute of Technology](professors/usa/georgia-institute-of-technology/README.md) (14) · [Cornell University](professors/usa/cornell-university/README.md) (21) · [Princeton University](professors/usa/princeton-university/README.md) (21) · [University of Texas, Austin](professors/usa/university-of-texas-austin/README.md) (14) · [University of Washington](professors/usa/university-of-washington/README.md) (27) · [University of Michigan, Ann Arbor](professors/usa/university-of-michigan-ann-arbor/README.md) (20) · [California Institute of Technology](professors/usa/california-institute-of-technology/README.md) (14) · [Columbia University](professors/usa/columbia-university/README.md) (21) · [University of California, San Diego](professors/usa/university-of-california-san-diego/README.md) (16) · [University of Wisconsin, Madison](professors/usa/university-of-wisconsin-madison/README.md) (20) · [University of California, Los Angeles](professors/usa/university-of-california-los-angeles/README.md) (20) · [University of Maryland, College Park](professors/usa/university-of-maryland-college-park/README.md) (31) · [University of Pennsylvania](professors/usa/university-of-pennsylvania/README.md) (25) · [Harvard University](professors/usa/harvard-university/README.md) (18) · [Purdue University, West Lafayette](professors/usa/purdue-university-west-lafayette/README.md) (16) · [Johns Hopkins University](professors/usa/johns-hopkins-university/README.md) (26) · [University of Massachusetts, Amherst](professors/usa/university-of-massachusetts-amherst/README.md) (17) · [University of Southern California](professors/usa/university-of-southern-california/README.md) (21) · [Yale University](professors/usa/yale-university/README.md) (24) · [Duke University](professors/usa/duke-university/README.md) (19) · [Rice University](professors/usa/rice-university/README.md) (14) · [Brown University](professors/usa/brown-university/README.md) (18) · [New York University](professors/usa/new-york-university/README.md) (23) · [Northeastern University](professors/usa/northeastern-university/README.md) (14) · [Northwestern University](professors/usa/northwestern-university/README.md) (16) · [University of California, Irvine](professors/usa/university-of-california-irvine/README.md) (26) · [University of California, Santa Barbara](professors/usa/university-of-california-santa-barbara/README.md) (10) · [University of Chicago](professors/usa/university-of-chicago/README.md) (35) · [University of North Carolina, Chapel Hill](professors/usa/university-of-north-carolina-chapel-hill/README.md) (11) · [The Ohio State University](professors/usa/the-ohio-state-university/README.md) (14) · [University of Minnesota, Twin Cities](professors/usa/university-of-minnesota-twin-cities/README.md) (9) · [University of Virginia](professors/usa/university-of-virginia/README.md) (15) · [Virginia Tech](professors/usa/virginia-tech/README.md) (29) · [Arizona State University](professors/usa/arizona-state-university/README.md) (13) · [Pennsylvania State University, University Park](professors/usa/pennsylvania-state-university-university-park/README.md) (18) · [Texas A&amp;M University, College Station](professors/usa/texas-a-m-university-college-station/README.md) (18) · [University of California, Davis](professors/usa/university-of-california-davis/README.md) (18) · [University of Colorado, Boulder](professors/usa/university-of-colorado-boulder/README.md) (12) · [Rutgers University, New Brunswick](professors/usa/rutgers-university-new-brunswick/README.md) (15) · [Boston University](professors/usa/boston-university/README.md) (23) · [Dartmouth College](professors/usa/dartmouth-college/README.md) (20) · [Stony Brook University, SUNY](professors/usa/stony-brook-university-suny/README.md) (17) · [University of Florida](professors/usa/university-of-florida/README.md) (8) · [Vanderbilt University](professors/usa/vanderbilt-university/README.md) (16) · [Washington University in St. Louis](professors/usa/washington-university-in-st-louis/README.md) (15) · [Indiana University, Bloomington](professors/usa/indiana-university-bloomington/README.md) (14) · [North Carolina State University](professors/usa/north-carolina-state-university/README.md) (12) · [University of Pittsburgh](professors/usa/university-of-pittsburgh/README.md) (18) · [Michigan State University](professors/usa/michigan-state-university/README.md) (11) · [University of California, Riverside](professors/usa/university-of-california-riverside/README.md) (19) · [University of California, Santa Cruz](professors/usa/university-of-california-santa-cruz/README.md) (17) · [University of Illinois Chicago](professors/usa/university-of-illinois-chicago/README.md) (11) · [University of Notre Dame](professors/usa/university-of-notre-dame/README.md) (13) · [University of Rochester](professors/usa/university-of-rochester/README.md) (14) · [University of Utah](professors/usa/university-of-utah/README.md) (10) · [Tufts University](professors/usa/tufts-university/README.md) (15) · [University of Arizona](professors/usa/university-of-arizona/README.md) (18) · [University of Texas, Dallas](professors/usa/university-of-texas-dallas/README.md) (17) · [George Mason University](professors/usa/george-mason-university/README.md) (11) · [Iowa State University](professors/usa/iowa-state-university/README.md) (11) · [Oregon State University](professors/usa/oregon-state-university/README.md) (14) · [Rensselaer Polytechnic Institute](professors/usa/rensselaer-polytechnic-institute/README.md) (19) · [Syracuse University](professors/usa/syracuse-university/README.md) (9) · [University at Buffalo, SUNY](professors/usa/university-at-buffalo-suny/README.md) (22) · [University of Central Florida](professors/usa/university-of-central-florida/README.md) (25) · [Case Western Reserve University](professors/usa/case-western-reserve-university/README.md) (12) · [George Washington University](professors/usa/george-washington-university/README.md) (11) · [Georgetown University](professors/usa/georgetown-university/README.md) (10) · [Rochester Institute of Technology](professors/usa/rochester-institute-of-technology/README.md) (12) · [University of Delaware](professors/usa/university-of-delaware/README.md) (10) · [University of Iowa](professors/usa/university-of-iowa/README.md) (4) · [University of Oregon](professors/usa/university-of-oregon/README.md) (9) · [William &amp; Mary](professors/usa/william-mary/README.md) (20) · [Clemson University](professors/usa/clemson-university/README.md) (17) · [Emory University](professors/usa/emory-university/README.md) (12) · [New Jersey Institute of Technology](professors/usa/new-jersey-institute-of-technology/README.md) (12) · [Stevens Institute of Technology](professors/usa/stevens-institute-of-technology/README.md) (13) · [University of Georgia](professors/usa/university-of-georgia/README.md) (18) · [University of Maryland, Baltimore County](professors/usa/university-of-maryland-baltimore-county/README.md) (17) · [University of Nebraska-Lincoln](professors/usa/university-of-nebraska-lincoln/README.md) (8) · [University of Tennessee, Knoxville](professors/usa/university-of-tennessee-knoxville/README.md) (12) · [Auburn University](professors/usa/auburn-university/README.md) (10) · [Colorado School of Mines](professors/usa/colorado-school-of-mines/README.md) (10) · [Drexel University](professors/usa/drexel-university/README.md) (16) · [Florida State University](professors/usa/florida-state-university/README.md) (11) · [University of Connecticut](professors/usa/university-of-connecticut/README.md) (14) · [University of Kansas](professors/usa/university-of-kansas/README.md) (15) · [Binghamton University, SUNY](professors/usa/binghamton-university-suny/README.md) (13) · [Colorado State University](professors/usa/colorado-state-university/README.md) (16) · [Illinois Institute of Technology](professors/usa/illinois-institute-of-technology/README.md) (8) · [Lehigh University](professors/usa/lehigh-university/README.md) (15) · [University of North Carolina, Charlotte](professors/usa/university-of-north-carolina-charlotte/README.md) (15) · [University of South Florida](professors/usa/university-of-south-florida/README.md) (14) · [University of Texas, Arlington](professors/usa/university-of-texas-arlington/README.md) (15) · [Washington State University](professors/usa/washington-state-university/README.md) (11) · [Worcester Polytechnic Institute](professors/usa/worcester-polytechnic-institute/README.md) (14) · [Brandeis University](professors/usa/brandeis-university/README.md) (11) · [Kansas State University](professors/usa/kansas-state-university/README.md) (9) · [Naval Postgraduate School](professors/usa/naval-postgraduate-school/README.md) (10) · [Temple University](professors/usa/temple-university/README.md) (16) · [University of California, Merced](professors/usa/university-of-california-merced/README.md) (13) · [University of Kentucky](professors/usa/university-of-kentucky/README.md) (13) · [University of New Mexico](professors/usa/university-of-new-mexico/README.md) (11) · [Brigham Young University](professors/usa/brigham-young-university/README.md) (14) · [Florida International University](professors/usa/florida-international-university/README.md) (9) · [Louisiana State University, Baton Rouge](professors/usa/louisiana-state-university-baton-rouge/README.md) (13) · [Rutgers University, Newark](professors/usa/rutgers-university-newark/README.md) (6) · [University of Alabama](professors/usa/university-of-alabama/README.md) (10) · [University of Hawaii, Manoa](professors/usa/university-of-hawaii-manoa/README.md) (14) · [University of Houston](professors/usa/university-of-houston/README.md) (15) · [University of Miami](professors/usa/university-of-miami/README.md) (12) · [University of Missouri](professors/usa/university-of-missouri/README.md) (13) · [University of South Carolina](professors/usa/university-of-south-carolina/README.md) (6) · [CUNY Graduate School and University Center](professors/usa/cuny-graduate-school-and-university-center/README.md) (10) · [Georgia State University](professors/usa/georgia-state-university/README.md) (7) · [Howard University](professors/usa/howard-university/README.md) (10) · [Missouri University of Science &amp; Technology](professors/usa/missouri-university-of-science-technology/README.md) (9) · [Southern Methodist University](professors/usa/southern-methodist-university/README.md) (12) · [The University of Oklahoma](professors/usa/the-university-of-oklahoma/README.md) (11) · [University at Albany, SUNY](professors/usa/university-at-albany-suny/README.md) (19) · [University of Cincinnati](professors/usa/university-of-cincinnati/README.md) (11) · [University of Colorado, Colorado Springs](professors/usa/university-of-colorado-colorado-springs/README.md) (8) · [University of North Texas](professors/usa/university-of-north-texas/README.md) (15) · [University of Texas, San Antonio](professors/usa/university-of-texas-san-antonio/README.md) (16) · [University of Vermont](professors/usa/university-of-vermont/README.md) (11) · [Wayne State University](professors/usa/wayne-state-university/README.md) (15) · [Indiana University Indianapolis](professors/usa/indiana-university-indianapolis/README.md) (15) · [Michigan Technological University](professors/usa/michigan-technological-university/README.md) (16) · [Mississippi State University](professors/usa/mississippi-state-university/README.md) (7) · [New Mexico State University](professors/usa/new-mexico-state-university/README.md) (11) · [Old Dominion University](professors/usa/old-dominion-university/README.md) (12) · [Texas Tech University](professors/usa/texas-tech-university/README.md) (9) · [University of Arkansas, Fayetteville](professors/usa/university-of-arkansas-fayetteville/README.md) (8) · [University of Idaho](professors/usa/university-of-idaho/README.md) (10) · [University of Louisiana, Lafayette](professors/usa/university-of-louisiana-lafayette/README.md) (15) · [University of Massachusetts, Boston](professors/usa/university-of-massachusetts-boston/README.md) (12) · [University of Massachusetts, Lowell](professors/usa/university-of-massachusetts-lowell/README.md) (15) · [University of New Hampshire](professors/usa/university-of-new-hampshire/README.md) (12) · [University of Rhode Island](professors/usa/university-of-rhode-island/README.md) (7) · [Utah State University](professors/usa/utah-state-university/README.md) (5) · [Virginia Commonwealth University](professors/usa/virginia-commonwealth-university/README.md) (11) · [Air Force Institute of Technology](professors/usa/air-force-institute-of-technology/README.md) (11) · [Boise State University](professors/usa/boise-state-university/README.md) (10) · [DePaul University](professors/usa/depaul-university/README.md) (11) · [Ohio University](professors/usa/ohio-university/README.md) (8) · [Portland State University](professors/usa/portland-state-university/README.md) (8) · [Santa Clara University](professors/usa/santa-clara-university/README.md) (13) · [University of Alabama, Huntsville](professors/usa/university-of-alabama-huntsville/README.md) (7) · [University of Louisville](professors/usa/university-of-louisville/README.md) (13) · [University of Mississippi](professors/usa/university-of-mississippi/README.md) (6) · [University of Nevada, Las Vegas](professors/usa/university-of-nevada-las-vegas/README.md) (10) · [West Virginia University](professors/usa/west-virginia-university/README.md) (5) · [Wright State University](professors/usa/wright-state-university/README.md) (9) · [Embry-Riddle Aeronautical University, Daytona Beach](professors/usa/embry-riddle-aeronautical-university-daytona-beach/README.md) (6) · [Florida Atlantic University](professors/usa/florida-atlantic-university/README.md) (12) · [Kent State University](professors/usa/kent-state-university/README.md) (10) · [Montana State University](professors/usa/montana-state-university/README.md) (11) · [Oklahoma State University](professors/usa/oklahoma-state-university/README.md) (8) · [Oregon Health and Science University](professors/usa/oregon-health-and-science-university/README.md) (13) · [University of Alabama at Birmingham](professors/usa/university-of-alabama-at-birmingham/README.md) (11) · [University of Colorado, Denver](professors/usa/university-of-colorado-denver/README.md) (10) · [University of Maine](professors/usa/university-of-maine/README.md) (10) · [University of Nevada, Reno](professors/usa/university-of-nevada-reno/README.md) (10) · [University of Tulsa](professors/usa/university-of-tulsa/README.md) (10)

</details>

<details><summary><b>🇨🇦 Canada</b>: jump to a university (53)</summary>

[Acadia University](professors/canada/acadia-university/README.md) (8) · [Algoma University](professors/canada/algoma-university/README.md) (11) · [Athabasca University](professors/canada/athabasca-university/README.md) (11) · [Bishop's University](professors/canada/bishops-university/README.md) (5) · [Brock University](professors/canada/brock-university/README.md) (7) · [Carleton University](professors/canada/carleton-university/README.md) (10) · [Concordia University](professors/canada/concordia-university/README.md) (21) · [Dalhousie University](professors/canada/dalhousie-university/README.md) (10) · [Institut national de la recherche scientifique](professors/canada/institut-national-de-la-recherche-scientifique/README.md) (5) · [Lakehead University](professors/canada/lakehead-university/README.md) (10) · [Laurentian University](professors/canada/laurentian-university/README.md) (8) · [McGill University](professors/canada/mcgill-university/README.md) (19) · [McMaster University](professors/canada/mcmaster-university/README.md) (11) · [Memorial University of Newfoundland](professors/canada/memorial-university-of-newfoundland/README.md) (10) · [Ontario Tech University](professors/canada/ontario-tech-university/README.md) (13) · [Polytechnique Montréal](professors/canada/polytechnique-montreal/README.md) (19) · [Queen's University](professors/canada/queens-university/README.md) (12) · [Royal Military College of Canada](professors/canada/royal-military-college-of-canada/README.md) (3) · [Saint Mary's University](professors/canada/saint-marys-university/README.md) (5) · [Simon Fraser University](professors/canada/simon-fraser-university/README.md) (18) · [St. Francis Xavier University](professors/canada/st-francis-xavier-university/README.md) (7) · [Thompson Rivers University](professors/canada/thompson-rivers-university/README.md) (6) · [Toronto Metropolitan University](professors/canada/toronto-metropolitan-university/README.md) (10) · [Trent University](professors/canada/trent-university/README.md) (2) · [University of Alberta](professors/canada/university-of-alberta/README.md) (23) · [University of British Columbia](professors/canada/university-of-british-columbia/README.md) (17) · [University of Calgary](professors/canada/university-of-calgary/README.md) (19) · [University of Guelph](professors/canada/university-of-guelph/README.md) (13) · [University of Lethbridge](professors/canada/university-of-lethbridge/README.md) (5) · [University of Manitoba](professors/canada/university-of-manitoba/README.md) (13) · [University of New Brunswick](professors/canada/university-of-new-brunswick/README.md) (12) · [University of Northern British Columbia](professors/canada/university-of-northern-british-columbia/README.md) (5) · [University of Ottawa](professors/canada/university-of-ottawa/README.md) (14) · [University of Prince Edward Island](professors/canada/university-of-prince-edward-island/README.md) (5) · [University of Regina](professors/canada/university-of-regina/README.md) (14) · [University of Saskatchewan](professors/canada/university-of-saskatchewan/README.md) (10) · [University of Toronto](professors/canada/university-of-toronto/README.md) (17) · [University of Victoria](professors/canada/university-of-victoria/README.md) (8) · [University of Waterloo](professors/canada/university-of-waterloo/README.md) (13) · [University of Windsor](professors/canada/university-of-windsor/README.md) (9) · [University of Winnipeg](professors/canada/university-of-winnipeg/README.md) (7) · [Université Laval](professors/canada/universite-laval/README.md) (12) · [Université de Montréal](professors/canada/universite-de-montreal/README.md) (20) · [Université de Sherbrooke](professors/canada/universite-de-sherbrooke/README.md) (12) · [Université du Québec en Outaouais](professors/canada/universite-du-quebec-en-outaouais/README.md) (7) · [Université du Québec à Chicoutimi](professors/canada/universite-du-quebec-a-chicoutimi/README.md) (8) · [Université du Québec à Montréal](professors/canada/universite-du-quebec-a-montreal/README.md) (12) · [Université du Québec à Rimouski](professors/canada/universite-du-quebec-a-rimouski/README.md) (6) · [Université du Québec à Trois-Rivières](professors/canada/universite-du-quebec-a-trois-rivieres/README.md) (10) · [Western University](professors/canada/western-university/README.md) (16) · [Wilfrid Laurier University](professors/canada/wilfrid-laurier-university/README.md) (12) · [York University](professors/canada/york-university/README.md) (23) · [École de technologie supérieure](professors/canada/ecole-de-technologie-superieure/README.md) (19)

</details>

<details><summary><b>🇦🇺 Australia</b>: jump to a university (16)</summary>

[Adelaide University](professors/australia/adelaide-university/README.md) (14) · [Australian National University](professors/australia/australian-national-university/README.md) (12) · [Curtin University](professors/australia/curtin-university/README.md) (9) · [Griffith University](professors/australia/griffith-university/README.md) (21) · [La Trobe University](professors/australia/la-trobe-university/README.md) (14) · [Macquarie University](professors/australia/macquarie-university/README.md) (9) · [Monash University](professors/australia/monash-university/README.md) (15) · [Queensland University of Technology](professors/australia/queensland-university-of-technology/README.md) (14) · [Swinburne University of Technology](professors/australia/swinburne-university-of-technology/README.md) (13) · [University of Melbourne](professors/australia/university-of-melbourne/README.md) (20) · [University of New South Wales](professors/australia/university-of-new-south-wales/README.md) (20) · [University of Newcastle](professors/australia/university-of-newcastle/README.md) (13) · [University of Queensland](professors/australia/university-of-queensland/README.md) (19) · [University of Sydney](professors/australia/university-of-sydney/README.md) (15) · [University of Tasmania](professors/australia/university-of-tasmania/README.md) (12) · [University of Technology Sydney](professors/australia/university-of-technology-sydney/README.md) (22)

</details>

<details><summary><b>🇳🇿 New Zealand</b>: jump to a university (2)</summary>

[University of Auckland](professors/new-zealand/university-of-auckland/README.md) (14) · [Victoria University of Wellington](professors/new-zealand/victoria-university-of-wellington/README.md) (18)

</details>

<details><summary><b>🇫🇮 Finland</b>: jump to a university (5)</summary>

[Aalto University](professors/finland/aalto-university/README.md) (16) · [Tampere University](professors/finland/tampere-university/README.md) (15) · [University of Helsinki](professors/finland/university-of-helsinki/README.md) (14) · [University of Oulu](professors/finland/university-of-oulu/README.md) (13) · [University of Turku](professors/finland/university-of-turku/README.md) (12)

</details>

<details><summary><b>🇦🇪 United Arab Emirates</b>: jump to a university (1)</summary>

[Mohamed bin Zayed University of Artificial Intelligence](professors/uae/mohamed-bin-zayed-university-of-artificial-intelligence/README.md) (39)

</details>
<!-- AUTO:COUNTRIES:END -->

## 🧠 Browse by research area

<!-- AUTO:TOPICS:START -->
| Research area | Professors | Research area | Professors |
|---|:-:|---|:-:|
| [Large language models](topics/llm.md) | 2,058 | [Natural language processing](topics/nlp.md) | 1,421 |
| [Machine learning and deep learning](topics/machine-learning.md) | 954 | [Safety, fairness and interpretability](topics/safety-fairness.md) | 665 |
| [Vision-language and multimodal](topics/vision-language.md) | 665 | [Medical and health AI](topics/health-medical.md) | 542 |
| [AI agents and dialogue](topics/agents-dialogue.md) | 535 | [Generative AI](topics/generative-ai.md) | 426 |
| [Computer vision and video](topics/computer-vision.md) | 422 | [Security and privacy](topics/security-privacy.md) | 392 |
| [Information retrieval and knowledge graphs](topics/retrieval-knowledge.md) | 297 | [Code generation and software engineering](topics/code-software.md) | 267 |
| [Robotics and embodied AI](topics/robotics.md) | 216 | [Sentiment and affective computing](topics/affective-sentiment.md) | 156 |
| [AI for education](topics/education.md) | 151 | [Speech and audio](topics/speech-audio.md) | 148 |
| [Multilingual and low-resource languages](topics/multilingual.md) | 129 | [Legal, financial and scientific NLP](topics/legal-finance-science.md) | 71 |
<!-- AUTO:TOPICS:END -->

## ✅ Before you email a professor

This data was collected by an AI research agent between June and July 2026 and has **not** been checked by hand, person by person. Use it to find people, then confirm on their own page.

1. **Open their website first.** Check that they are still at the university and what they say about new students.
2. **Check any email marked ⚠️.** It came from a second search, or it is not on the university's usual domain.
3. **Read the notes when you see ℹ️.** The person may be on leave, retired, adjunct or moving.
4. **Read one or two recent papers** and say in your email why your work fits theirs.
5. **Write to a few people, one at a time.** Mass emails are easy to spot and usually ignored. Please do not use this list for bulk mail.

🟢 means "openings were mentioned when we looked", not "a position is open today". No icon means nothing was found, so it is still worth checking.

## 📊 Use the data

Every country has a `professors.csv` that opens in Excel or Google Sheets. On GitHub, the CSV page has its own search box. The full US file is too large for GitHub to display, so [the US page](professors/usa/README.md) also links smaller files by rank.

```python
import pandas as pd

url = "https://raw.githubusercontent.com/mahbubhimel/cs-phd-professor-search/main/professors/usa/professors.csv"
df = pd.read_csv(url)

# Professors who work on multimodal topics and mentioned PhD openings
match = df[df.research_focus.str.contains("multimodal", case=False, na=False) & (df.phd_openings == "signal")]
print(match[["professor", "university", "email"]])
```

For the full record (papers, funding, lab, sources), use `faculty.json` in each university folder.

## 🛠 Run the code yourself

The code uses Google's Gemini Deep Research agent to read university websites. You need Python 3.10+ and your own [Gemini API key](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/mahbubhimel/cs-phd-professor-search.git
cd cs-phd-professor-search
python3 -m venv .venv && source .venv/bin/activate     # Windows: python -m venv .venv, then .venv\Scripts\activate
pip install -r requirements.txt

# 1. See the exact prompt. Free, no key needed.
python pipeline/faculty_deep_research.py --region canada --field robotics --only ubc.ca --dry-run

# 2. Run one university for real.
export GEMINI_API_KEY="your-key"                       # Windows: set GEMINI_API_KEY=your-key
python pipeline/faculty_deep_research.py --region canada --field robotics --only ubc.ca
```

The result is a spreadsheet: `output/canada-robotics/professors.csv`.

| To change | Use | Choices |
|---|---|---|
| The field | `--field` | A name from [`pipeline/fields/`](pipeline/fields), or your own file from the Prompt Builder: `--field my-field.json`. Leave it out for NLP and LLMs |
| The country | `--region` | `usa`, `canada`, `australia`, `new-zealand`, `finland`, `uae` |
| The university | `--only` | Any part of its name or web address. Leave it out to run the whole country |

> **Deep Research is a paid, slow API.** One university can take many minutes. Start with one, check the cost in your Google account, then scale up.

**[Full guide: every script, adding a country, filling in missing emails, fixing errors →](pipeline/README.md)**

## 📁 What is in this repository

```text
professors/<country>/                 the hub
    README.md                         list of universities
    professors.csv                    spreadsheet for the whole country
    <university>/README.md            readable page
    <university>/faculty.json         full data (the only file you edit)
topics/                               professors by research area
PHD_OPENINGS.md                       signs of PhD openings
docs/                                 the website: professor table and Prompt Builder
pipeline/                             code that collects the data
    fields/<field>.json               topics, keywords, departments and venues
    regions/<country>/                prompt, university list and settings
scripts/                              code that builds the pages from the data
```

The numbers, tables and pages rebuild themselves through GitHub Actions whenever the data or a prompt changes.

## 🤝 Help keep it accurate

- **Something wrong?** [Report a correction](https://github.com/mahbubhimel/cs-phd-professor-search/issues/new?template=correction.yml).
- **Want a university added?** [Request it](https://github.com/mahbubhimel/cs-phd-professor-search/issues/new?template=new-university.yml), or run the pipeline and open a pull request. See [CONTRIBUTING.md](CONTRIBUTING.md).
- **Is your field missing?** Share your field file so others can use it. See [CONTRIBUTING.md](CONTRIBUTING.md#add-a-research-field).
- **Are you listed here and want your entry changed or removed?** [Tell us](https://github.com/mahbubhimel/cs-phd-professor-search/issues/new?template=removal.yml). No reason needed.

If this helped your search, a ⭐ helps other applicants find it.

## 📄 License

The code is under the [Apache License 2.0](LICENSE). The professor information comes from public university pages, personal websites and scholarly profiles. This project is not affiliated with any university listed.
