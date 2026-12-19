"""Link storage hub (Step 8): URL safety, per-user isolation, limits, categories, ordering."""
import pytest

from backend.app.repositories import link_repository as repo
from backend.app.repositories.errors import NotFoundError, ValidationError
from backend.app.services import link_service as ls


@pytest.mark.parametrize("text,expected", [
    ("https://www.fidelity.com", "https://www.fidelity.com"),
    ("  vanguard.com  ", "https://vanguard.com"),
    ("http://localhost.example.org/path?q=1", "http://localhost.example.org/path?q=1"),
    ("www.ally.com/savings", "https://www.ally.com/savings"),
    ("my.bank.com:8443/login", "https://my.bank.com:8443/login"),
])
def test_good_addresses_are_normalised(text, expected):
    assert ls.normalize_url(text) == expected


@pytest.mark.parametrize("bad", [
    "", "   ", None, 5, "javascript:alert(1)", "JAVASCRIPT:alert(1)", "data:text/html,<script>1</script>", "file:///etc/passwd",
    "ftp://files.example.com", "mailto:a@b.com", "https://user:pass@bank.com", "https://nodot", "http://", "https://",
    "bank com", "https://bank.com/a b", "https://" + "a" * 2100 + ".com", "vbscript:msgbox(1)", "//evil.com", "https:///x.com",
])
def test_unsafe_or_malformed_addresses_are_refused(bad):
    with pytest.raises(ValidationError):
        ls.normalize_url(bad)


def test_add_list_update_delete_roundtrip(db, alice):
    a = ls.add_link(db, alice.id, name="Fidelity 401k", url="fidelity.com", category="retirement", notes="work login")
    b = ls.add_link(db, alice.id, name="Ally savings", url="https://www.ally.com", category="bank")
    assert a.url == "https://fidelity.com" and a.category_label == "Retirement (401k, IRA)" and a.host == "fidelity.com"
    assert [l.name for l in ls.list_links(db, alice.id)] == ["Ally savings", "Fidelity 401k"]          # by category, then name
    ls.update_link(db, alice.id, a.id, name="Fidelity NetBenefits", url="netbenefits.fidelity.com", notes="")
    got = {l.id: l for l in ls.list_links(db, alice.id)}[a.id]
    assert got.name == "Fidelity NetBenefits" and got.url == "https://netbenefits.fidelity.com" and got.notes == ""
    ls.delete_link(db, alice.id, b.id)
    assert [l.id for l in ls.list_links(db, alice.id)] == [a.id]
    assert ls.by_category(ls.list_links(db, alice.id)) == {"retirement": [got]}


def test_validation_of_name_category_and_notes(db, alice):
    with pytest.raises(ValidationError):
        ls.add_link(db, alice.id, name="", url="a.com")
    with pytest.raises(ValidationError):
        ls.add_link(db, alice.id, name="x" * 81, url="a.com")
    with pytest.raises(ValidationError):
        ls.add_link(db, alice.id, name="ok", url="a.com", category="crypto-casino")
    with pytest.raises(ValidationError):
        ls.add_link(db, alice.id, name="ok", url="a.com", notes="n" * 301)
    with pytest.raises(ValidationError):
        repo.add_link(db, alice.id, name="ok", url="https://a.com", user_id=99)          # ownership can't be set by the caller
    assert ls.list_links(db, alice.id) == []


def test_users_cannot_see_change_or_delete_each_others_links(db, alice, bob):
    mine = ls.add_link(db, alice.id, name="Mine", url="mybank.com")
    assert ls.list_links(db, bob.id) == []
    for act in (lambda: ls.update_link(db, bob.id, mine.id, name="Hacked"), lambda: ls.delete_link(db, bob.id, mine.id),
                lambda: repo.get_link(db, bob.id, mine.id)):
        with pytest.raises(NotFoundError):
            act()
    assert ls.list_links(db, alice.id)[0].name == "Mine"
    with pytest.raises(NotFoundError):
        ls.delete_link(db, alice.id, 99999)


def test_per_user_limit(db, alice, bob):
    for i in range(repo.MAX_LINKS_PER_USER):
        ls.add_link(db, alice.id, name=f"L{i}", url=f"site{i}.com")
    with pytest.raises(ValidationError, match="up to 100"):
        ls.add_link(db, alice.id, name="one more", url="extra.com")
    ls.add_link(db, bob.id, name="Bob's own", url="bob.com")                              # the limit is per user


def test_links_are_removed_with_the_user(db, alice):
    from backend.app.models.portfolio import ResourceLink
    ls.add_link(db, alice.id, name="x", url="x.com")
    db.delete(alice)
    db.flush()
    assert db.query(ResourceLink).count() == 0
