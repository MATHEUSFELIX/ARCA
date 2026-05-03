from uuid import uuid4

from fastapi.testclient import TestClient

from main import app


def _auth_headers(token: str, workspace_id: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "X-Workspace-Id": workspace_id,
    }


def test_viewer_cannot_create_artifact_and_audit_is_recorded():
    admin_email = f"admin-{uuid4().hex[:8]}@arca.local"
    viewer_email = f"viewer-{uuid4().hex[:8]}@arca.local"

    with TestClient(app) as client:
        # Admin login and workspace bootstrap.
        admin_login = client.post(
            "/api/v1/auth/dev-login", json={"email": admin_email, "name": "Admin User"}
        )
        assert admin_login.status_code == 200
        admin_data = admin_login.json()
        admin_token = admin_data["access_token"]
        workspace_id = admin_data["default_workspace_id"]
        assert workspace_id

        # Add viewer member.
        add_member = client.post(
            "/api/v1/workspaces/members",
            headers=_auth_headers(admin_token, workspace_id),
            json={"email": viewer_email, "name": "Viewer User", "role": "viewer"},
        )
        assert add_member.status_code == 200

        viewer_login = client.post(
            "/api/v1/auth/dev-login", json={"email": viewer_email, "name": "Viewer User"}
        )
        assert viewer_login.status_code == 200
        viewer_token = viewer_login.json()["access_token"]

        # Viewer cannot create artifact (editor/admin only).
        viewer_create = client.post(
            "/api/v1/artifacts",
            headers=_auth_headers(viewer_token, workspace_id),
            json={
                "name": "Viewer Attempt",
                "kind": "dashboard",
                "html": "<html></html>",
                "promptUsed": "test prompt",
            },
        )
        assert viewer_create.status_code == 403

        # Admin can create artifact.
        admin_create = client.post(
            "/api/v1/artifacts",
            headers=_auth_headers(admin_token, workspace_id),
            json={
                "name": "Admin Artifact",
                "kind": "dashboard",
                "html": "<html><body>ok</body></html>",
                "promptUsed": "admin prompt",
            },
        )
        assert admin_create.status_code == 200

        # Audit should include artifact.create.
        audit_resp = client.get(
            "/api/v1/audit-logs?page=1&pageSize=20",
            headers=_auth_headers(admin_token, workspace_id),
        )
        assert audit_resp.status_code == 200
        payload = audit_resp.json()
        assert "items" in payload
        actions = [entry["action"] for entry in payload["items"]]
        assert "artifact.create" in actions


def test_share_creation_logs_audit_entry():
    admin_email = f"admin2-{uuid4().hex[:8]}@arca.local"
    with TestClient(app) as client:
        login = client.post("/api/v1/auth/dev-login", json={"email": admin_email, "name": "Admin2"})
        assert login.status_code == 200
        data = login.json()
        token = data["access_token"]
        workspace_id = data["default_workspace_id"]
        headers = _auth_headers(token, workspace_id)

        create = client.post(
            "/api/v1/artifacts",
            headers=headers,
            json={
                "name": "Share Target",
                "kind": "slides",
                "html": "<html><body>share</body></html>",
                "promptUsed": "share prompt",
            },
        )
        assert create.status_code == 200
        artifact_id = create.json()["id"]

        share = client.post(f"/api/v1/artifacts/{artifact_id}/share", headers=headers)
        assert share.status_code == 200
        share_payload = share.json()
        assert share_payload["token"]
        assert share_payload["shareId"]

        audit = client.get(
            "/api/v1/audit-logs?action=artifact.share.create&page=1&pageSize=10",
            headers=headers,
        )
        assert audit.status_code == 200
        audit_items = audit.json()["items"]
        assert any(item["action"] == "artifact.share.create" for item in audit_items)


def test_share_revoke_invalidates_token_and_logs_audit():
    admin_email = f"admin-revoke-{uuid4().hex[:8]}@arca.local"
    with TestClient(app) as client:
        login = client.post("/api/v1/auth/dev-login", json={"email": admin_email, "name": "Admin Revoke"})
        assert login.status_code == 200
        data = login.json()
        token = data["access_token"]
        workspace_id = data["default_workspace_id"]
        headers = _auth_headers(token, workspace_id)

        create = client.post(
            "/api/v1/artifacts",
            headers=headers,
            json={
                "name": "Revoke Target",
                "kind": "dashboard",
                "html": "<html><body>r</body></html>",
                "promptUsed": "p",
            },
        )
        assert create.status_code == 200
        artifact_id = create.json()["id"]

        share = client.post(f"/api/v1/artifacts/{artifact_id}/share", headers=headers)
        assert share.status_code == 200
        share_id = share.json()["shareId"]
        share_token = share.json()["token"]

        view_ok = client.get(f"/api/v1/shared/{share_token}")
        assert view_ok.status_code == 200

        revoke = client.delete(
            f"/api/v1/artifacts/{artifact_id}/shares/{share_id}",
            headers=headers,
        )
        assert revoke.status_code == 204

        view_gone = client.get(f"/api/v1/shared/{share_token}")
        assert view_gone.status_code == 404

        audit = client.get(
            "/api/v1/audit-logs?action=artifact.share.revoke&page=1&pageSize=10",
            headers=headers,
        )
        assert audit.status_code == 200
        assert any(item["action"] == "artifact.share.revoke" for item in audit.json()["items"])


