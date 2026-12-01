def test_create_task_and_reject_non_member_assignee(
    client, user_alice, user_charlie
):
    project = client.post(
        "/api/projects",
        json={"name": "API Service"},
        headers=user_alice["headers"],
    ).json()["data"]

    # Non-member cannot be assigned
    bad_task = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={"title": "Invalid Assignment", "assignee_id": user_charlie["user"]["id"]},
        headers=user_alice["headers"],
    )
    assert bad_task.status_code == 400

    # Valid task creation
    good_task = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={
            "title": "Design schema",
            "description": "Normalize 4 tables",
            "assignee_id": user_alice["user"]["id"],
            "priority": "High",
        },
        headers=user_alice["headers"],
    )
    assert good_task.status_code == 201
    task_data = good_task.json()["data"]
    assert task_data["status"] == "Todo"
    assert task_data["priority"] == "High"


def test_task_search_filter_and_pagination(client, user_alice, user_bob):
    p1 = client.post(
        "/api/projects",
        json={"name": "Alpha"},
        headers=user_alice["headers"],
    ).json()["data"]
    p2 = client.post(
        "/api/projects",
        json={"name": "Beta"},
        headers=user_bob["headers"],
    ).json()["data"]

    # Create 3 tasks in p1 (Alice) and 1 task in p2 (Bob)
    t1 = client.post(
        f"/api/projects/{p1['id']}/tasks",
        json={"title": "Auth endpoint", "description": "JWT login", "priority": "High", "assignee_id": user_alice["user"]["id"]},
        headers=user_alice["headers"],
    ).json()["data"]
    t2 = client.post(
        f"/api/projects/{p1['id']}/tasks",
        json={"title": "Auth middleware", "description": "PBAC check", "priority": "Medium", "assignee_id": user_alice["user"]["id"]},
        headers=user_alice["headers"],
    ).json()["data"]
    client.post(
        f"/api/projects/{p1['id']}/tasks",
        json={"title": "Frontend layout", "description": "Navbar and sidebar", "priority": "Low"},
        headers=user_alice["headers"],
    )
    client.post(
        f"/api/projects/{p2['id']}/tasks",
        json={"title": "Auth secret task", "description": "Should not leak to Alice", "priority": "High"},
        headers=user_bob["headers"],
    )

    client.patch(
        f"/api/tasks/{t1['id']}",
        json={"status": "Completed"},
        headers=user_alice["headers"],
    )
    client.patch(
        f"/api/tasks/{t2['id']}",
        json={"status": "In Progress"},
        headers=user_alice["headers"],
    )

    # Project-scoped search & filter
    proj_filtered = client.get(
        f"/api/projects/{p1['id']}/tasks?search=Auth&status=In Progress",
        headers=user_alice["headers"],
    )
    assert proj_filtered.status_code == 200
    data = proj_filtered.json()["data"]
    assert data["total"] == 1
    assert data["items"][0]["id"] == t2["id"]

    # Global search should ONLY include Alice's projects (must NOT return Bob's p2 task)
    global_search = client.get(
        "/api/tasks?search=Auth&page=1&limit=1",
        headers=user_alice["headers"],
    )
    assert global_search.status_code == 200
    g_data = global_search.json()["data"]
    assert g_data["total"] == 2
    assert g_data["total_pages"] == 2
    assert len(g_data["items"]) == 1


def test_dashboard_stats_scoped_to_accessible_projects(client, user_alice, user_bob):
    p1 = client.post(
        "/api/projects",
        json={"name": "Active Project"},
        headers=user_alice["headers"],
    ).json()["data"]
    p2 = client.post(
        "/api/projects",
        json={"name": "Finished Project"},
        headers=user_alice["headers"],
    ).json()["data"]
    p_bob = client.post(
        "/api/projects",
        json={"name": "Bob Private"},
        headers=user_bob["headers"],
    ).json()["data"]

    # Bob's task should never count in Alice's dashboard
    client.post(
        f"/api/projects/{p_bob['id']}/tasks",
        json={"title": "Bob Task"},
        headers=user_bob["headers"],
    )

    # p1: 1 Todo, 1 Completed -> active
    client.post(
        f"/api/projects/{p1['id']}/tasks",
        json={"title": "Pending Work"},
        headers=user_alice["headers"],
    )
    t_done = client.post(
        f"/api/projects/{p1['id']}/tasks",
        json={
            "title": "Done Work",
            "description": "Completed item",
            "assignee_id": user_alice["user"]["id"],
        },
        headers=user_alice["headers"],
    ).json()["data"]
    client.patch(
        f"/api/tasks/{t_done['id']}",
        json={"status": "Completed"},
        headers=user_alice["headers"],
    )

    # p2: 1 Completed -> NOT active
    t_p2 = client.post(
        f"/api/projects/{p2['id']}/tasks",
        json={
            "title": "P2 Done",
            "description": "All finished",
            "assignee_id": user_alice["user"]["id"],
        },
        headers=user_alice["headers"],
    ).json()["data"]
    client.patch(
        f"/api/tasks/{t_p2['id']}",
        json={"status": "Completed"},
        headers=user_alice["headers"],
    )

    stats = client.get("/api/dashboard/stats", headers=user_alice["headers"]).json()["data"]
    assert stats["total_projects"] == 2
    assert stats["active_projects"] == 1
    assert stats["total_tasks"] == 3
    assert stats["completed_tasks"] == 2
    assert stats["pending_tasks"] == 1
