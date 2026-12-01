def _setup_project_with_member(client, owner, member):
    project = client.post(
        "/api/projects",
        json={"name": "PBAC Workspace", "description": "Policy verification"},
        headers=owner["headers"],
    ).json()["data"]
    client.post(
        f"/api/projects/{project['id']}/members",
        json={"email": member["user"]["email"]},
        headers=owner["headers"],
    )
    return project


def test_policy_1_project_visibility_allow_and_deny(
    client, user_alice, user_bob, user_charlie
):
    project = _setup_project_with_member(client, user_alice, user_bob)
    task = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={"title": "Member visible task"},
        headers=user_alice["headers"],
    ).json()["data"]

    # Allow: owner and member can view project, members, project tasks, and task detail
    for actor in (user_alice, user_bob):
        assert client.get(f"/api/projects/{project['id']}", headers=actor["headers"]).status_code == 200
        assert client.get(f"/api/projects/{project['id']}/members", headers=actor["headers"]).status_code == 200
        assert client.get(f"/api/projects/{project['id']}/tasks", headers=actor["headers"]).status_code == 200
        assert client.get(f"/api/tasks/{task['id']}", headers=actor["headers"]).status_code == 200

    # Deny: non-member Charlie gets 403 Forbidden
    assert client.get(f"/api/projects/{project['id']}", headers=user_charlie["headers"]).status_code == 403
    assert client.get(f"/api/projects/{project['id']}/members", headers=user_charlie["headers"]).status_code == 403
    assert client.get(f"/api/projects/{project['id']}/tasks", headers=user_charlie["headers"]).status_code == 403
    assert client.get(f"/api/tasks/{task['id']}", headers=user_charlie["headers"]).status_code == 403


def test_policy_2_and_3_project_update_and_delete_allow_and_deny(
    client, user_alice, user_bob, user_charlie
):
    project = _setup_project_with_member(client, user_alice, user_bob)

    # Deny update for non-owner member and outsider
    assert (
        client.put(
            f"/api/projects/{project['id']}",
            json={"name": "Hijacked"},
            headers=user_bob["headers"],
        ).status_code
        == 403
    )
    assert (
        client.put(
            f"/api/projects/{project['id']}",
            json={"name": "Outsider Hijack"},
            headers=user_charlie["headers"],
        ).status_code
        == 403
    )

    # Deny member management for non-owner member
    assert (
        client.post(
            f"/api/projects/{project['id']}/members",
            json={"email": user_charlie["user"]["email"]},
            headers=user_bob["headers"],
        ).status_code
        == 403
    )

    # Allow update for owner
    assert (
        client.put(
            f"/api/projects/{project['id']}",
            json={"name": "Updated Workspace"},
            headers=user_alice["headers"],
        ).status_code
        == 200
    )

    # Deny delete for non-owner member and outsider
    assert client.delete(f"/api/projects/{project['id']}", headers=user_bob["headers"]).status_code == 403
    assert client.delete(f"/api/projects/{project['id']}", headers=user_charlie["headers"]).status_code == 403

    # Allow delete for owner
    assert client.delete(f"/api/projects/{project['id']}", headers=user_alice["headers"]).status_code == 200


def test_policy_4_task_creation_allow_and_deny(
    client, user_alice, user_bob, user_charlie
):
    project = _setup_project_with_member(client, user_alice, user_bob)

    # Allow: project member Bob can create task
    res_allow = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={"title": "Bob's Task"},
        headers=user_bob["headers"],
    )
    assert res_allow.status_code == 201

    # Deny: non-member Charlie cannot create task
    res_deny = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={"title": "Charlie's Intrusion"},
        headers=user_charlie["headers"],
    )
    assert res_deny.status_code == 403


