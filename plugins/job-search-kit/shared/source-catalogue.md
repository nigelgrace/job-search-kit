# Source catalogue (setup only)

Sources tested on 10 November 2026 with live searches in a UK city for each sector. All work **without signing in** unless noted. Sites change, so **always test a source before adding it** (`sources-setup.md`). `job-search` never reads this file: everything a run needs is copied into the source's block in the user's Preferences doc.

In address patterns: `{kw}` is the keyword URL-encoded (spaces as `+` or `%20`), `{kw-slug}` is the keyword in lower case with spaces as hyphens and other punctuation removed, `{town}` and `{town-slug}` likewise. For keywords containing `&` (such as "R&D"), slugs are unreliable, so use a spelled-out keyword for slug sites ("research and development").

Selectors marked * were confirmed in testing. For the others, confirm during the setup test and save whatever works.

## General sources

### Works anywhere (no desktop app needed)

| Source | Type | Best for | How to search | How to read results | Filters work | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| Indeed | connector | All sectors and levels | Indeed connector `search_jobs(search, location, country_code)`; add `job_type` only for Permanent-only (`fulltime`) or Contract-only (`contract`). `get_job_details` for the full advert. | Returned as a list | Yes | About 10 results per search, no paging. Salary usually missing in search results. Specific titles can return nothing, so use broad keywords. Keep apply links exactly as returned. |
| Reed | web fetch | All sectors; strong in finance, office, sales and admin | `https://www.reed.co.uk/jobs/{kw-slug}-jobs-in-{town-slug}` | Web fetch with the filter prompt | Yes | Salary, posted date and job links. 10-mile default radius. |
| Work Hub (gov.uk) | web fetch | All sectors; public sector; entry to mid level | `https://www.jobs.service.gov.uk/jobs/search?keywords={kw}&location={town}` | Web fetch with the filter prompt | Loose | The government job site that replaced Find a Job. Salary and posted date. Keyword matching is loose, so filter in Claude. |
| ZipRecruiter | connector | General | ZipRecruiter connector `search_jobs` | Returned as a list | Check at setup | **Not pre-tested.** May be mainly US jobs. Add only if the test returns jobs in the user's country. |

### Needs the Claude desktop app (built-in browser)