def test_viewer_cannot_revoke_artifact_share():
    admin_email = f"admin-vshr-{uuid4().hex[:8]}@arca.local"
    viewer_email = f"viewer-vshr-{uuid4().hex[:8]}@arca.local"
    with TestClient(app) as client:
        admin_login = client.post(
            "/api/v1/auth/dev-login", json={"email": admin_email, "name": "Admin Vshr"}
        )
        assert admin_login.status_code == 200
        admin_data = admin_login.json()
        admin_token = admin_data["access_token"]
        workspace_id = admin_data["default_workspace_id"]

        add_member = client.post(
            "/api/v1/workspaces/members",
            headers=_auth_headers(admin_token, workspace_id),
            json={"email": viewer_email, "name": "Viewer Vshr", "role": "viewer"},
        )
        assert add_member.status_code == 200

        viewer_login = client.post(
            "/api/v1/auth/dev-login", json={"email": viewer_email, "name": "Viewer Vshr"}
        )
        assert viewer_login.status_code == 200
        viewer_token = viewer_login.json()["access_token"]

        create = client.post(
            "/api/v1/artifacts",
            headers=_auth_headers(admin_token, workspace_id),
            json={
                "name": "Viewer Revoke Block",
                "kind": "dashboard",
                "html": "<html><body>x</body></html>",
                "promptUsed": "p",
            },
        )
        assert create.status_code == 200
        artifact_id = create.json()["id"]
        share = client.post(
            f"/api/v1/artifacts/{artifact_id}/share",
            headers=_auth_headers(admin_token, workspace_id),
        )
        assert share.status_code == 200
        share_id = share.json()["shareId"]

        viewer_revoke = client.delete(
            f"/api/v1/artifacts/{artifact_id}/shares/{share_id}",
            headers=_auth_headers(viewer_token, workspace_id),
        )
        assert viewer_revoke.status_code == 403


def test_list_shares_includes_created_share_and_revoke_all_invalidates_tokens():
    admin_email = f"admin-shlist-{uuid4().hex[:8]}@arca.local"
    with TestClient(app) as client:
        login = client.post("/api/v1/auth/dev-login", json={"email": admin_email, "name": "Admin Shlist"})
        assert login.status_code == 200
        data = login.json()
        token = data["access_token"]
        workspace_id = data["default_workspace_id"]
        headers = _auth_headers(token, workspace_id)

        create = client.post(
            "/api/v1/artifacts",
            headers=headers,
            json={
                "name": "Multi Share",
                "kind": "slides",
                "html": "<html><body>m</body></html>",
                "promptUsed": "p",
            },
        )
        assert create.status_code == 200
        artifact_id = create.json()["id"]

        s1 = client.post(f"/api/v1/artifacts/{artifact_id}/share", headers=headers)
        s2 = client.post(f"/api/v1/artifacts/{artifact_id}/share", headers=headers)
        assert s1.status_code == 200 and s2.status_code == 200
        tok1 = s1.json()["token"]
        tok2 = s2.json()["token"]

        listed = client.get(f"/api/v1/artifacts/{artifact_id}/shares", headers=headers)
        assert listed.status_code == 200
        items = listed.json()
        assert len(items) == 2
        assert all("shareId" in x and "revoked" in x for x in items)

        assert client.get(f"/api/v1/shared/{tok1}").status_code == 200

        bulk = client.delete(f"/api/v1/artifacts/{artifact_id}/shares", headers=headers)
        assert bulk.status_code == 204

        assert client.get(f"/api/v1/shared/{tok1}").status_code == 404
        assert client.get(f"/api/v1/shared/{tok2}").status_code == 404

        audit = client.get(
            "/api/v1/audit-logs?action=artifact.share.revoke_all&page=1&pageSize=10",
            headers=headers,
        )
        assert audit.status_code == 200
        assert any(item["action"] == "artifact.share.revoke_all" for item in audit.json()["items"])


