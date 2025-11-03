# HackerNews API Acceptance Test Suite
Automated acceptance and reliability tests for the [HackerNews Public API](https://github.com/HackerNews/API), implemented in Python with pytest. This suite validates endpoint correctness, schema integrity, and performance while documenting reproducible API inconsistencies and REST contract violations. It is fully fixture-based and CI/CD ready.

The suite covers:
- Retrieval of top stories
- Story and comment validation
- Schema and field integrity
- Edge and negative testing
- Data accuracy and caching behavior
- Known bugs tracked via xfail for transparency

Requirements: Python 3.8+, pip, and internet access for API calls.

Setup:
1. Clone the repository  
   `git clone https://github.com/sunilvasg-pymk/hackernews-api-test.git && cd hackernews-api-test`
2. Create and activate a virtual environment  
   python -m venv venv
   source venv/bin/activate # macOS/Linux


3. Install dependencies  
`pip install -r requirements.txt`

Running tests:  
- Run full suite: `pytest -v`  
- Run only known bug tests: `pytest -v -k "TestKnownBugs"`  
- Generate HTML report: `pytest --html=report.html --self-contained-html`

Test organization:
- **TestTopStoriesAPI** – validates `/topstories.json` structure, size, and response time  
- **TestItemAndStoryAPI** – checks story item fields (`id`, `title`, `type`, `by`)  
- **TestCommentRelationships** – validates parent–child comment links and detects duplicates  
- **TestEdgeCases** – covers invalid IDs, deleted/dead stories, missing comments, and latency  
- **TestDataIntegrityAndHeaders** – checks caching headers and schema consistency  
- **TestKnownBugs** – contains reproducible HackerNews API defects, marked with `@pytest.mark.xfail` to document failures without breaking CI

Fixture design:
- `session` – creates a reusable `requests.Session()` shared across all tests  
- `top_stories` – retrieves the cached list of top story IDs  
- `get_item` – callable fixture that fetches `/item/{id}.json` for stories or comments  
These fixtures enable clean dependency injection, faster runs, and easy mocking in CI pipelines.

Bugs discovered during testing:
Three confirmed defects were observed and captured as xfail tests:
1. **Invalid item ID returns `200 OK` with `null` instead of `404 Not Found`.**  
*Detected by:* `TestKnownBugs.test_invalid_item_returns_200_instead_of_404`  
*Impact:* Violates REST semantics; clients can’t distinguish missing vs. empty resources.
2. **Incorrect `descendants` count on stories.**  
*Detected by:* `TestKnownBugs.test_story_descendants_count_mismatch`  
*Impact:* Overstates comment totals, affecting analytics or pagination.
3. **Stories marked as type=story missing `url` field.**  
*Detected by:* `TestKnownBugs.test_story_missing_url_field`  
*Impact:* Clients relying on valid links may render incomplete posts.

Additional observed issues:
- Deleted or dead stories sometimes appear in `/topstories.json`.  
- Some stories missing required fields (`title`, `by`).  
- Invalid or null parent references in comments.  
- Missing `Cache-Control` headers reduce CDN efficiency.  
- Rare duplicate comment IDs across multiple stories.

All confirmed bugs are tracked in the `TestKnownBugs` class using `@pytest.mark.xfail`, meaning they are expected to fail. This approach documents real-world defects without causing the build to fail, ensuring visibility and reliability in continuous integration.

Sample output:
(venv) sunilgummadam@Sunils-MacBook-Air hackernews-api-test % pytest test_hackernews_api.py       
================================================= test session starts ==================================================
platform darwin -- Python 3.13.9, pytest-7.4.3, pluggy-1.6.0
rootdir: /Users/sunilgummadam/Desktop/hackernews-api-test
plugins: html-4.1.1, metadata-3.1.1
collected 16 items                                                                                                     

test_hackernews_api.py .............xxx                                                                          [100%]

============================================ 13 passed, 3 xfailed in 17.11s ===========================


Insights summary:
The HackerNews API is stable and performant but exhibits reproducible REST and data-integrity inconsistencies. The suite captures both functionality and reliability gaps while maintaining a fully passing build. Using xfail ensures bug visibility without false negatives in CI pipelines.

Dependencies:
- `pytest` – framework for running tests  
- `requests` – HTTP client for API calls  
- `pytest-html` (optional) – HTML reporting  

Install manually if needed:  
`pip install pytest requests pytest-html`

Future improvements:
- Extend coverage to `/newstories`, `/beststories`, and `/user/{id}` endpoints  
- Integrate with GitHub Actions for CI/CD  
- Mock API responses for offline testing  
- Add load/performance benchmarks  
- Auto-generate bug summaries from xfail results

License: MIT License © 2025  
Contact: For questions or issues, open a GitHub issue or contact **@sunilvasg-pymk**