| Source | Best for | How to search | Card selector | Filters work | Notes |
| --- | --- | --- | --- | --- | --- |
| Totaljobs | All sectors | `https://www.totaljobs.com/jobs/{kw-slug}/in-{town-slug}` | `article` * | Yes | Salary and posting age. Web fetch doesn't work. |
| CV-Library | All sectors; regional and mid-level roles | `https://www.cv-library.co.uk/{kw-slug}-jobs-in-{town-slug}` | `article, li.results__item, [class*="job-search"]` then link fallback `a[href*="/job/"]` * | Yes | Has a miles-radius filter on the page. |
| LinkedIn | Professional, managerial and senior roles | `https://www.linkedin.com/jobs/search?keywords={kw}&location={town}%2C%20England%2C%20United%20Kingdom&f_TPR=r604800` (`r604800` = past week, `r2592000` = past month; adjust the region and country to the user's) | `.base-search-card` * | Yes | Works signed out: 60 public results on page 1. **First page only.** Opening a full advert may ask for sign-in. **Terms note (show when adding):** "LinkedIn's terms don't allow automated tools. Used signed out, your account isn't involved. I'll read only the first page of results per search." Sign-in is optional and carries the warning in `sources-setup.md`. |
| Adzuna | All sectors; pulls in jobs from many other sites | `https://www.adzuna.co.uk/jobs/search?q={kw}&w={town}` | `article, [data-aid]` * | Yes | Salary shown. **First page only.** **Terms note (show when adding):** "Adzuna asks automated tools not to crawl its site, so I'll use it lightly: first page only." Many listings duplicate other sites, so de-duplication matters. |
| Arbeitnow | Tech and startups; London and remote; visa sponsorship | `https://www.arbeitnow.co.uk/?search={kw}&tags=&sort_by=null&date_posted=all&page=1` | link fallback `a[href*="/jobs/companies/"]` * | Keyword only | Few non-tech roles. Put the town in the keyword. Never use its API: it ignores search terms and returns a huge unfiltered list. |

## Specialist sources

Offer only those matching the user's sectors.

| Source | Type | Best for | How to search | Reading | Filters work | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| eFinancialCareers | browser | Finance, banking, accountancy, risk, compliance, financial crime | `https://www.efinancialcareers.co.uk/jobs/{kw-slug}/in-{town-slug}` | Selector `article, efc-job-card, [class*="job-card"], [class*="search-card"], [data-job-id]` | Yes | Salary is often just "Competitive". |
| CWJobs | browser | IT and technology | `https://www.cwjobs.co.uk/jobs/{kw-slug}/in-{town-slug}` (add `?salary={min}&salarytypeid=1` for a minimum salary) | Selector `article` * | Yes | Same family and layout as Totaljobs. |
| Caterer.com | browser | Hospitality and catering | `https://www.caterer.com/jobs/{kw-slug}/in-{town-slug}` | Selector `article` * | Yes | Same family as Totaljobs. Salary shown. |
| NHS Jobs | browser | Healthcare, including NHS finance, admin and management | `https://www.jobs.nhs.uk/candidate/search/results?keyword={kw}&location={town}` | Selector `li[data-test="search-result"], li.nhsuk-list-panel, li[class*="result"]` | Loose | Unrelated roles appear, so filter in Claude. |
| jobs.ac.uk | web fetch | Universities and research, including professional services (finance, HR, IT) | `https://www.jobs.ac.uk/search/?keywords={kw}` | Web fetch with the filter prompt | Keyword only | Don't add `location` or `distance` to the address (location is ignored and distance can cause an error). Filter by location in Claude. |
| CharityJob | web fetch | Charity and not-for-profit | `https://www.charityjob.co.uk/jobs?keywords={kw}&location={town}&radius=20` | Web fetch with the filter prompt | Loose | Many remote roles. |
| TES | web fetch | Teaching and education | `https://www.tes.com/jobs/search?keywords={kw}` | Web fetch with the filter prompt | Keyword only | Results are nationwide. Filter by location in Claude and read 2 pages at most. |

## Which sources suit which sectors

| User's sector | Offer | Leave out unless asked |
| --- | --- | --- |
| Finance and accountancy | General sources; eFinancialCareers; optionally jobs.ac.uk and CharityJob (both list finance roles) | Arbeitnow, CWJobs, Caterer, TES, NHS Jobs |
| IT and technology | General sources; CWJobs; Arbeitnow | Caterer, TES |
| Healthcare | General sources; NHS Jobs | Arbeitnow, CWJobs, Caterer, eFinancialCareers |
| Education | General sources; TES; jobs.ac.uk | Arbeitnow, CWJobs, Caterer, eFinancialCareers |
| Higher education and research | General sources; jobs.ac.uk | Caterer |
| Charity and not-for-profit | General sources; CharityJob | Arbeitnow, CWJobs, Caterer |
| Hospitality | General sources; Caterer.com | Arbeitnow, CWJobs, eFinancialCareers, jobs.ac.uk |
| Public sector | General sources (Work Hub first); mention Civil Service Jobs by hand | Arbeitnow, Caterer |
| Anything else | General sources, then look up 2 or 3 specialist boards (see `sources-setup.md`) | Specialist boards for other fields |

"General sources" always excludes Arbeitnow for non-tech users. Support roles follow the user's function, not their employer's sector: a finance manager at a hospital is a finance user who may also want NHS Jobs.

## Not usable

- **Civil Service Jobs**: every search starts with a "confirm you're a real person" check, which Claude must not complete. Tell civil-service users to check that site by hand.
- **Guardian Jobs**: closed in 2026.
- **Dice**: US technology jobs only.
- Any site whose only access is an API that needs a key or account.