def test_viewer_can_list_shares_but_cannot_revoke_all():
    admin_email = f"admin-vlist-{uuid4().hex[:8]}@arca.local"
    viewer_email = f"viewer-vlist-{uuid4().hex[:8]}@arca.local"
    with TestClient(app) as client:
        admin_login = client.post(
            "/api/v1/auth/dev-login", json={"email": admin_email, "name": "Admin Vlist"}
        )
        assert admin_login.status_code == 200
        admin_data = admin_login.json()
        admin_token = admin_data["access_token"]
        workspace_id = admin_data["default_workspace_id"]

        client.post(
            "/api/v1/workspaces/members",
            headers=_auth_headers(admin_token, workspace_id),
            json={"email": viewer_email, "name": "Viewer Vlist", "role": "viewer"},
        )
        viewer_token = client.post(
            "/api/v1/auth/dev-login", json={"email": viewer_email, "name": "Viewer Vlist"}
        ).json()["access_token"]

        create = client.post(
            "/api/v1/artifacts",
            headers=_auth_headers(admin_token, workspace_id),
            json={
                "name": "List For Viewer",
                "kind": "dashboard",
                "html": "<html><body>v</body></html>",
                "promptUsed": "p",
            },
        )
        assert create.status_code == 200
        artifact_id = create.json()["id"]
        client.post(f"/api/v1/artifacts/{artifact_id}/share", headers=_auth_headers(admin_token, workspace_id))

        list_ok = client.get(
            f"/api/v1/artifacts/{artifact_id}/shares",
            headers=_auth_headers(viewer_token, workspace_id),
        )
        assert list_ok.status_code == 200
        assert len(list_ok.json()) == 1

        bulk_forbidden = client.delete(
            f"/api/v1/artifacts/{artifact_id}/shares",
            headers=_auth_headers(viewer_token, workspace_id),
        )
        assert bulk_forbidden.status_code == 403


def test_workspace_member_update_and_remove_logs_audit():
    admin_email = f"admin3-{uuid4().hex[:8]}@arca.local"
    member_email = f"member3-{uuid4().hex[:8]}@arca.local"
    with TestClient(app) as client:
        login = client.post("/api/v1/auth/dev-login", json={"email": admin_email, "name": "Admin3"})
        assert login.status_code == 200
        data = login.json()
        token = data["access_token"]
        workspace_id = data["default_workspace_id"]
        headers = _auth_headers(token, workspace_id)

        add_member = client.post(
            "/api/v1/workspaces/members",
            headers=headers,
            json={"email": member_email, "name": "Member3", "role": "editor"},
        )
        assert add_member.status_code == 200
        member_id = add_member.json()["id"]

        update_member = client.patch(
            f"/api/v1/workspaces/members/{member_id}",
            headers=headers,
            json={"role": "viewer"},
        )
        assert update_member.status_code == 200
        assert update_member.json()["role"] == "viewer"

        remove_member = client.delete(
            f"/api/v1/workspaces/members/{member_id}",
            headers=headers,
        )
        assert remove_member.status_code == 204

        audit = client.get(
            "/api/v1/audit-logs?page=1&pageSize=50",
            headers=headers,
        )
        assert audit.status_code == 200
        actions = [item["action"] for item in audit.json()["items"]]
        assert "workspace.member.add" in actions
        assert "workspace.member.update" in actions
        assert "workspace.member.remove" in actions


def test_workspace_member_guards_block_self_downgrade_and_owner_removal():
    admin_email = f"admin4-{uuid4().hex[:8]}@arca.local"
    member_email = f"member4-{uuid4().hex[:8]}@arca.local"
    with TestClient(app) as client:
        login = client.post("/api/v1/auth/dev-login", json={"email": admin_email, "name": "Admin4"})
        assert login.status_code == 200
        data = login.json()
        token = data["access_token"]
        workspace_id = data["default_workspace_id"]
        admin_user_id = data["user"]["id"]
        headers = _auth_headers(token, workspace_id)

        self_downgrade = client.patch(
            f"/api/v1/workspaces/members/{admin_user_id}",
            headers=headers,
            json={"role": "viewer"},
        )
        assert self_downgrade.status_code == 400

        add_member = client.post(
            "/api/v1/workspaces/members",
            headers=headers,
            json={"email": member_email, "name": "Member4", "role": "admin"},
        )
        assert add_member.status_code == 200
        member_user_id = add_member.json()["id"]

        remove_owner = client.delete(
            f"/api/v1/workspaces/members/{admin_user_id}",
            headers=headers,
        )
        assert remove_owner.status_code == 400

        remove_member = client.delete(
            f"/api/v1/workspaces/members/{member_user_id}",
            headers=headers,
        )
        assert remove_member.status_code == 204
