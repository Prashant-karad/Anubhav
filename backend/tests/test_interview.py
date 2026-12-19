from app.schemas import InterviewTurn
from tests.conftest import as_user

RAMESH = as_user("ramesh")


def new_session(client, user=RAMESH, machine="CNC-03", card_type="fix") -> dict:
    r = client.post("/sessions", headers=user, json={"machine_id": machine, "card_type": card_type})
    assert r.status_code == 201, r.text
    return r.json()


def test_text_interview_asks_until_ai_says_complete_then_builds_draft_card(client):
    client.pipeline.turns = [
        InterviewTurn(complete=False, next_question="आपने सबसे पहले क्या देखा?", item="how_known"),
        InterviewTurn(complete=False, next_question="फिल्टर पहले क्यों जाँचा?", item="cause"),
        InterviewTurn(complete=True),
    ]
    s = new_session(client)
    sid = s["id"]

    r = client.post(f"/sessions/{sid}/answer", headers=RAMESH, json={"text": "अलार्म आया"})
    assert r.json()["question"] == "आपने सबसे पहले क्या देखा?" and not r.json()["complete"]
    r = client.post(f"/sessions/{sid}/answer", headers=RAMESH, json={"text": "ड्राइव गरम था"})
    assert r.json()["question"] == "फिल्टर पहले क्यों जाँचा?"  # more than 3 questions allowed
    r = client.post(f"/sessions/{sid}/answer", headers=RAMESH, json={"text": "हवा की समस्या"})
    assert r.json()["complete"] is True and r.json()["question"] is None

    done = client.post(f"/sessions/{sid}/finish", headers=RAMESH)
    assert done.status_code == 200
    card = client.get(f"/cards/{done.json()['card_id']}", headers=RAMESH).json()
    assert card["status"] == "draft" and card["expert_name"] == "Ramesh Patil"
    assert card["language"] == "hi-IN"
    # the AI's own questions are passed as context, labelled so they are not mistaken for facts
    assert "Question: आपने सबसे पहले क्या देखा?" in client.pipeline.built_from
    assert "Expert: अलार्म आया" in client.pipeline.built_from


def test_audio_answer_is_processed_in_the_background_and_polled(client):
    client.pipeline.turns = [InterviewTurn(complete=False, next_question="क्यों?", item="safety")]
    sid = new_session(client)["id"]

    up = client.post(f"/sessions/{sid}/upload-url", headers=RAMESH, json={}).json()
    assert up["key"].startswith(f"audio/{sid}/") and up["url"].startswith("https://")

    r = client.post(f"/sessions/{sid}/answer", headers=RAMESH, json={"audio_key": up["key"]})
    assert r.json()["status"] == "processing"
    # still running: polling again changes nothing and returns at once
    assert client.get(f"/sessions/{sid}", headers=RAMESH).json()["status"] == "processing"
    # cannot send another answer while one is processing
    again = client.post(f"/sessions/{sid}/answer", headers=RAMESH, json={"text": "x"})
    assert again.status_code == 422

    (job,) = client.asr.started
    client.asr.finish_job(job, "फिल्टर जाम था", language="mr-IN")
    done = client.get(f"/sessions/{sid}", headers=RAMESH).json()
    assert done["status"] == "awaiting_answer" and done["question"] == "क्यों?"
    assert done["language"] == "mr-IN"
    assert done["turns"][0] == {"who": "expert", "text": "फिल्टर जाम था"}


def test_failed_transcription_is_reported_not_crashed(client):
    sid = new_session(client)["id"]
    key = client.post(f"/sessions/{sid}/upload-url", headers=RAMESH, json={}).json()["key"]
    client.post(f"/sessions/{sid}/answer", headers=RAMESH, json={"audio_key": key})
    (job,) = client.asr.started
    client.asr.fail_job(job)
    r = client.get(f"/sessions/{sid}", headers=RAMESH).json()
    assert r["status"] == "failed" and r["error"] == "bad audio"


def test_audio_key_from_another_session_is_rejected(client):
    a, b = new_session(client)["id"], new_session(client)["id"]
    key_a = client.post(f"/sessions/{a}/upload-url", headers=RAMESH, json={}).json()["key"]
    r = client.post(f"/sessions/{b}/answer", headers=RAMESH, json={"audio_key": key_a})
    assert r.status_code == 422


def test_sessions_are_private_to_their_expert(client):
    sid = new_session(client)["id"]
    assert client.get(f"/sessions/{sid}", headers=as_user("vijay")).status_code == 403
    assert client.get("/sessions/not-a-uuid", headers=RAMESH).status_code == 404


def test_input_validation(client):
    sid = new_session(client)["id"]
    bad_type = client.post(
        f"/sessions/{sid}/upload-url", headers=RAMESH, json={"content_type": "text/html"}
    )
    assert bad_type.status_code == 422
    both = client.post(f"/sessions/{sid}/answer", headers=RAMESH, json={})
    assert both.status_code == 422
    nothing_recorded = client.post(f"/sessions/{sid}/finish", headers=RAMESH)
    assert nothing_recorded.status_code == 422
    r = client.post("/sessions", headers=RAMESH, json={"machine_id": "CNC-03", "card_type": "x"})
    assert r.status_code == 422
    r = client.post("/sessions", headers=RAMESH, json={"machine_id": "NOPE", "card_type": "fix"})
    assert r.status_code == 404


