def test_create_project_auto_adds_owner_as_member(client, user_alice):
    res = client.post(
        "/api/projects",
        json={"name": "ARTH Core", "description": "Core platform project"},
        headers=user_alice["headers"],
    )
    assert res.status_code == 201
    project = res.json()["data"]
    assert project["name"] == "ARTH Core"
    assert project["owner_id"] == user_alice["user"]["id"]
    assert project["member_count"] == 1
    assert project["task_count"] == 0

    members_res = client.get(
        f"/api/projects/{project['id']}/members",
        headers=user_alice["headers"],
    )
    assert members_res.status_code == 200
    members = members_res.json()["data"]
    assert len(members) == 1
    assert members[0]["user_id"] == user_alice["user"]["id"]
    assert members[0]["is_owner"] is True


def test_list_projects_scoped_to_membership(client, user_alice, user_bob):
    p1 = client.post(
        "/api/projects",
        json={"name": "Alice Only"},
        headers=user_alice["headers"],
    ).json()["data"]
    p2 = client.post(
        "/api/projects",
        json={"name": "Shared Project"},
        headers=user_alice["headers"],
    ).json()["data"]

    client.post(
        f"/api/projects/{p2['id']}/members",
        json={"email": user_bob["user"]["email"]},
        headers=user_alice["headers"],
    )

    alice_projects = client.get("/api/projects", headers=user_alice["headers"]).json()["data"]
    bob_projects = client.get("/api/projects", headers=user_bob["headers"]).json()["data"]

    assert {p["id"] for p in alice_projects} == {p1["id"], p2["id"]}
    assert [p["id"] for p in bob_projects] == [p2["id"]]
    assert bob_projects[0]["member_count"] == 2


def test_add_duplicate_member_rejected_and_remove_unassigns_tasks(
    client, user_alice, user_bob
):
    project = client.post(
        "/api/projects",
        json={"name": "Team Project"},
        headers=user_alice["headers"],
    ).json()["data"]

    add_res = client.post(
        f"/api/projects/{project['id']}/members",
        json={"email": user_bob["user"]["email"]},
        headers=user_alice["headers"],
    )
    assert add_res.status_code == 201

    dup_res = client.post(
        f"/api/projects/{project['id']}/members",
        json={"user_id": user_bob["user"]["id"]},
        headers=user_alice["headers"],
    )
    assert dup_res.status_code == 409

    # Create a task assigned to Bob
    task = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={
            "title": "Build UI",
            "description": "Implement dashboard cards",
            "assignee_id": user_bob["user"]["id"],
            "priority": "High",
        },
        headers=user_alice["headers"],
    ).json()["data"]
    assert task["assignee_id"] == user_bob["user"]["id"]

    # Cannot remove owner
    remove_owner = client.delete(
        f"/api/projects/{project['id']}/members/{user_alice['user']['id']}",
        headers=user_alice["headers"],
    )
    assert remove_owner.status_code == 400

    # Remove Bob -> task should automatically be unassigned
    remove_bob = client.delete(
        f"/api/projects/{project['id']}/members/{user_bob['user']['id']}",
        headers=user_alice["headers"],
    )
    assert remove_bob.status_code == 200

    refreshed_task = client.get(
        f"/api/tasks/{task['id']}", headers=user_alice["headers"]
    ).json()["data"]
    assert refreshed_task["assignee_id"] is None


def test_delete_project_cascades_tasks_and_members(client, user_alice, user_bob):
    project = client.post(
        "/api/projects",
        json={"name": "Temp Project"},
        headers=user_alice["headers"],
    ).json()["data"]
    client.post(
        f"/api/projects/{project['id']}/members",
        json={"email": user_bob["user"]["email"]},
        headers=user_alice["headers"],
    )
    task = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={"title": "Cascade Task"},
        headers=user_alice["headers"],
    ).json()["data"]

    del_res = client.delete(
        f"/api/projects/{project['id']}", headers=user_alice["headers"]
    )
    assert del_res.status_code == 200

    assert (
        client.get(
            f"/api/projects/{project['id']}", headers=user_alice["headers"]
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/tasks/{task['id']}", headers=user_alice["headers"]
        ).status_code
        == 404
    )
