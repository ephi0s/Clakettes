from app.models.festival import Festival


def test_like_wildcards_are_literal(client, db_session, auth_headers):
    headers, _ = auth_headers
    db_session.add_all(
        [
            Festival(name="100% Cine", is_active=True),
            Festival(name="Cine", is_active=True),
            Festival(name="Cine_Alternativo", is_active=True),
        ]
    )
    db_session.commit()

    percent = client.get("/api/search/", params={"q": "100%"}, headers=headers).json()
    names = [item["name"] for item in percent["results"]["festivals"]]
    assert names == ["100% Cine"]

    underscore = client.get("/api/search/", params={"q": "Cine_"}, headers=headers).json()
    names = [item["name"] for item in underscore["results"]["festivals"]]
    assert names == ["Cine_Alternativo"]


def test_search_validates_input(client, auth_headers):
    headers, _ = auth_headers
    assert client.get("/api/search/", params={"q": "x" * 101}, headers=headers).status_code == 422
    assert client.get("/api/search/", params={"q": "cine", "type": "otro"}, headers=headers).status_code == 422
