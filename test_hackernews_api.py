import pytest
import requests
from typing import List, Dict, Optional

BASE_URL = "https://hacker-news.firebaseio.com/v0"

# --------------------------------------------------------------------------------
# 🧩 Shared Fixtures
# --------------------------------------------------------------------------------

@pytest.fixture(scope="session")
def session():
    """Shared HTTP session for all tests."""
    session = requests.Session()
    yield session
    session.close()


@pytest.fixture(scope="session")
def top_stories(session) -> List[int]:
    """Fixture: fetch list of top story IDs."""
    response = session.get(f"{BASE_URL}/topstories.json", timeout=5)
    response.raise_for_status()
    return response.json()


@pytest.fixture
def get_item(session):
    """Fixture: returns a callable to fetch item details by ID."""
    def _get_item(item_id: int) -> Optional[Dict]:
        response = session.get(f"{BASE_URL}/item/{item_id}.json", timeout=5)
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return response.json()
    return _get_item


# --------------------------------------------------------------------------------
# 1️⃣  Top Stories API Tests
# --------------------------------------------------------------------------------
class TestTopStoriesAPI:
    """Validations for /topstories.json endpoint."""

    def test_fetch_top_stories_returns_list_of_ids(self, top_stories):
        assert isinstance(top_stories, list)
        assert len(top_stories) > 0
        assert all(isinstance(i, int) for i in top_stories)

    def test_top_stories_list_is_unique_and_within_limit(self, top_stories):
        assert len(top_stories) == len(set(top_stories))
        assert len(top_stories) <= 500

    def test_top_stories_response_time_under_5_seconds(self, session):
        import time
        start = time.time()
        session.get(f"{BASE_URL}/topstories.json", timeout=5)
        elapsed = time.time() - start
        assert elapsed < 5, f"Response time {elapsed:.2f}s exceeds 5s limit"


# --------------------------------------------------------------------------------
# 2️⃣  Item / Story Validation Tests
# --------------------------------------------------------------------------------
class TestItemAndStoryAPI:
    """Validations for story objects fetched from /item/{id}.json."""

    def test_get_top_story_contains_mandatory_fields(self, top_stories, get_item):
        story = get_item(top_stories[0])
        assert story is not None
        assert story["type"] == "story"
        for field in ["id", "title", "type"]:
            assert field in story

    def test_get_story_author_and_title_exist_unless_deleted(self, top_stories, get_item):
        story = get_item(top_stories[0])
        if not story.get("deleted"):
            assert "by" in story and "title" in story


# --------------------------------------------------------------------------------
# 3️⃣  Comment Relationship Tests
# --------------------------------------------------------------------------------
class TestCommentRelationships:
    """Validations for comments, parent–child links, and integrity."""

    def test_fetch_first_comment_for_top_story(self, top_stories, get_item):
        story = get_item(top_stories[0])
        if not story.get("kids"):
            pytest.skip("No comments found for this story")
        first_comment = get_item(story["kids"][0])
        assert first_comment is not None
        assert first_comment["type"] == "comment"
        assert first_comment["parent"] == story["id"]

    def test_comment_parent_exists(self, top_stories, get_item):
        for sid in top_stories[:20]:
            story = get_item(sid)
            if not story or not story.get("kids"):
                continue
            comment = get_item(story["kids"][0])
            if comment:
                parent = get_item(comment.get("parent"))
                if parent is None:
                    pytest.fail(
                        f"BUG: Comment {comment['id']} references non-existent parent {comment.get('parent')}"
                    )

    def test_duplicate_comment_ids_across_stories(self, top_stories, get_item):
        """Bug: Duplicate comment IDs found across stories."""
        seen = {}
        duplicates = []
        for sid in top_stories[:30]:
            story = get_item(sid)
            if not story or not story.get("kids"):
                continue
            for cid in story["kids"]:
                if cid in seen and seen[cid] != sid:
                    duplicates.append((cid, seen[cid], sid))
                else:
                    seen[cid] = sid
        if duplicates:
            pytest.fail(f"BUG: Duplicate comment IDs across stories: {duplicates}")


