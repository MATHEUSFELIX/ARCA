from uuid import uuid4

from fastapi.testclient import TestClient

from main import app


def _auth_headers(token: str, workspace_id: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "X-Workspace-Id": workspace_id,
    }


def test_can_upload_csv_and_generate_with_file_connector():
    admin_email = f"admin-upload-{uuid4().hex[:8]}@arca.local"
    csv_content = b"month,revenue\nJan,120\nFeb,140\n"

    with TestClient(app) as client:
        login = client.post("/api/v1/auth/dev-login", json={"email": admin_email, "name": "Admin Upload"})
        assert login.status_code == 200
        login_data = login.json()
        token = login_data["access_token"]
        workspace_id = login_data["default_workspace_id"]
        headers = _auth_headers(token, workspace_id)

        upload = client.post(
            "/api/v1/connectors/uploads",
            headers=headers,
            files={"file": ("sales.csv", csv_content, "text/csv")},
        )
        assert upload.status_code == 200
        upload_payload = upload.json()
        assert upload_payload["fileName"] == "sales.csv"
        assert upload_payload["format"] == "csv"
        assert upload_payload["preview"]["type"] == "table"
        dataset_id = upload_payload["id"]

        generated = client.post(
            "/api/v1/generate/dashboard",
            headers=headers,
            json={
                "prompt": "Crie um dashboard simples com os dados enviados",
                "connectors": ["file_upload"],
                "connectorParams": {"file_upload": {"datasetId": dataset_id}},
            },
        )
        assert generated.status_code == 200
        payload = generated.json()
        assert "html" in payload
        assert payload["model"]
