from tests.conftest import as_user


def cards_of(client, machine, user="sagar", **params):
    r = client.get(f"/machines/{machine}/cards", headers=as_user(user), params=params)
    assert r.status_code == 200
    return r.json()


def test_requests_without_identity_are_rejected(client):
    assert client.get("/machines").status_code == 401
    assert client.get("/machines", headers=as_user("nobody")).status_code == 401


def test_users_list_is_public_for_the_role_switcher(client):
    assert len(client.get("/users").json()) == 5


def test_machine_cards_filtered_by_type_with_success_counts(client):
    fixes = cards_of(client, "CNC-03", type="fix")
    assert len(fixes) == 1
    card = fixes[0]
    assert card["status"] == "verified" and card["verified_by_name"] == "Anil Kulkarni"
    assert (card["worked"], card["uses"]) == (0, 0)
    assert card["has_sample_feedback"] is False  # no invented success counts
    assert len(cards_of(client, "CNC-03")) == 3


def test_unknown_machine_is_404(client):
    r = client.get("/machines/NOPE/cards", headers=as_user("sagar"))
    assert r.status_code == 404


def test_technician_cannot_approve(client):
    draft = next(c for c in cards_of(client, "CNC-03") if c["status"] == "draft")
    r = client.post(f"/cards/{draft['id']}/approve", headers=as_user("sagar"), json={})
    assert r.status_code == 403


def test_supervisor_approves_draft_and_card_turns_verified(client):
    draft = next(c for c in cards_of(client, "CNC-03") if c["status"] == "draft")
    # the seeded tuning draft has no safety steps -> blocked until hazard-free is confirmed
    r = client.post(f"/cards/{draft['id']}/approve", headers=as_user("anil"), json={})
    assert r.status_code == 422
    r = client.post(
        f"/cards/{draft['id']}/approve",
        headers=as_user("anil"),
        json={"no_hazard_confirmed": True},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "verified" and r.json()["verified_by_name"] == "Anil Kulkarni"
    # approving twice is refused
    again = client.post(f"/cards/{draft['id']}/approve", headers=as_user("anil"), json={})
    assert again.status_code == 422


def test_feedback_only_on_verified_cards_and_counts_update(client):
    verified = cards_of(client, "HYD-02")[0]
    r = client.post(
        f"/cards/{verified['id']}/feedback", headers=as_user("sagar"), json={"worked": True}
    )
    assert r.status_code == 204
    after = client.get(f"/cards/{verified['id']}", headers=as_user("sagar")).json()
    assert (after["worked"], after["uses"]) == (1, 1)

    draft = next(c for c in cards_of(client, "CNC-03") if c["status"] == "draft")
    r = client.post(
        f"/cards/{draft['id']}/feedback", headers=as_user("sagar"), json={"worked": True}
    )
    assert r.status_code == 422


def test_risk_table_is_role_protected_and_ranks_red_first(client):
    assert client.get("/risk", headers=as_user("sagar")).status_code == 403
    rows = client.get("/risk", headers=as_user("owner")).json()
    levels = {r["machine_id"]: r["level"] for r in rows}
    # CNC-07: only Ramesh (leaving). CNC-03: Ramesh+Vijay. INJ-01: only Vijay. PKG-05: only Vijay.
    assert levels == {
        "CNC-07": "red",
        "PKG-05": "amber",
        "INJ-01": "amber",
        "HYD-02": "amber",
        "CNC-03": "green",
    }
    assert rows[0]["machine_id"] == "CNC-07"


# ---- card photos, editing, discarding, global search ----
from tests.conftest import as_user as _u  # noqa: E402

DRAFT_BODY = {
    "type": "fix",
    "title": "शीर्षक",
    "title_en": "Title",
    "language": "hi-IN",
    "safety": ["isolate"],
    "steps": [{"text": "a", "text_en": "a", "quote": "a"}],
}


def _draft(client) -> str:
    sid = client.post(
        "/sessions", headers=_u("ramesh"), json={"machine_id": "CNC-03", "card_type": "fix"}
    ).json()["id"]
    client.post(f"/sessions/{sid}/answer", headers=_u("ramesh"), json={"text": "बताया"})
    return client.post(f"/sessions/{sid}/finish", headers=_u("ramesh")).json()["card_id"]


def test_expert_can_add_step_photo_to_their_card_others_cannot(client):
    cid = _draft(client)
    url = client.post(
        f"/cards/{cid}/photo-url", headers=_u("ramesh"), json={"content_type": "image/png"}
    )
    key = url.json()["key"]
    assert key.startswith(f"cardphotos/{cid}/")
    assert (
        client.post(
            f"/cards/{cid}/photos", headers=_u("ramesh"), json={"key": key, "step": 0}
        ).status_code
        == 204
    )
    media = client.get(f"/cards/{cid}/media", headers=_u("sagar")).json()
    assert media["photos"][0]["step"] == 0
    # a different technician may not change the card's photos
    assert client.post(f"/cards/{cid}/photo-url", headers=_u("sagar"), json={}).status_code == 403
    # a step that does not exist is refused
    assert client.post(
        f"/cards/{cid}/photos", headers=_u("ramesh"), json={"key": key + "x", "step": 9}
    ).status_code in (422,)
    # a supervisor can remove it
    assert (
        client.delete(f"/cards/{cid}/photos", params={"key": key}, headers=_u("anil")).status_code
        == 204
    )
    assert client.get(f"/cards/{cid}/media", headers=_u("sagar")).json()["photos"] == []


def test_draft_can_be_edited_then_is_frozen_once_verified(client):
    cid = _draft(client)
    edited = {**DRAFT_BODY, "title": "सुधारा हुआ", "safety": ["isolate", "lock"]}
    r = client.patch(f"/cards/{cid}", headers=_u("anil"), json=edited)
    assert r.status_code == 200 and r.json()["body"]["safety"] == ["isolate", "lock"]
    assert client.patch(f"/cards/{cid}", headers=_u("sagar"), json=edited).status_code == 403
    client.post(f"/cards/{cid}/approve", headers=_u("anil"), json={})
    assert client.patch(f"/cards/{cid}", headers=_u("anil"), json=edited).status_code == 422
    assert client.delete(f"/cards/{cid}", headers=_u("anil")).status_code == 422


def test_discarding_a_draft(client):
    cid = _draft(client)
    assert client.delete(f"/cards/{cid}", headers=_u("sagar")).status_code == 403
    assert client.delete(f"/cards/{cid}", headers=_u("ramesh")).status_code == 204
    assert client.get(f"/cards/{cid}", headers=_u("ramesh")).status_code == 404


def test_global_search_covers_all_machines_and_only_verified(client):
    verified = client.get("/cards?status=verified", headers=_u("anil")).json()
    client.pipeline.rank_result = [verified[0]["id"]]
    found = client.post("/search", headers=_u("sagar"), json={"query": "alarm"}).json()
    assert [c["id"] for c in found] == [verified[0]["id"]] and found[0]["status"] == "verified"
    assert len({c["machine"] for c in client.pipeline.rank_candidates}) > 1
    assert client.post("/search", headers=_u("sagar"), json={"query": " "}).json() == []