# --------------------------------------------------------------------------------
# 4️⃣  Edge & Negative Scenario Tests
# --------------------------------------------------------------------------------
class TestEdgeCases:
    """Edge and error condition validations."""

    def test_deleted_or_dead_stories_in_top_stories(self, top_stories, get_item):
        bad = []
        for sid in top_stories[:50]:
            story = get_item(sid)
            if story and (story.get("deleted") or story.get("dead")):
                bad.append(sid)
        if bad:
            pytest.fail(f"BUG: Deleted/dead stories in topstories: {bad}")

    def test_story_without_comments_is_handled_gracefully(self, top_stories, get_item):
        for sid in top_stories[:50]:
            story = get_item(sid)
            if story and not story.get("kids"):
                assert story.get("kids") in (None, []), "Story without comments handled correctly"
                return
        pytest.skip("No story without comments found in inspected sample")

    def test_response_time_for_item_under_5_seconds(self, top_stories, get_item):
        import time
        start = time.time()
        get_item(top_stories[0])
        elapsed = time.time() - start
        assert elapsed < 5, f"Item API took {elapsed:.2f}s, exceeds limit"


# --------------------------------------------------------------------------------
# 5️⃣  Additional Data Integrity & Header Tests
# --------------------------------------------------------------------------------
class TestDataIntegrityAndHeaders:
    """Validations for caching, missing fields, and schema consistency."""

    def test_missing_cache_control_header_in_responses(self, session):
        resp = session.get(f"{BASE_URL}/topstories.json")
        if "Cache-Control" not in resp.headers:
            pytest.fail("BUG: Missing 'Cache-Control' header in topstories response")

    def test_missing_required_fields_in_stories(self, top_stories, get_item):
        broken = []
        for sid in top_stories[:50]:
            story = get_item(sid)
            if story and story.get("type") == "story":
                if "title" not in story or "by" not in story:
                    broken.append(sid)
        if broken:
            pytest.fail(f"BUG: Stories missing title/by fields: {broken}")


# --------------------------------------------------------------------------------
# 🚨 6️⃣  Known Bugs & API Inconsistencies (Expected Failures)
# --------------------------------------------------------------------------------
class TestKnownBugs:
    """Tests that document confirmed bugs in the HackerNews API.
    These are intentionally marked as expected failures (xfail) to document reproducible issues.
    """

    @pytest.mark.xfail(reason="API returns 200 OK with 'null' instead of 404 for invalid item IDs.")
    def test_invalid_item_returns_200_instead_of_404(self, session):
        """BUG: API returns 200 OK + null instead of proper 404."""
        invalid_id = 999_999_999_999
        resp = session.get(f"{BASE_URL}/item/{invalid_id}.json", timeout=5)
        if resp.status_code == 200 and resp.text.strip() == "null":
            pytest.fail("BUG: Invalid item returns 200 with 'null' instead of 404")

    @pytest.mark.xfail(reason="'descendants' count often does not match real comment count.")
    def test_story_descendants_count_mismatch(self, top_stories, get_item):
        """BUG: descendants count misreports actual comment totals."""
        for sid in top_stories[:10]:
            story = get_item(sid)
            if not story or "descendants" not in story or not story.get("kids"):
                continue
            reported = story["descendants"]
            found = len(story["kids"])
            if abs(reported - found) > 10:
                pytest.fail(
                    f"BUG: Story {sid} reports {reported} descendants but has {found} top-level comments."
                )

    @pytest.mark.xfail(reason="Some stories marked as 'story' lack a 'url' field.")
    def test_story_missing_url_field(self, top_stories, get_item):
        """BUG: Some stories of type='story' are missing URL."""
        missing_url = []
        for sid in top_stories[:50]:
            story = get_item(sid)
            if (
                story
                and story.get("type") == "story"
                and "url" not in story
                and "Ask HN" not in story.get("title", "")
            ):
                missing_url.append(sid)
        if missing_url:
            pytest.fail(f"BUG: Stories missing 'url': {missing_url}")