def test_policy_5_task_update_creator_or_assignee_only(
    client, user_alice, user_bob, user_charlie
):
    project = _setup_project_with_member(client, user_alice, user_bob)
    # Add Charlie as a 3rd project member who is neither creator nor assignee
    client.post(
        f"/api/projects/{project['id']}/members",
        json={"email": user_charlie["user"]["email"]},
        headers=user_alice["headers"],
    )

    # Bob creates a task assigned to Alice
    task = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={
            "title": "Shared Task",
            "description": "Created by Bob, assigned to Alice",
            "assignee_id": user_alice["user"]["id"],
        },
        headers=user_bob["headers"],
    ).json()["data"]

    # Allow: creator (Bob) can update
    assert (
        client.patch(
            f"/api/tasks/{task['id']}",
            json={"priority": "High"},
            headers=user_bob["headers"],
        ).status_code
        == 200
    )

    # Allow: assignee (Alice) can update
    assert (
        client.put(
            f"/api/tasks/{task['id']}",
            json={"status": "In Progress"},
            headers=user_alice["headers"],
        ).status_code
        == 200
    )

    # Deny: another project member (Charlie) gets 403
    assert (
        client.patch(
            f"/api/tasks/{task['id']}",
            json={"title": "Unauthorized Edit"},
            headers=user_charlie["headers"],
        ).status_code
        == 403
    )

    # Even project owner (Alice) CANNOT update a task created by Bob and assigned to Bob!
    bob_only_task = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={"title": "Bob Only", "assignee_id": user_bob["user"]["id"]},
        headers=user_bob["headers"],
    ).json()["data"]
    assert (
        client.patch(
            f"/api/tasks/{bob_only_task['id']}",
            json={"title": "Owner Overreach"},
            headers=user_alice["headers"],
        ).status_code
        == 403
    )


def test_policy_6_task_delete_owner_and_todo_only(client, user_alice, user_bob):
    project = _setup_project_with_member(client, user_alice, user_bob)

    # Task created by Bob (Todo)
    bob_task = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={"title": "Bob Todo Task", "description": "Ready", "assignee_id": user_bob["user"]["id"]},
        headers=user_bob["headers"],
    ).json()["data"]

    # Deny: Non-owner (Bob, even as creator/assignee) cannot delete Todo task
    assert client.delete(f"/api/tasks/{bob_task['id']}", headers=user_bob["headers"]).status_code == 403

    # Move task to In Progress -> now even owner Alice CANNOT delete it
    client.patch(
        f"/api/tasks/{bob_task['id']}",
        json={"status": "In Progress"},
        headers=user_bob["headers"],
    )
    assert client.delete(f"/api/tasks/{bob_task['id']}", headers=user_alice["headers"]).status_code == 403

    # Move task to Completed -> owner Alice STILL cannot delete it
    client.patch(
        f"/api/tasks/{bob_task['id']}",
        json={"status": "Completed"},
        headers=user_bob["headers"],
    )
    assert client.delete(f"/api/tasks/{bob_task['id']}", headers=user_alice["headers"]).status_code == 403

    # Allow: Owner Alice CAN delete a task whose status is Todo
    todo_task = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={"title": "Deletable Todo"},
        headers=user_bob["headers"],
    ).json()["data"]
    assert client.delete(f"/api/tasks/{todo_task['id']}", headers=user_alice["headers"]).status_code == 200


def test_policy_7_task_completion_validation_allow_and_deny(client, user_alice):
    project = client.post(
        "/api/projects",
        json={"name": "Completion Rules"},
        headers=user_alice["headers"],
    ).json()["data"]

    # 1. Task with NO assignee and NO description -> completing must fail (422)
    task = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={"title": "Incomplete Metadata Task"},
        headers=user_alice["headers"],
    ).json()["data"]

    fail_both = client.patch(
        f"/api/tasks/{task['id']}",
        json={"status": "Completed"},
        headers=user_alice["headers"],
    )
    assert fail_both.status_code == 422
    assert "assignee" in fail_both.json()["message"].lower()
    assert "description" in fail_both.json()["message"].lower()

    # 2. Add assignee, still missing description -> must fail (422)
    fail_desc = client.patch(
        f"/api/tasks/{task['id']}",
        json={"assignee_id": user_alice["user"]["id"], "status": "Completed"},
        headers=user_alice["headers"],
    )
    assert fail_desc.status_code == 422
    assert "description" in fail_desc.json()["message"].lower()

    # 3. Add description (whitespace only) -> must fail (422)
    fail_whitespace = client.patch(
        f"/api/tasks/{task['id']}",
        json={
            "assignee_id": user_alice["user"]["id"],
            "description": "   ",
            "status": "Completed",
        },
        headers=user_alice["headers"],
    )
    assert fail_whitespace.status_code == 422

    # 4. Provide assignee + non-empty description + status="Completed" -> succeeds (200)
    success_complete = client.patch(
        f"/api/tasks/{task['id']}",
        json={
            "assignee_id": user_alice["user"]["id"],
            "description": "Verified all requirements and added unit tests.",
            "status": "Completed",
        },
        headers=user_alice["headers"],
    )
    assert success_complete.status_code == 200
    assert success_complete.json()["data"]["status"] == "Completed"