def test_search_offers_only_verified_cards_to_the_ranker(client):
    client.pipeline.rank_result = ["some-id"]
    r = client.post(
        "/machines/CNC-03/search", headers=as_user("sagar"), json={"query": "spindle alarm garam"}
    )
    assert r.json() == ["some-id"]
    titles = {c["title_en"] for c in client.pipeline.rank_candidates}
    assert "Raise coolant pressure in summer" not in titles  # draft card excluded
    assert "Spindle drive overheat alarm: clean the cabinet filter" in titles
    assert (
        client.post(
            "/machines/CNC-03/search", headers=as_user("sagar"), json={"query": "  "}
        ).json()
        == []
    )


def test_progress_is_reported_with_the_session(client):
    client.pipeline.turns = [
        InterviewTurn(complete=False, missing=["a", "b"], next_question="क्यों?", item="safety")
    ]
    sid = new_session(client)["id"]
    first = client.get(f"/sessions/{sid}", headers=RAMESH).json()
    assert (first["progress_done"], first["progress_total"]) == (0, 9)  # fix card: 9 items
    r = client.post(f"/sessions/{sid}/answer", headers=RAMESH, json={"text": "बताया"}).json()
    assert (r["progress_done"], r["progress_total"]) == (7, 9)  # 2 of 9 still missing


def test_review_queue_and_my_cards(client):
    drafts = client.get("/cards", headers=as_user("anil"), params={"status": "draft"}).json()
    assert [c["status"] for c in drafts] == ["draft"]
    # a technician only ever sees their own cards, even if they ask for everything
    mine = client.get("/cards", headers=as_user("vijay")).json()
    assert mine and {c["expert_name"] for c in mine} == {"Vijay Jadhav"}
    everyone = client.get("/cards", headers=as_user("owner")).json()
    assert len(everyone) == 7
    bad = client.get("/cards", headers=as_user("anil"), params={"status": "x"})
    assert bad.status_code == 422


def test_a_failed_answer_can_be_retried(client):
    sid = new_session(client)["id"]
    key = client.post(f"/sessions/{sid}/upload-url", headers=RAMESH, json={}).json()["key"]
    client.post(f"/sessions/{sid}/answer", headers=RAMESH, json={"audio_key": key})
    (job,) = client.asr.started
    client.asr.fail_job(job)
    assert client.get(f"/sessions/{sid}", headers=RAMESH).json()["status"] == "failed"
    retry = client.post(f"/sessions/{sid}/answer", headers=RAMESH, json={"text": "फिर से बताया"})
    assert retry.status_code == 200 and retry.json()["status"] == "awaiting_answer"


def test_photos_attach_to_the_session_and_end_up_on_the_card(client):
    sid = new_session(client)["id"]
    up = client.post(
        f"/sessions/{sid}/photo-url", headers=RAMESH, json={"content_type": "image/jpeg"}
    )
    key = up.json()["key"]
    assert key.startswith(f"photos/{sid}/") and key.endswith(".jpg")
    assert (
        client.post(f"/sessions/{sid}/photos", headers=RAMESH, json={"key": key}).json()[
            "photo_count"
        ]
        == 1
    )
    # attaching the same photo twice does not duplicate it
    client.post(f"/sessions/{sid}/photos", headers=RAMESH, json={"key": key})

    client.post(f"/sessions/{sid}/answer", headers=RAMESH, json={"text": "ड्राइव गरम था"})
    card_id = client.post(f"/sessions/{sid}/finish", headers=RAMESH).json()["card_id"]
    media = client.get(f"/cards/{card_id}/media", headers=RAMESH).json()
    assert [p["url"] for p in media["photos"]] == [f"https://fake-s3.example/{key}?signed"]


def test_photo_rules(client):
    sid = new_session(client)["id"]
    bad = client.post(
        f"/sessions/{sid}/photo-url", headers=RAMESH, json={"content_type": "text/html"}
    )
    assert bad.status_code == 422
    foreign = client.post(
        f"/sessions/{sid}/photos", headers=RAMESH, json={"key": "photos/other/x.jpg"}
    )
    assert foreign.status_code == 422
    for i in range(6):
        ok = client.post(
            f"/sessions/{sid}/photos", headers=RAMESH, json={"key": f"photos/{sid}/{i}.jpg"}
        )
        assert ok.status_code == 200
    assert (
        client.post(
            f"/sessions/{sid}/photos", headers=RAMESH, json={"key": f"photos/{sid}/7.jpg"}
        ).status_code
        == 422
    )


def test_card_media_lets_workers_play_the_experts_original_voice(client):
    sid = new_session(client)["id"]
    key = client.post(f"/sessions/{sid}/upload-url", headers=RAMESH, json={}).json()["key"]
    client.post(f"/sessions/{sid}/answer", headers=RAMESH, json={"audio_key": key})
    (job,) = client.asr.started
    client.asr.finish_job(job, "फिल्टर साफ किया")
    client.get(f"/sessions/{sid}", headers=RAMESH)
    card_id = client.post(f"/sessions/{sid}/finish", headers=RAMESH).json()["card_id"]

    media = client.get(f"/cards/{card_id}/media", headers=as_user("sagar")).json()
    assert media["sources"] == [
        {"text": "फिल्टर साफ किया", "url": f"https://fake-s3.example/{key}?signed"}
    ]
    assert (
        client.get("/cards/00000000-0000-0000-0000-000000000000/media", headers=RAMESH).status_code
        == 404
    )


def test_a_silent_recording_asks_to_record_again(client):
    sid = new_session(client)["id"]
    key = client.post(f"/sessions/{sid}/upload-url", headers=RAMESH, json={}).json()["key"]
    client.post(f"/sessions/{sid}/answer", headers=RAMESH, json={"audio_key": key})
    (job,) = client.asr.started
    client.asr.finish_job(job, "   ")
    s = client.get(f"/sessions/{sid}", headers=RAMESH).json()
    assert s["status"] == "failed" and "record again" in s["error"]
    assert s["turns"] == []  # nothing was added to the interview
